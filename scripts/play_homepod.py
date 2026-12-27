#!/usr/bin/env python3
"""Path B: stream a local morning audio file to the HomePod via pyatv.

This is the "always-on host" fallback (Mac / Raspberry Pi). It has no Clock
alarm, so there is no snooze: the audio file itself starts with the alarm chime
and contains music + TTS (see build_morning_audio.py).

Requires the optional `pyatv` dependency and a one-time pairing:

    pip install pyatv
    atvremote wizard          # choose HomePod, save credentials
    python3 scripts/play_homepod.py --discover
    python3 scripts/play_homepod.py --audio /tmp/audio/morning.m4a --name HomePod --volume 45

HomePod must be reachable on the same LAN. Right now this Mac cannot ping
<homepod-ip> (client isolation / different network), so this script cannot be
verified until the network is fixed or a host on the HomePod LAN is used.
"""
from __future__ import annotations

import argparse
import asyncio
import inspect
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent


def require_pyatv():
    try:
        import pyatv  # noqa: F401
    except ImportError as exc:  # pragma: no cover
        raise SystemExit(
            "缺少 pyatv。请先 `python3 -m pip install pyatv`；"
            "并用 `atvremote wizard` 完成 HomePod 配对。"
        ) from exc


async def load_storage():
    from pyatv.storage.file_storage import FileStorage

    loop = asyncio.get_running_loop()
    storage = FileStorage.default_storage(loop)
    await storage.load()
    return storage


async def discover(hosts: list[str] | None, timeout: int) -> None:
    require_pyatv()
    import pyatv
    from pyatv.const import DeviceModel

    loop = asyncio.get_running_loop()
    storage = await load_storage()
    configs = await pyatv.scan(loop, timeout=timeout, hosts=hosts, storage=storage)
    if not configs:
        print("没有发现 AirPlay 设备。检查：HomePod 在线、同 LAN、无客户端隔离、mDNS 正常。")
        return
    for c in configs:
        model = getattr(c.device_info, "model", None)
        print(f"- {c.name} | {c.address} | {c.identifier} | model={model}")
        if model in (DeviceModel.HomePodMini, DeviceModel.HomePod, DeviceModel.HomePodGen2):
            print("  ↑ 看起来是 HomePod；可作为 --name/--id 目标")


async def stream(args) -> None:
    require_pyatv()
    import pyatv
    from pyatv.const import DeviceModel

    audio = Path(args.audio).expanduser()
    if not audio.exists():
        raise SystemExit(f"音频不存在: {audio}")
    loop = asyncio.get_running_loop()
    storage = await load_storage()
    hosts = [args.ip] if args.ip else None
    configs = await pyatv.scan(loop, timeout=args.scan_timeout, hosts=hosts, storage=storage)
    if not configs:
        raise SystemExit(
            "没有发现设备。检查 Mac/主机与 HomePod 是否同一 LAN；当前这台 Mac 对 HomePod ping 不通，"
            "所以若仍失败，先修网络或换到 HomePod 所在网络的主机。"
        )
    target = None
    for c in configs:
        if args.id and args.id.casefold() in {str(x).casefold() for x in (c.all_identifiers or [])} | {c.identifier.casefold()}:
            target = c
            break
        if args.name and (c.name or "").strip().casefold() == args.name.strip().casefold():
            target = c
            break
    if target is None and args.name:
        partial = [c for c in configs if args.name.strip().casefold() in (c.name or "").casefold()]
        if len(partial) == 1:
            target = partial[0]
    if target is None:
        homepods = [c for c in configs if getattr(c.device_info, "model", None) in (DeviceModel.HomePodMini, DeviceModel.HomePod, DeviceModel.HomePodGen2)]
        target = (homepods or configs)[0]
        print(f"[warn] 未匹配到指定名称，改用: {target.name} ({target.address})")

    print(f"连接 {target.name} ({target.address}) ...")
    atv = await pyatv.connect(target, loop, storage=storage)
    old_volume = None
    try:
        if args.volume is not None:
            try:
                old_volume = float(atv.audio.volume)
                await atv.audio.set_volume(float(args.volume))
                print(f"音量 -> {args.volume}%")
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] 设置音量失败: {exc}")
        print(f"开始串流 {audio} ...")
        await atv.stream.stream_file(str(audio))
        print("播放结束")
    finally:
        if old_volume is not None:
            try:
                await atv.audio.set_volume(old_volume)
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] 恢复音量失败: {exc}")
        close = getattr(atv, "close", None)
        if close:
            pending = close()
            if inspect.isawaitable(pending):
                await pending


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--audio", type=Path, help="morning.m4a / wav / aiff")
    parser.add_argument("--name", default="HomePod", help="HomePod 名称（默认 HomePod）")
    parser.add_argument("--id", default=None, help="AirPlay deviceid；与 --name 二选一")
    parser.add_argument("--ip", default=None, help="可选：直接指定 host（默认 mDNS 扫描）")
    parser.add_argument("--volume", type=float, default=45.0, help="播放音量 0–100（默认 45）")
    parser.add_argument("--scan-timeout", type=int, default=5)
    parser.add_argument("--discover", action="store_true", help="只扫描并列出 AirPlay 设备")
    args = parser.parse_args()
    try:
        if args.discover:
            asyncio.run(discover([args.ip] if args.ip else None, args.scan_timeout))
        else:
            if not args.audio:
                parser.error("--audio 必填（或用 --discover）")
            asyncio.run(stream(args))
    except RuntimeError as exc:
        print(f"失败: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
