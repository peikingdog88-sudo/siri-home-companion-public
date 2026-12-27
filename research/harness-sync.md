# DeepSeek Harness 会话同步核查（2026-12-28 03:50）

用户贴了一段“Harness AI 托管服务 / harness-ai-server / serverUrl / v0.6.4”的分析，怀疑 Mac 的 DSH 没把会话推上去。以下是对**这台 Mac 实际安装**的核查结果。

## 安装事实

- `/Applications` 里只有 `DeepSeek Harness.app` 和 `ChatGPT.app`；没有 `Harness AI.app`；`~/Library/Application Support`、`~/Library/Preferences`、`~/.config` 下没有 `*harnessai*` / `*harness-ai*` 文件。
- DeepSeek Harness 版本：**0.2.2-rc.5**（`Info.plist` 的 `CFBundleShortVersionString` / `CFBundleVersion`）。
- profile：`~/.dsh/profiles/desktop/package.json` 只挂 `@deepseek-ai/dsh-base` + `@deepseek-ai/dsh-web-app`；`cordis.patch.yml` 只有模型（`provider: deepseek-account`、`model: deepseek-flash`）和 UI 设置；**没有 remote/phone bridge/托管同步插件**。
- 在安装包中搜索 `harnessai.io`、`serverUrl`、`harness-ai-server`：**0 命中**。因此不存在“serverUrl 填错/为空”这种可改项；这也说明贴文里的 Harness AI 架构（`harness-ai-desktop`、v0.6.4、180 秒未就绪）与这台机器上的 DeepSeek Harness 0.2.2-rc.5 不是同一套。
- 账号是 DeepSeek 账号（`deepseek-account`）；没有 harnessai.io 账号配置。

## DSH 里确实有“会话日志上传”，但不是手机可读的托管会话

安装包里有 `@deepseek-ai/dsh-session-log-deepseek`：

- 说明：面向启用官方 DeepSeek 请求元数据的部署，**增量上传规范会话日志**；`dsh_session_log` 请求字段、`session-log-deepseek/delivery-accepted` 水位、`throughSeq`、`maxBytes`、请求失败重试等。
- 它是把会话日志**附在官方 DeepSeek LLM API 请求里**上传用于官方请求；不是“桌面端 → harness-ai-server → 手机客户端”的独立托管同步链路，也没有手机端读取会话的服务/入口。
- 本地会话在 `~/.dsh/sessions/`；DSH Web 的会话列表/工作区文件是本机 Host 视图；手机上没有 DSH 会话同步客户端。

## 所以手机看不到“会话/项目目录”的原因是

- 不是“桌面端没上行到 harness-ai-server”；本安装没有这条链路。
- 我们的项目目录是 Mac 本地目录；DSH 手机端/DeepSeek 聊天 App 不会自动挂载它。iCloud 日志桥是我们自己用快捷指令写的，和 DSH 会话同步无关。
- 已做的替代：公开脱敏 GitHub 镜像 + GitHub Pages 手机首页（含目录、状态、演示音频）、iCloud 顶层 `SiriHomeCompanion/`/zip、私有完整仓库；这些不依赖 DSH 会话同步。

## 如果要“手机上看同一个 DSH 会话/项目目录”

1. **远程访问同一 Host**（不是托管同步）：让手机能访问 Mac 的 DSH Web（现在只监听 `127.0.0.1:62683`）。Mac 有 Tailscale `100.64.0.12`，但 iPhone 不在 Tailscale 设备列表里；可在 iPhone 装 Tailscale 后，用 `tailscale serve` 把 62683 暴露给 tailnet（DSH Web 无独立鉴权，需接受“tailnet 内可访问”的安全风险；不建议 Funnel 公网暴露）。
2. **做桥接/同步插件**：若要做“手机读云端会话副本”，需要另装/开发一个把本地 session 上传到自建服务、手机端读取的插件/服务；当前安装没有，也不是官方默认能力。
3. **继续用镜像**：手机看项目用公开手机首页 / iCloud / GitHub；实时会话交互需要远程访问同一 Mac 或另建桥接。

## 复现命令（只读）

```bash
defaults read /Applications/DeepSeek\ Harness.app/Contents/Info.plist CFBundleShortVersionString
jq . ~/.dsh/profiles/desktop/package.json
grep -RInE 'harnessai|serverUrl|harness-ai-server' ~/.dsh/profiles/desktop 2>/dev/null
# 安装包内（ASAR）搜索可用 DSH_NODE_EXECUTABLE + ELECTRON_RUN_AS_NODE=1；本次 0 命中
```

结论：贴文描述的 Harness AI 托管同步**不适用于这台 DeepSeek Harness 0.2.2-rc.5**；无需/无法按它改 serverUrl。手机看项目已用公开镜像/iCloud 解决；要实时看同一 DSH 会话，得走“远程访问同一 Mac”或另做桥接，而不是找托管副本。
