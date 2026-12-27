# 唤醒流程：闹钟 → HomePod → 音乐 + 晨报（无 snooze）

目标：早上闹钟把人叫醒；停止后 HomePod 立刻播“音乐 + 晨报拼插”；**没有 snooze**，不能“再睡一会儿”。  
现状：路径 A 需要你在 iPhone 上做一次真机验证；路径 B 需要主机与 HomePod 同网。本文是可执行步骤 + 测试矩阵。

## 先说清楚边界

- **HomePod 自带闹钟有 snooze**（“Hey Siri, snooze”），没有找到官方关闭开关 → 不选它做“严格无 snooze”。
- **iPhone 睡眠定时闹钟**有 Snooze 选项（Health → 睡眠 → 完整日程与选项），可关闭；第三方教程称可在 Health 里开 **Play on HomePod**。**需真机确认**。
- 任何方案都**不能阻止你主动停止/拔电**；能保证的是“没有 snooze 选项、停止后立即播、音频足够长”。
- 如果 HomePod 播放选项/路由不工作，就切路径 B（常开 Mac/Raspberry Pi + pyatv）或路径 C（Apple Music 自定义音频 + HomeKit）。

## 路径 A：iPhone 睡眠闹钟（首选，零额外硬件）

### A1. 设闹钟

1. iPhone 健康 App → 浏览 → 睡眠 → 你的定时 → **完整日程与选项**。
2. 打开 Wake Up Alarm；选一个温和但能叫醒的声音/音量；**Snooze 关闭**（若 UI 允许）。
3. 在睡眠设置里找 **Play on HomePod / 在 HomePod 上播放**；打开，选 `HomePod`。没有这个开关就记下来，走 A3 备选。
4. 确认 iPhone 与 HomePod 在同一 Wi-Fi，家庭 App 里 `HomePod` 在线、未响应=否。

### A2. 自动化（停止闹钟后运行）

1. 快捷指令 → 自动化 → + → **闹钟** → 选择“当闹钟停止时”（可指定这个睡眠闹钟/任意闹钟）→ 立即运行。
2. 动作先做最小测试：`显示通知` 或 `Speak Text` 说“晨报测试”；保存。
3. 把闹钟设到 2 分钟后，停掉，确认自动化触发。
4. 再换成播放流程：`Change Playback Destination` → `HomePod`；`Play Music`（Apple Music 歌单）；`Speak Text`（晨报文本/朗读）；用 `Wait` 或直接顺序执行。**这步的 HomePod 路由必须实测**；若 `Speak Text` 只在 iPhone 出声，见 A3。

### A3. 备选：自定义音频（`morning.m4a`）

如果 Shortcuts 的 TTS/音乐路由不理想：

1. Mac 上生成：`python3 scripts/build_morning_audio.py --briefing-json briefing.json --music-dir ~/Music/Morning --alarm-chime`。
2. 把 `morning.m4a` 导入 Apple Music 资料库（Mac 音乐 App → 文件 → 导入；需 iCloud Music Library/Apple Music 订阅）。
3. iPhone 自动化（闹钟停止后）：`Change Playback Destination` → `HomePod`；`Play Music` 选这个音频（或 Home app 自动化 `Play Audio`）。
4. 这样音乐+TTS 是预混的，天然“拼插”；没有 snooze（不是 Clock 闹钟）。
5. 若无法导入 Apple Music：走路径 B（pyatv）或 Homebridge HomePod Radio。

### A4. 验证清单（真机）

- [ ] 睡眠定时能开 Play on HomePod；停闹钟后 HomePod 停声。
- [ ] Snooze 关闭后，说“Hey Siri, snooze”不会重新响（或明确无 snooze 选项）。
- [ ] 自动化“当闹钟停止时”能触发（先只用通知验证）。
- [ ] `Change Playback Destination` 成功切到 `HomePod`。
- [ ] `Play Music` 从 HomePod 出声；`Speak Text` 从 HomePod 出声（或改用自定义音频）。
- [ ] 自定义 `morning.m4a` 能否被 Play Music/HomeKit 播到 HomePod。
- [ ] 全流程：闹钟 → 停 → 音乐 → 晨报 → 结尾；中途没有 snooze。
- [ ] 失败回退：闹钟仍能正常响（不要让实验导致睡过头；先周末/白天测）。

## 路径 B：常开主机 + pyatv（最可控，需要网络）

参考 [Homepod-briefing](https://github.com/fericc/Homepod-briefing)：

- 主机（Mac/树莓派）与 HomePod 同一 LAN；`pyatv` 配对（`atvremote wizard`）并保存凭据。部署模板见 [deploy/README.md](../deploy/README.md)。
- 时间表（launchd/systemd timer）到点播放 `morning.m4a`；音频里已含闹钟音/音乐/晨报；没有 Clock 闹钟 → 无 snooze。
- 需要：Mac 连得上 HomePod（当前 Mac ping 不通；需修 Wi-Fi/客户端隔离），或换 Raspberry Pi/旧 Mac mini。
- 可选：iPhone check-in / 在家判断 / 节假日跳过（Homepod-briefing 的做法），避免出差时家里乱播。
- 优点：任意音频、任意音乐、完全可脚本化；缺点：硬件/网络、配对、故障排查。
- 本仓库：`build_morning_audio.py` 产出 `morning.m4a` + `manifest.json`；`scripts/play_homepod.py` 用 pyatv 串流（可选依赖，见 `scripts/requirements-optional.txt`；先 `atvremote wizard` 配对）；`scripts/morning_host.sh` 把“晨报→混音→播放”串成一条命令。**未安装 pyatv、未真机验证**（Mac 仍 ping 不通 HomePod）。

## 路径 C：HomeKit + Apple Music 自定义音频

- Mac 生成音频 → 导入 Apple Music 资料库 → Home app 自动化/Shortcuts `Play Audio` 播到 HomePod；Apple Music 订阅依赖；可与“时间/场景”联动。
- 适合作为 A3 的替代播放层；不适合没有订阅的情况。

## 当前状态

- 音频生成：`build_morning_audio.py` 已用演示音乐验证（5s 闹钟音 + 10s 音乐 + 3 段 TTS + 8/8/12s 音乐，76.9s，ffmpeg_montage）。
- 脚本：`morning_brief.py` 已能自动读 iCloud 睡眠/通知/ICS 并生成文本；`sleep_report.py` 已完成。
- 待你：路径 A 的 1–7 项真机验证；结果告诉我，我再定最终自动化/回退。

## 参考

- HomePod 自带闹钟 snooze：https://www.macrumors.com/how-to/create-alarm-on-homepod/
- Apple 睡眠定时（Snooze 可设）：https://support.apple.com/is-is/guide/iphone/iphaf56dceb4/27/ios/27
- iPhone 睡眠/起床闹钟用 HomePod 播放：https://ios.point-b.jp/2656/
- ZDNET：Change Playback Destination + Play Music（iOS 27.3）：https://www.zdnet.com/home-and-office/iphone-shortcuts-group-airplay-speakers/
- Homey：iOS 27 通知自动化 + Speak Text on HomePod（用户报告）：https://community.homey.app/t/ios-27-notifications-and-new-shortcuts/156044/6
- Homepod-briefing：https://github.com/fericc/Homepod-briefing
- MakeUseOf：自定义 Siri HomePod 播报（Apple Music + HomeKit）：https://www.makeuseof.com/how-to-create-custom-siri-homepod-announcements/
