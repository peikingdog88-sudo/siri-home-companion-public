# HomePod 触发快捷指令 / Personal Content：可行性与坑

> 目标：`嘿 Siri，夜聊` → HomePod 收音 → iPhone 执行快捷指令 → 调 DeepSeek/OpenAI → Siri 朗读回复 → 循环聊到你说“晚安”。
>
> 结论：**技术上可行**，但不是 HomePod 自己跑 AI；它靠 **Siri + 快捷指令 + 个人内容/个人请求**，把快捷指令交给 iPhone/iPad 执行，iPhone 再把 API 请求发出去。所以 **iPhone 要在同一 Wi-Fi、开机、在附近，并允许锁屏运行快捷指令**。HomePod 软件 27.3 的 Siri AI 只支持 mini 2，且不含中文，这台 mini 1 用不了。

## 1. 为什么不是“HomePod 直连 AI”

- HomePod mini 1（`AudioAccessory5,1`）没有 App Store，不能装 DeepSeek/OpenAI App；
- 它的 Siri 不是 Siri AI（Siri AI 仅 HomePod mini 2，27.3 首发语言为英/法/日/韩/葡/西，不含中文）；
- 可行路径是 **快捷指令**：
  - Apple 文档明确：**个人请求（Personal Requests）** 可以“**run Siri Shortcuts on your iPhone or iPad**”；
  - ClawPod 项目也是这个架构：HomePod 作为代理，真正运行 iOS 快捷指令的是 iPhone（via Apple Personal Content）；
  - 快捷指令负责：`Ask for Input`（Siri 语音转文字）→ `Get Contents of URL`（POST 到 DeepSeek/OpenAI）→ `Show Result` / `Speak Text`（Siri 朗读）→ 循环。

## 2. 一次性设置（按顺序）

### 2.1 基础条件

- iPhone 与 HomePod 连**同一个 Wi-Fi**（Apple 当前手册 `r245688v9hlx` 对个人资料/个人内容的要求）；
- 两者登录同一个 Apple 账户/同一个“家庭”；
- HomePod 名称 `HomePod` 已在你 Apple ID 下（在家庭 App 里确认）；
- iPhone 和 HomePod 的 Siri 语言一致（中文普通话）；iPhone 打开“嘿 Siri”；
- iPhone 设置 → [你的名字] → iCloud → 已存至 iCloud → **Siri 打开**（Apple 文档要求）。

### 2.2 家庭 App：识别我的声音 + 个人内容

1. iPhone 打开 **家庭 App**；
2. 右上角 **… → 家庭设置**；
3. **用户 / People → 你的名字**；
4. 打开 **识别我的声音 / Recognize My Voice**；
5. 点 **个人内容 / Personal Content**，为 `HomePod` 打开开关（旧版本可能叫 **个人请求 / Personal Requests**）。

> Apple 当前手册（`r245688v9hlx`，中文）原话：打开“识别我的声音”后，可以“轻点‘个人内容’，然后为要用于请求的 HomePod 扬声器打开‘个人内容’”。Personal Content / Personal Requests 就是让 HomePod 能调用你 iPhone 上 Messages、日历、快捷指令等个人内容的开关。Apple 还提示：Siri 回应个人内容请求时，iPhone 会收到通知；不想收到可在个人资料里关闭“活动通知”。
>
> 如果家庭设置里找不到“个人内容”，先确认：① iPhone 与 HomePod 同 Wi-Fi；② 家庭 App 是最新；③ 你的账户是家庭成员；④ 在 `HomePod` 的设备设置里也看看有没有“个人内容/个人请求”。

### 2.3 iPhone 快捷指令隐私

导入快捷指令后：

1. 快捷指令 App → 长按对应快捷指令 → **编辑** → 右上角 **…/详情**（或信息按钮）；
2. 打开 **锁定时允许运行 / Allow Running When Locked**（这是 Siri 锁屏时能跑的关键）。`夜聊`、`夜聊GPT`、`夜聊朗读`、`夜聊GPT朗读`、**以及 `路由测试`** 都要打开；
3. 如果看到 **允许访问 / Allow this shortcut to access** 或网络权限，允许访问 `api.deepseek.com`（或 `api.openai.com`）；首次运行时系统也可能弹网络权限，选允许；
4. 保持 Siri 语言和快捷指令名称匹配。

