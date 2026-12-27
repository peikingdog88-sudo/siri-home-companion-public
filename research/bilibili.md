# B 站 → HomePod：为什么 iPhone Air 会烫，以及低热听法

> 结论：**HomePod mini 第一代只支持 AirPlay 音频，不支持蓝牙音频、也没有屏幕。** 你用 B 站 App 推到 HomePod 时，手机很可能仍在做视频解码/编码、屏幕或 Wi-Fi 持续工作，再叠加充电，iPhone Air 这种薄机身就会明显发热。先试 **B 站“听视频”+ 锁屏 + 不充电**；不行就把音源换成 iPad 或 Mac，让 iPhone Air 退出这条链路。
>
> **重要更正**：macOS 27 新增的“把 HomePod 设为 Mac 默认扬声器”的低延迟功能，**不适用于你的设备**——它要求 Wi-Fi 6E 或更新的 Mac（macOS 27.3+）和 HomePod mini 2 / HomePod（第 2 代）或更新机型；你的 MacBook Air M2 是 Wi-Fi 6，HomePod 是 mini 1。Mac 仍可能用**标准 AirPlay** 把音频送到 HomePod，但不能按“官方低延迟扬声器”来期待，且当前这台 Mac 还连不上 HomePod（见主 README）。

## 1. 现在走的到底是什么协议？

HomePod mini（`AudioAccessory5,1`）的无线音频只有 **AirPlay 2**（AirPlay/RAOP），不是蓝牙音箱，也不能当普通蓝牙音频接收器。B 站 App 里的“投屏/设备”或 iOS 控制中心的“屏幕镜像/正在播放”可能对应几种不同路径：

| 路径 | 怎么看 | 手机负担 | 对 HomePod 的效果 |
|---|---|---|---|
| **AirPlay 音频**（App 的音频会话/AirPlay 路由） | 控制中心“正在播放”卡片显示输出为 `HomePod`；锁屏后音频可继续 | 一般较轻；但 B 站是否仍在后台解码视频取决于 App | HomePod 出声 |
| **屏幕镜像** | 控制中心“屏幕镜像”按钮高亮/正在镜像 | 很重：屏幕采集 + H.264 编码 + Wi-Fi + 屏幕常亮 | HomePod 没有屏幕，画面没有意义；可能直接失败或只出声音 |
| **B 站 App 内“投屏”** | B 站播放页右上角投屏按钮；可能显示“正在投屏/换设备” | 取决于实现：可能是 AirPlay 视频/音频；B 站客户端对 HomePod 的适配一直很怪 | HomePod 只出声音 |
| **蓝牙** | 蓝牙设置里连接 | 不适用 | HomePod mini 不能当蓝牙音箱 |

你可以用 30 秒判断：

1. 放 B 站时下拉控制中心：
   - “屏幕镜像”卡片是否高亮/显示正在镜像？如果是，就是屏幕镜像，先关掉。
   - “正在播放”卡片右上角的 AirPlay 图标点开，输出是不是 `HomePod`？如果是，说明走的是 AirPlay 音频/视频路由。
2. 锁屏：锁屏后 B 站声音是否继续、画面是否停止？如果 App 还在后台跑视频解码，耗电/发热仍可能高。
3. 看电池：设置 → 电池 → 最近 24 小时/10 天，看是 B 站还是“屏幕镜像/系统”占大头。屏幕镜像通常单独计一项。

## 2. 为什么会这么烫？

- **视频解码**：1080p/60fps/HDR 的 B 站视频本身就要持续解码；iPhone Air 机身薄、散热面积小。
- **AirPlay 发送端的额外工作**：如果 B 站走的是 AirPlay 视频或屏幕镜像，手机还要实时编码/采集；HomePod 没有屏幕，这部分工作对“听”毫无收益。
- **屏幕与充电叠加**：屏幕常亮 + 边充边放 + Wi-Fi/蜂窝一起工作，温度会明显高于纯音频。
- **App 自身的问题**：V2EX（2023）上有用户直接把“**b 站用 AirPlay 在 HomePod 播放音频**”列为会引起手机异常发热的 App 场景；TGFC（2021）也有用户反馈 B 站客户端和 HomePod“八字不合”，Safari 网页端反而正常。**这些是历史用户反馈，不是 iPhone Air / iOS 27 的专项测试**，但和你的体感一致。
- **iPhone Air / iOS 27 的背景因素**：也有用户报告 iPhone Air 在 iOS 27 下整体更容易热。如果你的手机在不看 B 站时也烫，那就不是单一 AirPlay 问题；先排除系统/充电/信号因素。

## 3. 低热方案（按推荐顺序）

