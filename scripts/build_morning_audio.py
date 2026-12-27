#!/usr/bin/env python3
"""Build a morning audio montage: alarm chime + music + TTS briefing, interleaved.

Reads briefing.json/briefing.txt from morning_brief.py, synthesizes the spoken
parts with macOS `say` (default voice Tingting), and interleaves music excerpts
from --music-dir. Uses ffmpeg when available; without ffmpeg it still produces
a TTS-only .m4a plus a manifest describing the intended montage.

This script is the "scalable" audio layer: change voice/music/chunk lengths per
day, and the manifest makes it easy to play via HomePod/pyatv or an Apple Music
upload later.

Examples:
    python3 scripts/build_morning_audio.py --briefing-json /tmp/brief/briefing.json --out-dir /tmp/audio
    python3 scripts/build_morning_audio.py --briefing-json briefing.json --music-dir ~/Music/Morning --alarm-chime
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path

AUDIO_EXTS = {".mp3", ".m4a", ".aac", ".wav", ".aiff", ".aif", ".flac"}


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:4])} ... failed: {proc.stderr[-500:]}")


def split_sentences(text: str, chunks: int) -> list[str]:
    import re

    parts = [p.strip() for p in re.split(r"(?<=[。！？!?])", text) if p.strip()]
    if not parts:
        return [text.strip()] if text.strip() else []
    chunks = max(1, min(chunks, len(parts)))
    per = math.ceil(len(parts) / chunks)
    return ["".join(parts[i : i + per]) for i in range(0, len(parts), per)]


def synth_chime(path: Path, seconds: float = 5.0, sample_rate: int = 44100) -> None:
    """A gentle three-note chime, loud enough to start a wake-up but not harsh."""
    frames = int(seconds * sample_rate)
    buf = [0.0] * frames
    notes = [(523.25, 0.0), (659.25, 1.2), (783.99, 2.4)]
    for freq, start in notes:
        start_i = int(start * sample_rate)
        length = int(1.8 * sample_rate)
        for i in range(length):
            idx = start_i + i
            if idx >= frames:
                break
            attack = min(1.0, i / (0.02 * sample_rate))
            decay = math.exp(-3.0 * i / length)
            buf[idx] += 0.35 * attack * decay * math.sin(2 * math.pi * freq * i / sample_rate)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"".join(int(max(-1, min(1, v)) * 32767).to_bytes(2, "little", signed=True) for v in buf))


def say_tts(text: str, out_aiff: Path, voice: str, rate: int) -> None:
    run(["/usr/bin/say", "-v", voice, "-r", str(rate), "-o", str(out_aiff), text])


def afconvert_to_m4a(src: Path, dst: Path) -> None:
    # The (22.05 kHz mono) AIFF from `say` is rejected by the AAC converter on
    # current macOS; normalize to 44.1 kHz stereo WAV first.
    wav = src.with_suffix(".wav")
    run(["/usr/bin/afconvert", "-f", "WAVE", "-d", "LEI16@44100", "-c", "2", str(src), str(wav)])
    run(["/usr/bin/afconvert", "-f", "m4af", "-d", "aac", "-b", "128000", str(wav), str(dst)])


def find_music(music_dir: Path | None, music_files: list[str]) -> list[Path]:
    files = [Path(p).expanduser() for p in music_files if Path(p).expanduser().exists()]
    if music_dir and music_dir.exists():
        files += sorted(p for p in music_dir.iterdir() if p.suffix.lower() in AUDIO_EXTS)
    return [p for p in files if p.is_file()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--briefing-json", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, default=Path("morning-audio"))
    parser.add_argument("--voice", default="Tingting")
    parser.add_argument("--rate", type=int, default=180)
    parser.add_argument("--music-dir", type=Path, default=None)
    parser.add_argument("--music", action="append", default=[], help="music file; repeatable")
    parser.add_argument("--chunks", type=int, default=3, help="split briefing into N spoken chunks")
    parser.add_argument("--intro-seconds", type=float, default=10.0)
    parser.add_argument("--music-seconds", type=float, default=8.0)
    parser.add_argument("--outro-seconds", type=float, default=12.0)
    parser.add_argument("--alarm-chime", action="store_true", help="prepend a 5s wake chime")
    parser.add_argument("--no-ffmpeg", action="store_true")
    args = parser.parse_args()

    briefing = json.loads(args.briefing_json.read_text(encoding="utf-8"))
    text = briefing.get("text", "").strip()
    if not text:
        raise SystemExit("briefing.json 没有 text")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    work = args.out_dir / "segments"
    work.mkdir(exist_ok=True)
    music = find_music(args.music_dir, args.music)
    ffmpeg = None if args.no_ffmpeg else shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")

    chunks = split_sentences(text, args.chunks)
    plan: list[dict] = []
    if args.alarm_chime:
        chime = work / "00_chime.wav"
        synth_chime(chime)
        plan.append({"kind": "chime", "file": str(chime), "seconds": 5.0})
    if music:
        plan.append({"kind": "music", "seconds": args.intro_seconds})
    for i, chunk in enumerate(chunks):
        plan.append({"kind": "speech", "text": chunk, "index": i})
        if music and i < len(chunks) - 1:
            plan.append({"kind": "music", "seconds": args.music_seconds})
    if music:
        plan.append({"kind": "music", "seconds": args.outro_seconds})

    # Synthesize speech segments (AIFF -> WAV if ffmpeg, else keep AIFF).
    for seg in plan:
        if seg["kind"] != "speech":
            continue
        aiff = work / f"{seg['index']:02d}_speech.aiff"
        say_tts(seg["text"], aiff, args.voice, args.rate)
        seg["source"] = str(aiff)
        seg["file"] = str(aiff)

    manifest: dict = {
        "voice": args.voice,
        "rate": args.rate,
        "music": [str(p) for p in music],
        "ffmpeg": ffmpeg,
        "plan": plan,
        "text": text,
    }

    out_file = args.out_dir / "morning.m4a"
    if ffmpeg and music:
        # Normalize every segment to 44.1k stereo WAV, then concat.
        music_i = 0
        wavs: list[Path] = []
        for idx, seg in enumerate(plan):
            wav = work / f"norm_{idx:02d}_{seg['kind']}.wav"
            if seg["kind"] == "chime":
                run([ffmpeg, "-y", "-i", seg["file"], "-ar", "44100", "-ac", "2", str(wav)])
            elif seg["kind"] == "speech":
                run([ffmpeg, "-y", "-i", seg["file"], "-ar", "44100", "-ac", "2", str(wav)])
            else:
                src = music[music_i % len(music)]
                music_i += 1
                dur = float(seg["seconds"])
                fade_out = max(0.0, dur - 2.0)
                run(
                    [
                        ffmpeg, "-y", "-ss", "0", "-t", f"{dur:.2f}", "-i", str(src),
                        "-af", f"afade=t=in:st=0:d=1.2,afade=t=out:st={fade_out:.2f}:d=2.0,volume=0.35",
                        "-ar", "44100", "-ac", "2", str(wav),
                    ]
                )
            wavs.append(wav)
        cmd = [ffmpeg, "-y"]
        for wav in wavs:
            cmd += ["-i", str(wav)]
        filters = "".join(f"[{i}:a]" for i in range(len(wavs))) + f"concat=n={len(wavs)}:v=0:a=1[out]"
        cmd += ["-filter_complex", filters, "-map", "[out]", "-c:a", "aac", "-b:a", "160k", str(out_file)]
        run(cmd)
        manifest["mode"] = "ffmpeg_montage"
    elif ffmpeg and not music:
        # TTS-only, but still concatenate chunks + chime with ffmpeg.
        wavs = []
        for idx, seg in enumerate(plan):
            wav = work / f"norm_{idx:02d}_{seg['kind']}.wav"
            if seg["kind"] == "music":
                continue
            run([ffmpeg, "-y", "-i", seg["file"], "-ar", "44100", "-ac", "2", str(wav)])
            wavs.append(wav)
        cmd = [ffmpeg, "-y"]
        for wav in wavs:
            cmd += ["-i", str(wav)]
        filters = "".join(f"[{i}:a]" for i in range(len(wavs))) + f"concat=n={len(wavs)}:v=0:a=1[out]"
        cmd += ["-filter_complex", filters, "-map", "[out]", "-c:a", "aac", "-b:a", "160k", str(out_file)]
        run(cmd)
        manifest["mode"] = "ffmpeg_tts_only"
    else:
        # No ffmpeg: single full-text TTS + afconvert; music remains in manifest.
        full_aiff = work / "full_speech.aiff"
        say_tts(text, full_aiff, args.voice, args.rate)
        afconvert_to_m4a(full_aiff, out_file)
        manifest["mode"] = "tts_only_no_ffmpeg"
        manifest["note"] = "安装 ffmpeg 后可把音乐与语音拼插；当前仅生成完整语音。"

    manifest["output"] = str(out_file)
    (args.out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    dur = None
    if ffprobe:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(out_file)],
            capture_output=True, text=True,
        )
        if proc.returncode == 0:
            try:
                dur = float(proc.stdout.strip())
            except ValueError:
                pass
    print(f"built {out_file} ({out_file.stat().st_size} bytes, mode={manifest['mode']}, duration={dur})")
    print(f"manifest: {args.out_dir / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