### 2.4 导入

- 先完成 §2.1–§2.2 的识别我的声音/个人内容，再导入。
- **路由测试**：`shortcuts/路由测试.shortcut` AirDrop 到 iPhone → 添加 → 详情里打开“锁定时允许运行” → 对 `HomePod` 说“嘿 Siri，路由测试”；验证 HomePod 路由/收音/Show Result。测试完可删。
- **正式版（只选一个）**：`shortcuts/夜聊.shortcut`（DeepSeek）或 `shortcuts/夜聊GPT.shortcut`（OpenAI）AirDrop 到 iPhone → 点开 → **添加快捷指令** → 粘贴 API Key → 其余默认 → 保存。内部 UUID 已按版本确定性重映射、互不共享；但两个都导入时 Siri 仍可能路由混淆，建议只留一个入口。
- **朗读备用版**：如果 `路由测试` 或正式版复述/显示但不朗读，导入 `shortcuts/夜聊朗读.shortcut`（或 `夜聊GPT朗读.shortcut`），步骤相同；它把回复改成显式 `Speak Text`。
- 导入时会依次问 4 项：
  1. **API Key**（粘贴 DeepSeek / OpenAI 平台的 key）；
  2. API 地址（默认已填，直接下一步）；
  3. 模型名（默认已填，直接下一步）；
  4. 人设 / system prompt（默认是Siri，直接下一步）。
- **名称来自文件名**：`夜聊.shortcut` → `夜聊`，`夜聊GPT.shortcut` → `夜聊GPT`，`路由测试.shortcut` → `路由测试`。保持文件名，别让 AirDrop/文件 App 加 `(1)` 后缀；导入后尽量别改名——改名可能让“新聊天”的自引用失效。要改名最好用 `build_shortcuts.py` 按新名字重新生成。
- **API Key 安全**：不要把你的 Key 发到对话、邮件、截图或共享快捷指令里；只在导入时本地粘贴。Key 会存在快捷指令里并随 iCloud 同步；填过 Key 的 `.shortcut` 不要转发。若怀疑泄漏，立刻在平台吊销重建。

## 3. 它到底在哪运行？锁屏/离开会怎样？

- 按 Apple 文档和 ClawPod 实践：**HomePod 说“夜聊” → 快捷指令在 iPhone/iPad 上执行**；iPhone 做语音识别后的文本/网络请求，HomePod 负责收音和放音。
- 因此：
  - **iPhone 必须开机、在附近、与 HomePod 同一 Wi-Fi**；
  - **快捷指令必须允许锁屏运行**；
  - **个人内容/识别我的声音必须打开**，否则 HomePod 可能说“我不能在这里做”或直接走内置 Siri；
  - 如果 iPhone 不在/关机，HomePod 不能替你完成 API 请求（它不是独立 AI 设备）；
  - 用 GPT 版时，网络请求从 iPhone 发出，所以 **iPhone 需要能访问 OpenAI**（代理/VPN 或中转 URL）；用 DeepSeek 版则直接访问 DeepSeek；
  - 锁屏时 HomePod 通过 Siri 播报回复；如果回复没有被朗读，见下面“如果没声音”。
- 如果只想在 iPhone 上测试，也可以不开 HomePod：锁屏后对 iPhone 说“嘿 Siri，夜聊”。
- 本次给你的版本**删掉了原版写 iCloud 聊天记录、复制剪贴板等步骤**：不要求 iCloud Drive，聊天内容不落盘；上下文只在一次会话内保留，退出/超时后下次是新的对话。这样更安静也更保护隐私。注意：你说的话仍会发送给 DeepSeek/OpenAI 处理；不要把密码、身份证号等敏感信息说给任何 API。

## 4. 2026 年已知的坑

### 4.1 HomePod 不认快捷指令 / 走了内置回答

Apple 开发者论坛有 HomePod mini（audioOS 26.4）的帖子：快捷指令不被识别，Siri 转而执行内置命令；用户做了重新同步、重装、重启、关闭再打开个人请求等，仍未解决。说明 **HomePod 的 Siri 快捷指令路由在某些版本上确实会抽风**，不一定是你的配置问题。

**可试的排错顺序：**