### 方案 A：B 站“听视频”+ AirPlay + 锁屏 + 不充电（先试，零成本）

B 站官方有“听视频”模式，只保留音频、隐藏画面，明显降低解码/屏幕负担：

1. 打开 B 站视频，点播放页右上角的**耳机图标**（部分版本是右上角“…” → **听视频**）；
2. 进入音频播放界面后，确认输出/AirPlay 选 `HomePod`（如果“听视频”界面里没有，先在播放页选择 AirPlay 输出到 HomePod，再进听视频）；
3. **锁屏**，别让屏幕常亮；
4. **先不充电**做 10–15 分钟测试；如果必须充电，等手机凉下来再充。

为什么先试它：不改设备、不花钱；如果 B 站的发热是“视频解码+屏幕”造成的，这一步就能明显改善。若“听视频”下仍然烫，说明 B 站 AirPlay 路径本身有问题，跳到 B/C。

### 方案 B：用 iPad / 旧 iPhone 当音源（如果你有）

**我不确定你是否有可用的 iPad**（用户背景只提到 iPhone Air、MacBook Air M2、HomePod mini；如果你没有，直接跳过这条）。如果你有 iPad 或旧 iPhone 在HomePod/手边：

1. 设备装 B 站，登录同一账号；
2. 同样用“听视频”模式，AirPlay 到 `HomePod`；
3. iPad 可以插电、电池更大，烫也烫不到 iPhone Air；
4. iPhone Air 退出链路，只用来收消息。

如果符合条件，这是**最省事、最可能立刻解决**的方案之一。没有 iPad 的话，优先试 Mac（解决网络后）或旧 iPhone/Apple TV。

### 方案 C：用 Mac 播放 B 站，再把音频送到 HomePod

**先纠正一个常见误解**：macOS 27 的“HomePod 作为 Mac 默认扬声器”是低延迟点对点 AirPlay；Mac 侧要求 **macOS 27.3+**（HomePod 软件 27.2+ 是 HomePod 侧要求），并且：

- Mac：**Wi-Fi 6E 或更新**；
- HomePod：**HomePod mini 2 / HomePod（第 2 代）或更新**，HomePod 软件 27.2+；
- 同一 5 GHz 频段、距离 3 米内。

你的 **MacBook Air M2（Mac14,2，Wi-Fi 6，macOS 27.2.1）** 和 **HomePod mini 1** 都不满足（Wi-Fi 6 不是 6E、系统低于 27.3、HomePod 是 mini 1），所以**不要指望“系统设置 → 声音 → 输出”里出现这个低延迟 HomePod 选项**。但 Mac 仍可能通过**标准 AirPlay** 把 Safari/音乐 App 的音频送到 HomePod（延迟可能 1–3 秒，经验值，听播客/听视频足够）。是否可用取决于网络和 macOS 版本，需要实测。

做法：

1. 让 Mac 和 HomePod 连到**同一个可达的 Wi-Fi**（现在这台 Mac 连不到 HomePod，见主 README 的网络诊断；先解决隔离/SSID 问题）；
2. Mac 上用 **Safari 打开 B 站网页版**（有用户反馈 Safari 网页端比 B 站客户端更稳）；如果想更省电，可用第三方 BiliFM/Bilibili-Listen 这类“网页听视频”插件把视频降为音频（非官方，注意可用性；这类扩展会读取页面/账号语境，安装前确认权限与隐私风险，优先用官方“听视频”）；
3. 播放后，点 macOS 菜单栏的**控制中心 → 声音**，或“系统设置 → 声音 → 输出”，看有没有 `HomePod`；也可以点“正在播放”/音量图标旁的 AirPlay 输出选择；
4. 选中 `HomePod`，Mac 上会显示 AirPlay 输出；把 Mac 插电，屏幕可以关/调暗；
5. 如果“声音”里根本没有 HomePod，而系统又提示需要 Wi-Fi 6E 低延迟，那就说明这台机器只能放弃 Mac 路线，改用 iPad/旧 iPhone。

注意：标准 AirPlay 不是“低延迟”模式，延迟可能 1–3 秒（经验值，待实测）；听 B 站音频可以接受，看视频口型会不同步。

### 方案 D：下载/提取音频后本地播放（进阶）

用 `yt-dlp` 或 B 站音频提取工具把常听的内容下到 Mac/iPhone，作为本地音频播放，再 AirPlay。适合固定节目/音乐，不适合随便点开一个视频；部分内容需要登录/大会员，且请遵守平台条款。`yt-dlp` 本机已安装。

### 方案 E：换设备

