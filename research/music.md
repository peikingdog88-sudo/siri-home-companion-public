# 音乐：HomePod 上怎么用 Siri 放网易云 / Spotify 的歌单

> 结论先放前面：**网易云音乐（以及 QQ 音乐、酷狗音乐）有 Apple 中国官方支持基础，可以先试 HomePod 原生的“第三方音乐服务”绑定；但 2026 年当前 App 的具体绑定入口/是否仍生效，需要你实测确认。Spotify 目前没有 HomePod 原生接入，只能用 iPhone 起播 + AirPlay，语音只能部分控制。**
>
> Apple 中国 2021 年新闻稿明确 HomePod mini 支持 QQ 音乐、网易云音乐、酷狗音乐；Apple 当前手册的“Connect media apps / 已连接的媒体”机制也仍然存在。但具体到网易云 App 里的“HomePod 绑定”菜单和 Siri 点歌行为，我只能给到中文教程/社区证据，**无法在你的 iPhone 上替你验证**，请按最后的 5 分钟测试清单实测一次。

## 0. 设备与前提

- HomePod：`HomePod`，型号 `AudioAccessory5,1`（第一代 HomePod mini），HomePod 软件 `27.3.1`。
- 这台机器**不支持 Siri AI / Apple Intelligence**：HomePod 软件 27.3 的 Siri AI 只给 `HomePod mini 2`（`AudioAccessory11,1`），而且首发语言是英、法、日、韩、葡、西，不含中文（见文末来源）。
- 所以音乐不要等 Apple Intelligence；用现有的 **Siri + 第三方音乐服务接入** 最实际。

## 1. 机制：HomePod 原生接入第三方音乐服务

Apple 当前 HomePod 手册（**Add and manage profiles on HomePod / 在 HomePod 上添加和管理个人资料**）里有 **“Connect media apps / 连接媒体 App”** 一节，步骤是：

1. 在 iPhone/iPad 上打开受支持的音乐服务 App，登录（如需），进入 App 设置，把服务“添加到 HomePod”；
2. 在“家庭”App → 右上角 … → **家庭设置 → 用户/People → 你的名字 → 已连接的媒体（Connected Media）**；
3. 点该音乐服务 → **在“家庭”中使用（Use in Home）**。

从 HomePod 软件 17.4 起，Siri 会学习你的偏好媒体服务，**不再需要手动设默认服务**，也不必每次都带 App 名。**但前提是这个服务接入了 HomePod；Spotify 没有接入。** 早期支持者包括 Pandora、Deezer、YouTube Music、TuneIn、iHeartRadio 等；国内 Apple 中国 2021 年新闻稿明确支持 QQ 音乐、网易云音乐、酷狗音乐。

> 注意：不要在当前系统里找“默认服务”开关——17.4 已移除；旧版教程里的“默认服务”只适用于旧系统。当前正确路径是“已连接的媒体 → 服务 → 在‘家庭’中使用”。

## 2. 网易云音乐：推荐先试这条

### 2.1 绑定步骤

菜单名会随 App 版本变化，常见有两条路径：

**路径 A（较新版本）**
1. 打开网易云音乐 App，登录你的账号；
2. 进入 **设置 → 智能家居 → HomePod 绑定**（有的版本在“更多/左上角头像”里）；
3. 选择 `HomePod`，开启绑定/授权。

**路径 B（教程截图里的旧版/常见路径）**
1. 打开网易云音乐，点左上角“更多”（三条线/头像）；
2. 在下方找到 **HomePod 绑定**；
3. 选择 `HomePod`。

然后在 iPhone 的 **家庭 App → 右上角 … → 家庭设置 → 用户/People → 你的名字 → 已连接的媒体（Connected Media）** → 点 **网易云音乐** → **在“家庭”中使用（Use in Home）**。这是当前 Apple 手册的完整路径（`r245688v9hlx`）；旧版教程里的“家庭设置 → 已连接的媒体”少了“用户 → 你的名字”和“在‘家庭’中使用”两步，容易找不到。

### 2.2 还要确认

- iPhone 与 HomePod 连的是**同一个 Wi-Fi**（当前 Apple 手册对个人资料/个人内容的要求）；
- iPhone 和 HomePod 的 **Siri 语言一致**（都用中文普通话）；
- 家庭 App → 家庭设置 → 用户/People → 你的名字：**打开“识别我的声音”**，并在 **“个人内容”** 里为 `HomePod` 打开（Apple 手册：语音识别后才能访问音乐资料库、播放列表和其他受支持的音乐服务）；
- iPhone“设置 → [你的名字] → iCloud → 已存至 iCloud → Siri”打开。

### 2.3 可以试的 Siri 说法

先显式带一次 App 名，让 Siri 学会：

- “嘿 Siri，**用网易云音乐播放我的红心歌曲**”
- “嘿 Siri，**用网易云音乐播放我的 [准确歌单名]**”
- “嘿 Siri，**用网易云音乐播放我喜欢的歌**”

之后再试不带 App 名：