1. 先在 iPhone 锁屏用 Siri 说“夜聊”——iPhone 能跑，说明快捷指令、API Key、网络都 OK；
2. 再对 HomePod 说：**“嘿 Siri，夜聊”**；如果不行，试 **“嘿 Siri，运行快捷指令 夜聊”** / **“嘿 Siri，运行 夜聊”**；
3. 确认家庭 App 的识别我的声音 + 个人内容已开；iPhone 与 HomePod 同 Wi-Fi；
4. 给快捷指令改一个更独特的名字（如“Siri电台”“睡前聊聊”），避免和音乐/联系人/系统命令混淆；改完重新在 iPhone 上测；
5. 重启 HomePod、重启 iPhone；必要时重新导入快捷指令；
6. 如果 HomePod 始终不认，先用 iPhone 锁屏 Siri 作为替代（同样能语音聊天，只是不用 HomePod 的麦克风/扬声器）。

### 4.2 HomePod 27 的网络/快捷指令 bug

Homebridge 社区报告：tvOS 27 beta 上，**HomeKit 家庭自动化**里的快捷指令如果调用 URL/webhook，会在 Home Hub 上静默失败或崩溃。注意这说的是“家庭自动化快捷指令在 Home Hub 上跑”的场景，不等于“Siri 触发的快捷指令在 iPhone 上跑”。我们的设计让快捷指令在 iPhone 上执行，尽量避开 Home Hub 的限制；但如果你的 HomePod 27 上 Siri 触发的快捷指令也出现“说完了没反应/超时”，可以：

- 用 iPhone 锁屏 Siri 先确认链路；
- 试 DeepSeek 直连（排除 OpenAI 代理问题）；
- 若一直失败，改用“手机当麦克风/扬声器”的快捷指令，或等系统更新。

### 4.3 名称与语音识别

- 快捷指令名最好 **2–3 个词、读音独特**；“夜聊”可能被听成“也聊/夜聊”；先实测；
- 不要叫“播放音乐”“晚安”“Siri”等系统命令；
- Siri 语言与快捷指令文本语言一致；中文回复用中文 Siri 语音；
- **只保留一个正式版**（`夜聊` 或 `夜聊GPT`）；`路由测试` 验证后可删；内部 UUID 已按版本确定性重映射、互不共享，但两个都导入时 Siri 仍可能路由混淆，建议只留一个入口；
- 名称来自文件名。保持 `夜聊.shortcut` / `夜聊GPT.shortcut` 原名，导入后尽量别改名；改名可能让“新聊天”自引用失效（正常聊天不受影响）。如果 Siri 总把“夜聊”识别成别的，更好的做法是用 `build_shortcuts.py` 按新名字重建；临时改名后先测“新聊天”是否还正常。

### 4.4 如果没声音

主版沿用 ChatGPT-Siri 的 `Show Result` 来输出回复；Apple/HowToGeek/iMore 的教程和论坛说明，HomePod 在 voice-only 场景会把 `Show Result` 或 `Speak Text` 读出来。但**本设备/本系统版本未实测**。为了不让你卡在往返上，我已经准备了显式 `Speak Text` 的备份版：

- `夜聊朗读.shortcut`（DeepSeek）、`夜聊GPT朗读.shortcut`（OpenAI）：把两个 `Show Result` 换成 `Speak Text`（ClawPod 同款思路），其余相同；
- 如果 `路由测试` 复述了但没声音：直接导入朗读版，不要先调 API；
- 如果 `路由测试` 完全没反应/走了内置 Siri：朗读版也救不了，这是路由/Personal Content 问题；
- 也可以先检查 iPhone 音量、静音、Siri 语音反馈、Siri 语言。

### 4.5 API Key / 模型问题