如果有 Apple TV、旧 iPhone、iPad、Mac mini 常开，都可以把 B 站播放从 iPhone Air 转移出去；HomePod 只负责出声。当前最值得先试的是 B（**如果你有** iPad/旧 iPhone）和 C（Mac 标准 AirPlay，需先解决网络）；没有 iPad 就优先试 A + C。

## 4. 充电与发热的安全建议

- **热的时候不要边充边放**：iPhone Air 在高温下充电会更热，也可能触发充电限制/损伤电池；先暂停，凉下来再充。
- 摘掉厚壳；别放在床上/被子上（散热更差）；避免阳光直射。
- 用“听视频”+ 锁屏，避免屏幕常亮；降低亮度。
- 如果 15 分钟内明显烫手、掉电很快，或出现“温度过高”提示：停止使用、关机/移出充电，等冷却；频繁出现要去检查电池/系统。
- 如果你用 iPad/Mac 当音源，让 iPhone Air 留在凉快的地方充电，别让它参与 AirPlay。

## 5. 10–15 分钟对比测试（判断有没有效）

按同一视频/音量，分别测 10–15 分钟，记录“烫不烫、掉电百分比、是否边充”：

| 方案 | 手机角色 | 期望 |
|---|---|---|
| A. B 站“听视频”+ AirPlay + 锁屏 + 不充电 | iPhone Air | 比原来明显凉/掉电慢 |
| 原方案（B 站投屏/屏幕镜像/边充） | iPhone Air | 烫、掉电快（对照） |
| B. iPad 听视频 + AirPlay | iPhone Air 不参与 | iPhone Air 不热；iPad 可能温热但可插电 |
| C. Mac Safari + 标准 AirPlay | iPhone Air 不参与 | iPhone Air 不热；Mac 插电 |
| 单纯手机外放 B 站，不 AirPlay | iPhone Air | 作为“视频本身”的对照 |

如果 A 已经够凉，就先用 A；如果 A 仍烫，直接上 B 或 C。

## 6. 给你的具体建议

1. **先试 A**：B 站“听视频”+ 锁屏 + 不充电 + AirPlay 到 `HomePod`。
2. 如果 A 不行，**有 iPad/旧 iPhone 就用它**（方案 B）；**不确定你有没有 iPad**，没有就跳过去试 C。这是最快让 iPhone Air 解脱的办法。
3. Mac 路线要等两个条件：网络能互通 + 标准 AirPlay 可选 `HomePod`；不要为了“Mac 默认扬声器”去折腾，你的硬件不支持低延迟版。
4. **不要把 iPhone Air 长期当床头 B 站音源**，尤其是边充边放；它的散热和电池不是为这个场景设计的。

## 来源

- Apple：*Use HomePod as the default speaker for Mac*（系统要求：Wi-Fi 6E Mac、macOS 27.3、HomePod mini 2/HomePod 2、同一 5 GHz 频段、3 米内）— https://support.apple.com/en-us/149759
- Apple 中国：*将 HomePod 用作 Mac 的默认扬声器*（同上，中文）— https://support.apple.com/zh-cn/149759
- Apple 中国新闻稿：*Apple 宣布推出新一代 HomePod mini*（脚注：所有配备 Wi-Fi 6E 或更高版本的 Mac 支持该功能）— https://www.apple.com/cn/newsroom/2026/10/apple-announces-the-next-generation-of-homepod-mini/
- Apple：*HomePod 软件更新*（27.2 起支持“HomePod 与 Mac 搭配使用”；27.3 修复与 Mac 的连接问题）— https://support.apple.com/zh-cn/108045
- V2EX（2023 历史反馈）：*开个贴吐槽一下还会让手机异常发热的 APP*（有用户列出“b 站用 airplay 在 homepod 播放音频”）— https://global.v2ex.co/t/979557
- TGFC（2021 历史反馈）：*[音响] 我这是姿势不对么？（homepod）*（B 站客户端 AirPlay 表现异常，Safari 网页端正常）— https://tgfcer.com/viewthread.php?action=printable&tid=8341419
- 腾讯应用宝 / 小红书：B 站“听视频”入口（播放页右上角耳机图标）— https://sj.qq.com/blog/1747725686000
- php.cn：*b 站怎么用听视频功能*（右上角“… → 听视频”，可锁屏继续播放）— https://m.php.cn/faq/1745874.html
- GitHub：BiliFM（网页端后台音频模式，暂停视频解码）— https://github.com/baicai-1145/BiliFM
- MacRumors 论坛：*iPhone Air - Weird overheating since updating to iOS27*（背景参考，非本文结论）— https://forums.macrumors.com/threads/iphone-air-weird-overheating-since-updating-to-ios27.2490290/
