# 睡眠数据：从 Health 到“昨晚几点睡、几点起”

目标：不用 AI、只用脚本，得到昨晚的入睡时间、起床时间、总时长、粗略质量；**没有数据就直说没数据**。Apple Watch 按你说的 LTE Series 7/8；原生“问 Siri 昨晚睡了多久”按 Apple 支持范围需要 Series 9+ / watchOS 10.2+，所以不依赖它。

## 1. 两条数据路径

### A. `睡眠导出` 快捷指令（推荐日常用；需真机测试）

文件：`shortcuts/睡眠导出.shortcut`（构建脚本 `shortcuts/build_sleep.py`）

流程：
1. 在 iPhone 快捷指令 App 导入 `睡眠导出`；首次运行允许访问“健康”和 iCloud Drive。
2. 它执行 **Find Health Samples**：Type = Sleep，Start Date = 最近 2 天，最多 300 条；对每条取 Start Date / End Date / Value / Source，格式化成 TSV，追加到：
   ```
   iCloud Drive/Shortcuts/SiriLogs/sleep-samples.txt
   ```
3. Mac 上：
   ```bash
   cd ~/Documents/deepseek-harness/default-workspace/03-工具/HomePod
   python3 scripts/sleep_report.py --tsv --date 2026-12-28
   ```
   `--tsv` 不写路径时默认读上面的 iCloud 文件；也可以 `--tsv /path/to/sleep-samples.txt`。`morning_brief.py` 默认也会自动读它（不用先手动跑睡眠报告）；`--sleep-tsv` 可指定其他文件。
4. 输出 JSON：`sleep_start`、`wake_time`、`asleep_minutes`、质量标签、`message`；无数据时 `status=no_data`。

**已知风险（必须在 iPhone 上验证）：**
- HealthKit 动作只在 iPhone 可用；`Find Health Samples` 的过滤 schema 随 iOS 版本变化；本文件按 `viticci/shortcuts-playground` 的 HEALTHKIT 参考构建（Type=Sleep、Start Date 最近 2 天、Operator 1001、Unit 16）。
- 如果导入后筛选条件变成空/不识别，在快捷指令里手动选 **Type = Sleep**、**Start Date is in the last 2 days**；或把日期过滤删掉、只看 Limit 300。
- 如果重复运行，样本会追加；`sleep_report.py` 按 source 去重并合并重叠区间，重复样本不会把时长翻倍。
- 如果 Watch 没戴/没开睡眠专注，可能只有“In Bed”或没有样本；脚本会说“没有睡眠数据”，不编造。

### B. Health 手动导出（最可靠，作为兜底）

1. iPhone 健康 App → 右上角头像 → **导出所有健康数据** → 得到 `export.zip`。
2. 放 iCloud/下载目录；Mac 上：
   ```bash
   python3 scripts/sleep_report.py --health-export ~/Downloads/export.zip --date 2026-12-28
   ```
3. 也可以解压后传 `export.xml`；脚本会自动找 `apple_health_export/export.xml`。
4. 适合先验证脚本/数据是否完整，再决定是否每天用快捷指令。

> 导出频率：手动导出是“导出那一刻”的全部历史；日常自动报告用路径 A，或后续接一个定时 Shortcut/第三方导出 App。

## 2. 脚本逻辑（`scripts/sleep_report.py`）

- 解析 Apple Health `HKCategoryTypeIdentifierSleepAnalysis` 记录：`InBed / Asleep / AsleepCore / AsleepDeep / AsleepREM / Awake`；兼容 TSV 与 JSON。
- 统计窗口：目标起床日的前一天 18:00 → 当天 12:00（可用 `--window-start-hour` / `--window-end-hour` 改）。
- 多来源：优先选 `source` 含 Watch 的数据；否则选 asleep 时长最多的来源，避免 iPhone + Watch 重复计时。
- 合并重叠区间；计算：
  - 入睡 = 最早 asleep 起点；起床 = 最晚 asleep 终点；
  - asleep 总时长、in-bed 时长、效率（asleep/in-bed）、夜间清醒、深睡/REM/核心时长；
  - 质量参考：7–9h + 效率 ≥90% → 良好；6–7h 或效率 80–89% → 一般；<6h / 效率 <80% / 清醒 ≥30min → 偏差（并给出原因）。
- **无数据**：`status=no_data`；Message：
  - 完全没有睡眠记录：“昨晚没有睡眠数据：可能没戴 Apple Watch、没开睡眠专注，或还没起床。”
  - 只有 In Bed/无法统计：“昨晚没有深睡/睡眠阶段数据（只有上床记录或没戴表）。”
- 注明“仅个人参考，不是医疗建议”。

示例（合成数据，2026-12-28）：
```
23:10 入睡，07:10 起床，约 7.8 小时；质量参考：良好
asleep 465 min / in-bed 490 min / efficiency 94.9%
core 315 / deep 90 / rem 60 / awake 15
```

## 3. 和晨报/闹钟的关系

- `morning_brief.py` 可以直接读 `sleep_report.py` 的输出 JSON；没有数据时会把“没有拿到昨晚的睡眠数据”写进晨报。
- 晨报脚本不会实时调用 AI 分析睡眠；睡眠结论由 `sleep_report.py` 先算好，AI 只负责把结果说成人话。
- 如果 Watch 是 Series 7/8 且原生 Siri 睡眠查询不可用，这是唯一稳定路径；如果 Series 9+，原生 Siri 可做口头快查，但脚本仍适合放进晨报。

## 4. 参考

- HealthKit Shortcuts Reference（viticci/shortcuts-playground）：https://github.com/viticci/shortcuts-playground-plugin/blob/2de03bffe4ce8802e06d184931d9e4ec366a2ef2/codex/skills/shortcuts-playground/HEALTHKIT.md
- Apple Sleep Focus schedule（Snooze 可设）：https://support.apple.com/is-is/guide/iphone/iphaf56dceb4/27/ios/27
- Apple Watch 睡眠 Siri 查询支持范围：Apple 支持文档/介绍（Series 9+、watchOS 10.2+ 起；语言/地区有限）