- Key 检查实际是 `WFCondition 100 = has any value`（只要求非空）；上游带的多余 `sk-` 比较字面量在本交付中已删除。**任何非空 Key（官方或中转）都会放行**，真正的 401/403 由 API 错误分支提示；`test_api.sh` 也接受任意非空 Key。粘贴时尽量不要带前导空白/换行；
- 错误标题已改为“请求失败”，提示会覆盖“Key 未填/无效/URL/模型/网络/余额”几种情况；若提示“请求失败”，先检查 Key、URL、模型是否同一家、是否欠费/限流；
- URL、模型、Key 必须属于同一家：DeepSeek URL + `deepseek-chat` + DeepSeek key；OpenAI URL + `gpt-5.2`（或你账号可用的模型）+ OpenAI key；混搭会 401/404；
- **DeepSeek 尽量不用带思考/推理的模型**（如 `deepseek-reasoner`，或默认开思考的 `deepseek-flash`）：ChatGPT-Siri 的 issue #172 里，有用户反馈“语音询问时 Siri 说出错、文本询问正常”，并**怀疑**是思考太久导致超时；改 `deepseek-chat` 后正常。若要用 flash，需在请求体加 `thinking: {type: disabled}`，本快捷指令未加这个字段；
- 国内用 OpenAI 需要代理；如果快捷指令走系统代理失败，可以先把 URL 换成你信任的 OpenAI 兼容中转（注意隐私/费用），或先用 DeepSeek；
- 可先用 `scripts/test_api.sh` 在 Mac 上验证 key/网络（同一 key、同一模型）；但 iPhone 的网络环境可能不同，仍以 iPhone 实测为准。

### 4.6 空输入与退出词（未验证行为）

- **没有显式空输入保护**：`Ask for Input` 的输出直接进入后续流程；不说话时快捷指令会停在询问输入，Siri 超时/你退出后本次会话结束——这是 Siri 行为，不是显式判断。若 Siri 在取消/超时时返回空字符串，仍可能构造空的 user 消息发一次请求。请实测（不说话等超时，看 API 是否被调用/是否有回复）；如果需要，我可以加一个 `If user-input is empty → Exit`。
- **退出词是“包含任一关键词即退出”**（上游 1.3.1 语义）：退出表含“退出/再见/拜拜”等短词，所以“我想退出这段关系”“再见，明天聊”这类正常句子可能提前退出；“晚安。”带标点是否命中、整句是否漏判，需要按真实 Siri 转写实测。
- 如果不希望误退出，可以在快捷指令里把退出词改成更明确的短语（如只保留“退出聊天”“晚安”），或改成精确匹配；测试时请刻意说“晚安。”、“晚安，Siri”、“我睡了，明天见”、“我想退出这段关系”等观察。

## 5. 5 分钟测试清单

0. **先完成设置**：§2.1 同 Wi-Fi/Siri iCloud；§2.2 家庭 App → 家庭设置 → 用户 → 你的名字 → 识别我的声音 + 个人内容（为 `HomePod` 打开）。没做这一步，测试会假失败。
1. **零网络路由测试**：AirDrop `路由测试.shortcut` → 添加 → 详情里打开 **锁定时允许运行** → 对 `HomePod` 说“嘿 Siri，路由测试” → 应听到“测试：随便说句话，我会复述一遍。” → 说一句 → 应复述“我听到了：……”。这一步验证 HomePod → 快捷指令 → Ask for Input → Show Result；通过后可删。失败先修这一层（个人内容/识别我的声音/名称/同 Wi-Fi/锁定时允许运行），不要怀疑 API。
   - 复述了但没声音 → 直接换 `夜聊朗读`，不要先调 API。
   - 完全没反应/走内置 Siri → 路由/Personal Content 问题。
2. **导入 + Key（只选一个正式版）**：AirDrop `夜聊.shortcut`（或 `夜聊GPT.shortcut`）→ 添加 → 粘贴对应平台的 API Key → 其余默认 → 保存；详情里打开 **锁定时允许运行** 和 API 域名访问。
3. **手动跑**：快捷指令 App 里点运行 `夜聊`，输入“今天有点累”，应看到/听到简短回复；再输入“晚安”，应回“晚安，好梦。”并结束。
4. **iPhone 锁屏 Siri**：锁屏，说“嘿 Siri，夜聊”，确认能对话并朗读。
5. **HomePod**：对 `HomePod` 说“嘿 Siri，夜聊”，听到“我在。今天想聊点什么？”；说一句；再试“晚安”，确认能结束。
6. **边界行为（可选）**：说“晚安。”、“晚安，Siri”、“我睡了，明天见”、“我想退出这段关系”，看退出词是误退出还是漏判；不说话等超时，看是否误发请求。
7. **记录失败点**：
   - 没反应/走内置 Siri → 个人内容/识别我的声音/名称/同 Wi-Fi/锁定时允许运行；
   - 快捷指令跑了但没声音 → 换 `夜聊朗读`/`夜聊GPT朗读`；
   - “请求失败” → Key/URL/模型/余额/网络/代理；
   - “无法连接/超时” → 网络/代理；先用 DeepSeek 直连排除。

