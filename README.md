# Siri 晨间管家（公开脱敏镜像）

这是一个 **HomePod + iPhone 快捷指令 + Apple Watch + AI 晨报** 的个人自动化项目；本仓库是脱敏后的公开镜像，完整私有仓库由作者保留（含设备/账号接入记录，不公开）。

> 目标：早上闹钟停止后，HomePod 播“音乐 + AI 晨报拼插”；数据来自睡眠、日历、通知、天气；没有 snooze；Watch LTE 可作为入口。

## 能做什么

- **晨报文字**：`scripts/morning_brief.py` — 自动读睡眠（Health/TSV/JSON）、通知、日历（ICS 或 Mac 本地 Apple Calendar）、天气（真实或 `--simulate-weather`）、RSS；DeepSeek/OpenAI 生成口语稿，无 Key 时用模板。
- **音乐+晨报音频**：`scripts/build_morning_audio.py` — macOS `say` TTS + 本地音乐 + 闹钟音，用 ffmpeg 拼插成 `morning.m4a`（演示约 84 秒）；无 ffmpeg 时降级为 TTS-only。
- **睡眠报告**：`scripts/sleep_report.py` — 解析 Health `export.xml/.zip`、`睡眠导出` 的 TSV、JSON；输出入睡/起床/时长/质量；没有数据时明确 `no_data`。
- **iCloud 日志桥**：`测试记录`、`通知收集`、`夜聊记录`/`夜聊GPT记录`、`睡眠导出` 把内容写到 iCloud/Shortcuts/SiriLogs，Mac 用 `scripts/watch_siri_logs.py` 读取（近实时，不是 socket 实时）。
- **快捷指令**：`shortcuts/` 下有 12 个已构建/签名的 `.shortcut`（夜聊/手表夜聊/通知摘要/睡眠导出等）；API Key 不入库，只在 iPhone 导入时本地填写。
- **Path A（首选）**：iPhone 睡眠闹钟（关 Snooze + Play on HomePod）→ 自动化“闹钟停止时”→ Shortcut 播音乐/晨报；**仍需真机验证**。
- **Path B（备选）**：`scripts/play_homepod.py`（pyatv 串流）、`scripts/morning_host.sh`、launchd 模板；需要主机与 HomePod 同网。
- **HomePod 独立闹钟**：对 HomePod 说“设闹钟”是 HomePod 自己设，iPhone 时钟不显示；脱离 iPhone 的能力边界见 [research/homepod-alone.md](research/homepod-alone.md)。

## 试听

- [demo/morning-demo.mp3](demo/morning-demo.mp3)（约 84 秒；MP3，兼容性更好；睡眠/日程/通知/天气均为模拟数据，开头有说明）
- [demo/morning-demo.m4a](demo/morning-demo.m4a)（同内容 m4a）
- 文字稿：[demo/briefing-demo.txt](demo/briefing-demo.txt)

## 快速运行（需要 macOS 做 TTS）

```bash
cp config.example.env .env             # 填 DEEPSEEK_API_KEY / OPENAI_API_KEY（可选）
python3 scripts/morning_brief.py --mock --simulate-weather --out-dir briefing-out
python3 scripts/build_morning_audio.py --briefing-json briefing-out/briefing.json --out-dir briefing-out/audio --alarm-chime
python3 scripts/selftest.py            # 离线自测 19 项
```

## 验证状态

- 离线自测 19/19；12 个快捷指令结构校验通过；演示混音 84 秒通过。
- Apple 本地日历读取用临时日历事件验证过（读取后已删除）；真实天气抓取验证过。
- **未完成/需真机**：iPhone 睡眠闹钟 Play on HomePod/Snooze/自动化、Shortcuts `Speak Text`/`Play Music` 路由、Health 真实导出、Outlook ICS/Graph、Apple Watch 型号/音乐、HomePod 网络可达性；Path B 的 pyatv 未安装/未真机。
- 详细计划、接入记录与用户待办在私有仓库；本公开镜像只保留脱敏后的代码、脚本、调研与演示。

## 目录

- `scripts/` — 晨报、睡眠、混音、Apple 日历、Path B、日志读取、自测
- `shortcuts/` — 12 个 `.shortcut` 与构建脚本（需 shortcutkit==3.2.0）
- `research/` — 音乐/B 站/快捷指令/睡眠/唤醒/HomePod 独立能力等调研
- `tests/` — 合成睡眠样例
- `demo/` — 演示音频

## 隐私

本镜像已去掉账号、邮箱、内网 IP/MAC、设备 ID、个人路径与接入记录；演示数据为模拟。API Key 永远不要提交。
