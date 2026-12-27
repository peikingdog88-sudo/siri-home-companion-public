# demo/（仅供试听）

`morning-demo.m4a` 是**模拟数据**的演示：演示用钟声 + 5 秒轻音乐 + 3 段 TTS 晨报 + 音乐结尾，约 77 秒。
睡眠（23:10–07:10）、日程（组会/看牙）、通知（导师/账单/提醒）、天气（模拟 2°C）都是假的；仅用于听“音乐 + 晨报拼插”的效果。
真实版本会由 `morning_brief.py` 读 iCloud 睡眠/通知/日历/天气后生成。

- 源：`../build_morning_audio.py`、`../morning_brief.py`
- 音频被 `.gitignore` 排除；iCloud 同步副本在 `Projects/SiriHomeCompanion/demo/`。