## 6. 设计取舍（为什么选 ChatGPT-Siri 1.3.1 改）

- 它现成支持 HomePod、连续对话、退出/新聊天、自定义 OpenAI 兼容 URL/模型/Key/系统提示，且有约 3.6k–3.7k stars（2026-12 约 3,656）；
- 我们做了最小改动：默认 DeepSeek/OpenAI、中文睡前人设、中文提示、移除 iCloud 聊天记录/剪贴板、错误提示改清楚、导入时只问关键 4 项、增加 `Show Result` 主版 + `Speak Text` 备份版；
- 代价：没有跨夜持久记忆（每次“夜聊”新开会话）；没有工具调用/联网；长对话只保留本次会话上下文；没有显式空输入保护；HomePod 快捷指令路由本身有系统级不确定性；
- 如果实测 HomePod 这条路不稳，或者你希望“跨夜记得我昨晚聊了什么 / API Key 不出现在手机”，下一步可以做个本地小服务 + ClawPod 风格的 `Speak Text` 快捷指令；但需要 iPhone 能访问那台服务（同一 Wi-Fi 或公网/隧道），复杂度更高，建议先跑通零服务器版本。

## 来源

- Apple：*Siri on HomePod and HomePod mini*（Personal Requests 可 run Siri Shortcuts on your iPhone or iPad；Siri in iCloud）— https://support.apple.com/en-us/108397
- Apple HomePod 手册：*Add and manage profiles on HomePod*（同 Wi-Fi、识别我的声音、个人内容、Siri iCloud、Connected Media → Use in Home、活动通知）— https://support.apple.com/guide/homepod/add-and-manage-profiles-r245688v9hlx/homepod
- Apple 中国：*在 HomePod 上添加和管理个人资料*（同上，中文）— https://support.apple.com/zh-cn/guide/homepod/add-and-manage-profiles-r245688v9hlx/homepod
- Apple：*Access personal content and requests on HomePod* — https://support.apple.com/guide/homepod/access-personal-content-and-requests-apde0a4edb55/homepod
- Apple：*Use Siri to run shortcuts with your voice*（HomePod 可启动快捷指令）— https://support.apple.com/guide/shortcuts/run-shortcuts-with-siri-apd07c25bb38/ios
- ClawPod：README / SHORTCUT.md（HomePod 作为代理、iPhone 执行、Personal Content、Allow Running When Locked、Speak Text 循环）— https://github.com/algal/clawpod
- ChatGPT-Siri 1.3.1：README（HomePod 支持、自定义 URL/model/key、连续对话、退出命令）— https://github.com/Yue-Yang/ChatGPT-Siri
- ChatGPT-Siri issue #172：有用户反馈 DeepSeek 语音询问超时、改 `deepseek-chat` 后正常（并怀疑是思考模式导致）— https://github.com/Yue-Yang/ChatGPT-Siri/issues/172
- HowToGeek：*My HomePod is finally useful now that it's running Home Assistant's own voice assistant*（Ask for Input + 最终 Show Content 由 HomePod 朗读）— https://www.howtogeek.com/my-homepod-is-finally-useful-now-that-its-running-home-assistants-voice-assistant/
- iMore：*Siri Shortcuts now work on the HomePod and Apple Watch*（Show Result 到达该步时 Siri 会朗读；Show Result 与 Speak Text 都能在 HomePod 发声）— https://www.imore.com/siri-shortcuts-now-work-homepod-and-apple-watch
- Apple Developer Forums：#822549（HomePod mini audioOS 26.4 不认快捷指令、走内置回答）— https://developer.apple.com/forums/thread/822549
- Homebridge Dummy #483：tvOS/HomePod 27 上家庭自动化快捷指令调用 webhook 失败 — https://github.com/mpatfield/homebridge-dummy/issues/483
- Apple：*HomePod 软件更新*（27.3 Siri AI 仅 mini 2，语言列表）— https://support.apple.com/en-us/108045
- Apple Newsroom：*Apple announces the next generation of HomePod mini*（Siri AI 首批地区为美/澳/加/印/新/南非/英，不含中国大陆）— https://www.apple.com/au/newsroom/2026/10/apple-announces-the-next-generation-of-homepod-mini/