- “嘿 Siri，**播放我的红心歌曲**”
- “嘿 Siri，**播放我的 [准确歌单名]**”

> 社区（小红书，低置信度）有反馈说“红心歌单”可能被 HomePod 放成“每日推荐”；所以先试“红心歌曲”或直接说准确歌单名。**“我的歌单”太泛，尽量说歌单的准确名字。**

如果 Siri 放成了 Apple Music，先明确带“网易云音乐”说一遍；不行就检查绑定是否真的成功。

### 2.4 置信度与失败后的退路

- 机制与“已连接的媒体”：**高**（Apple 当前手册 `r245688v9hlx`）。
- 网易云支持 HomePod：**有官方支持基础**（Apple 中国 2021 年新闻稿明确支持网易云/QQ/酷狗）；**当前 2026 App 的绑定入口**：**中**（中文教程带 App 截图，但不同版本路径有差异，需你在 App 里确认）。
- 如果网易云 App 里找不到绑定入口：
  - 把 App 更新到最新版，再找“设置 → 智能家居 / 更多 → HomePod 绑定”；
  - 退回 **iPhone 起播 + AirPlay 到 `HomePod`**；这仍然能出声，只是“Hey Siri 直接点歌单”变成“手机点一下”；
  - 也可以考虑把常用网易云歌单迁到 Apple Music（HomePod 原生最稳，但曲库/版权可能不全）。

## 3. Spotify：目前没有 HomePod 原生接入

### 3.1 现状

- HomePod 上没有 Spotify App；
- Spotify 没有出现在 HomePod 的“已连接的媒体”里；
- 2024 年 HomePod 17.4 的“Siri 学习偏好服务”明确不覆盖 Spotify；
- 2026 年的社区讨论/项目仍认为 Spotify 没有原生 HomePod 支持（Spotify Community 的 “Implement Native HomePod Support” 讨论、`herbertkokholm/homepod-spotify-connect` 等）。
- Apple 的 Siri 可以在 HomePod 上说“用 Spotify 播放……”，部分情况下它会**通过 iPhone 起播再 AirPlay 到 HomePod**，但这不是原生服务，成功率/行为会随版本变化，不能当作可靠方案。

### 3.2 可用做法

**做法 1：iPhone 起播 + AirPlay（最稳）**

1. iPhone 打开 Spotify，播放你的歌单；
2. 在 Spotify 播放页点“设备/AirPlay”，选 `HomePod`（或从控制中心 → 正在播放 → AirPlay 选 `HomePod`）；
3. 之后可以**试**对 HomePod 说“嘿 Siri，下一首 / 暂停 / 大点声”——已 AirPlay 到 HomePod 的音频，HomePod 的 Siri 是否稳定控制这些操作**待实测**（合理预期，但没有官方逐条确认）；
4. 若想语音“开始”播放 Spotify，可以试“嘿 Siri，用 Spotify 播放我的 [歌单名]”，看它是否会在 iPhone 上启动并 AirPlay；不稳定，失败就退回手动起播。

**做法 2：快捷指令 + “更改播放目的地”**

- 在快捷指令里用 **“更改播放目的地 / Set Playback Destination”** 选 `HomePod`，再调用 Spotify 的播放动作（如果当前 Spotify 版本提供“播放歌单/播放”快捷指令动作）或打开 spotify 链接；
- 需要你提供具体歌单的分享链接/URI，先在 iPhone 上实测 Spotify 是否暴露对应动作；
- 本质上仍是 iPhone 当音源，适合固定歌单 + 一个 Siri 口令，但不如网易云原生绑定干净。

**做法 3：换生态**

- 如果目标是“完全不动手机、对 HomePod 说一句就放我的歌单”，最可靠的是把歌单放进 **Apple Music**（HomePod 原生），或换用 **网易云音乐/QQ 音乐** 的原生绑定；
- 第三方桥接（Home Assistant / Music Assistant / 本地服务）也能把 Spotify 转到 AirPlay，但需要一台常开的机器，属于进阶折腾，现阶段不建议先上。

### 3.3 置信度

- Spotify 无原生 HomePod 接入：**高**（Apple 17.4 报道、Spotify 社区、2026 年文章一致）。
- “对 HomePod 说 Spotify 会经 iPhone 起播”：**中低**（有报道，但非官方、行为不稳定）。
- 快捷指令 + Spotify 动作：**中低**（取决于当前 Spotify 版本暴露的动作；需实测）。

## 4. 关于“自动播放”

你描述的“Siri 唤醒之后自动播放我的歌单”，在 HomePod 上可以拆成：

- **网易云 / QQ 音乐**：如果绑定成功且 Siri 认对歌单，就是一句“嘿 Siri，播放我的 [歌单名]”；这已经是“唤醒即播放”，不需要 Apple Intelligence；
- **Spotify**：没有 HomePod 原生绑定，只能 iPhone 起播 + AirPlay；或者用固定歌单的快捷指令（仍需 iPhone 参与）；
- 如果你要的是**定时/场景自动**（比如每晚 23:30 自动开始），HomePod 原生对第三方服务的自动化支持有限；最稳的是 Home 自动化 + Apple Music，或用一台常开的 iPhone/iPad 跑快捷指令自动化。先别为“全自动”牺牲稳定性，语音一句话通常就够。

