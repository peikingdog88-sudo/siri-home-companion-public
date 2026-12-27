# HomePod 自己设闹钟：到底靠 iPhone 还是自己？

## 结论

**对 HomePod 说“嘿 Siri，设一个明天早上 7 点的闹钟”，它是在 HomePod 上自己设，不经过 iPhone；iPhone 的“时钟”里不会出现这个闹钟。** 设好后，iPhone 关机/带走/飞行模式，只要 HomePod 通电且有网络（设置时），闹钟仍会响。管理/改/删：家庭 App → 长按 HomePod → 闹钟，或继续对 HomePod 说 Siri。

- 设闹钟、改闹钟、响铃、说“嘿 Siri，snooze”、拍顶部停止：HomePod 自己完成。
- 需要 iPhone 的：**Personal Requests**（信息、日历、提醒事项、备忘录、通讯录、电话、第三方 App、Siri 快捷指令/Shortcuts）、以及依赖 iPhone App 数据/快捷指令的“个人请求”；这些要求 iPhone 在附近、开机、同 Wi-Fi、已开启 Personal Requests/Recognize My Voice。
- 我们的晨间流程（`夜聊`/`晨报`/通知/Health/Outlook/音乐拼插）**不是 HomePod 闹钟的一部分**：HomePod 不能运行快捷指令 App；Personal Content 快捷指令也是 iPhone 执行。要“闹钟停止后音乐+AI 晨报”，必须 iPhone 自动化（Path A）或常开主机（Path B）。
- HomePod 只能设“HomePod 自己”的闹钟；不能通过 HomePod 遥控设 iPhone 的 Clock 闹钟（除非通过 iPhone 快捷指令/自动化，且那也不是 HomePod 闹钟）。

## 报警音/媒体边界

Apple 的 HomePod 闹钟说明：
- 可以在家庭 App 里给 HomePod 闹钟选**环境声**，或（有 Apple Music 时）**歌曲/歌单/电台**；
- 支持 Siri 的配件用闹钟时不能播放媒体、会播放铃声（不同系统版本/配件可能不同，按你的家庭 App 实际选项为准）；
- **不能**把我们的 `morning.m4a`、TTS 晨报或快捷指令作为 HomePod 闹钟音源。想播自定义“音乐+晨报拼插”，只能走 iPhone 自动化/主机播放，不是 HomePod 闹钟。
- HomePod 闹钟有 **Snooze**（“嘿 Siri，snooze”）；没有找到关闭 snooze 的开关。要严格无 snooze，用 iPhone 睡眠闹钟（可关 Snooze）或自定义音频/主机路线。

## 完全脱离 iPhone 时，HomePod 还能做什么

| 能力 | 脱离 iPhone？ | 说明 |
|---|---|---|
| 设/响/改/删 HomePod 闹钟、计时器 | ✅ | 设置时 Siri 需要 HomePod 联网；设好后闹钟不依赖 iPhone |
| 通用 Siri（天气、问答、单位换算、时间等） | ✅ | 走 HomePod 网络/Apple 服务 |
| Apple Music / 电台 / 播客 / 环境声 | ✅ | HomePod 自己的 Apple Music/Apple ID 会话；个人化/资料库类请求可能需要 iPhone |
| HomeKit 控制（灯/空调/场景） | ✅ | 家庭中枢/HomePod 自己执行 |
| Intercom / 广播 | ✅ | 家庭内；具体型号/设置 |
| Siri 快捷指令 / Personal Content | ❌ | 在 iPhone 上执行；iPhone 需附近/开机/同 Wi-Fi |
| 信息、日历、提醒、备忘录、通讯录、电话、第三方 App 个人请求 | ❌ | Personal Requests 依赖 iPhone/iPad |
| 我们的晨报/夜聊/通知/Health/Outlook 数据 | ❌ | 需要 iPhone 或主机；HomePod 不能读 Health/通知/Outlook |
| Apple Intelligence Siri AI | ❌（这台 mini 1） | Siri AI 仅 HomePod mini 2；且首发不含中文/中国大陆 |
| 自定义音频/TTS 当闹钟 | ❌ | HomePod 闹钟只能选系统/Apple Music 媒体；自定义音频走 iPhone/主机 |

## 现在你可以怎么试

- 直接在 HomePod 旁说：“嘿 Siri，设一个 3:10 的闹钟”（或任意近时间）→ 看它是否确认；然后打开 iPhone 时钟确认**没有**这个闹钟；到点听是否响；说“嘿 Siri，snooze”看是否贪睡。这能验证“HomePod 独立闹钟”。
- 但这不是我们的“闹钟后音乐+晨报拼插”：那条路要 iPhone 睡眠闹钟 + 自动化（Path A），或常开主机（Path B），详见 [wake.md](wake.md)。

## 来源

- Apple：Use alarms, clocks, and timers（HomePod）— https://support.apple.com/zh-cn/guide/homepod/apd82db5cb0d/1.0
- Apple：Use Home to add and edit HomePod alarms — https://support.apple.com/en-mz/guide/iphone/iph1ba9f6d84/ios
- Apple：Set up voice recognition and Personal Requests — https://support.apple.com/zh-cn/108397
- MacRumors：HomePod alarms / Snooze — https://www.macrumors.com/how-to/create-alarm-on-homepod/