## 5. 排错

| 现象 | 先检查 |
|---|---|
| “嘿 Siri，播放我的红心歌单”放了 Apple Music | 网易云 App 是否完成 HomePod 绑定；家庭设置 → 用户 → 你的名字 → 已连接的媒体 → 在“家庭”中使用；先带“用网易云音乐”说一遍 |
| “红心歌单”放成了“每日推荐”/别的列表 | 改说“播放红心歌曲”或准确歌单名（社区反馈，低置信度，需实测） |
| Siri 说找不到歌单/没有权限 | 歌单名是否准确；识别我的声音/个人内容是否打开；iPhone 与 HomePod 是否同 Wi-Fi；Siri 语言是否一致 |
| Siri 听不懂“网易云音乐” | 改用“用网易云音乐播放……”；或把歌单名改短；先测试 iOS 上 Siri 是否能识别 |
| Spotify 说“需要继续在 Spotify 中操作” | 正常；Spotify 没有 HomePod 原生集成，改用 iPhone 起播 + AirPlay |
| 绑定入口找不到 | 更新网易云 App；不同版本在“设置→智能家居”或“更多→HomePod 绑定”；仍没有就退回 AirPlay |

## 6. 5 分钟测试清单

1. 网易云 App 里完成 HomePod 绑定；家庭 App → 家庭设置 → 用户 → 你的名字 → 已连接的媒体 → 网易云音乐 → 在“家庭”中使用。
2. 对 `HomePod` 说：“**嘿 Siri，用网易云音乐播放我的红心歌曲**”。记录结果（成功 / 放成 Apple Music / 放成每日推荐 / 找不到 / 无反应）。
3. 再试：“**嘿 Siri，用网易云音乐播放我的红心歌单**”和“**用网易云音乐播放我的 [准确歌单名]**”，比较哪个能放对；记录结果。
4. 成功后再试不带 App 名：“**嘿 Siri，播放我的 [准确歌单名]**”，验证 Siri 是否已学会偏好。
5. Spotify：iPhone 打开一个歌单 → AirPlay 到 `HomePod` → 对 HomePod 说“下一首”，验证控制是否正常（待实测）。
6. 若 Spotify 想语音起播，试“**嘿 Siri，用 Spotify 播放我的 [歌单名]**”，记录它是成功、打开 App 还是报错。失败就固定用 iPhone 起播。

## 来源

- Apple HomePod 手册：*Add and manage profiles on HomePod*（同 Wi-Fi、识别我的声音、个人内容、Connected Media → Use in Home）— https://support.apple.com/guide/homepod/add-and-manage-profiles-r245688v9hlx/homepod
- Apple 中国：*在 HomePod 上添加和管理个人资料*（同上，中文）— https://support.apple.com/zh-cn/guide/homepod/add-and-manage-profiles-r245688v9hlx/homepod
- Apple 中国新闻稿（2021-11）：HomePod mini 支持 QQ 音乐、网易云音乐、酷狗音乐 — https://www.apple.com.cn/newsroom/2021/11/homepod-mini-is-available-in-bold-new-colors-starting-today/
- Apple：*Siri on HomePod*（Personal Requests 可运行 iPhone/iPad 快捷指令；Siri in iCloud）— https://support.apple.com/en-us/108397
- Apple：*HomePod 软件更新*（27.3 的 Siri AI 仅 HomePod mini 2；语言列表）— https://support.apple.com/en-us/108045
- MacRumors：*Apple Releases HomePod Software 17.4 With Music Preference Update*（非所有服务支持，Spotify 需经 iPhone/AirPlay）— https://www.macrumors.com/2024/03/07/apple-releases-homepod-software-17-4/
- iDownloadBlog：*HomePod's Siri now learns your default music app…*（Connected Media 列表；Spotify 不在内）— https://www.idownloadblog.com/2024/03/06/apple-ios-17-4-siri-homepod-default-music-app-change/
- ZOL：*homepodmini 如何播放网易云音乐*（网易云 HomePod 绑定入口，含截图；仅作路径参考）— https://xiazai.zol.com.cn/jiqiao/100404.html
- Spotify Community：*Implement Native HomePod Support*（长期功能请求，说明未原生支持）— https://community.spotify.com/t5/ideas/ideaprintpage/blog-id/ideas_live/article-id/223702
- 2026-12 社区项目：`homepod-spotify-connect`（说明 Spotify 仍无原生 HomePod/Connect 支持，需桥接）— https://github.com/herbertkokholm/homepod-spotify-connect
- MacObserver：*How to Play Spotify on Your HomePod*（Spotify 需 AirPlay）— https://www.macobserver.com/tips/how-to/play-spotify-homepod/
- 小红书（低置信度社区经验）：“红心歌单”可能被放成“每日推荐”，改说“红心歌曲”— https://www.xiaohongshu.com/discovery/item/68e79162000000000700b235
