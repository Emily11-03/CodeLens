---
name: codelens-report-review
description: 审阅学生实验报告/论文文本，输出含原文摘录、问题类型与改进建议的风险清单（占位内容、口语化主观表述、标题下内容缺失、标点断裂、结构完整性提示），不修改原文。
version: 1.0.0
tags:
  - report-review
  - academic-writing
  - student
  - rule-engine
  - nodejs
---

# SKILL：codelens-report-review（报告检阅模块）

## 用途
对学生实验报告 / 课程论文做**只提修改方向、不改写原文**的检阅：仅当段落命中明确问题信号时，逐条输出「原文摘录 + 问题类型 + 改进建议」；报告较长时另给结构完整性建议（是否检测到目的、方法、结果、结论等部分）。

## 何时使用
- 提交实验报告 / 论文前自查格式与明显问题；
- 教师 / 助教快速定位占位未完成、口语化表述、空标题、断裂标点等；
- 需要保留原文不变、只输出风险清单。

不适用于：评判学术观点正确性、代写或改写正文、解析二进制文档。

## 输入
`--file <报告文本>`（或 `--text` / 标准输入）。
- 空或去空白少于 20 字：`ok=false`，退出码 1；
- 文本不像论文 / 实验报告（缺「实验/报告/论文/摘要/方法/结果/结论/讨论/参考文献」等）：`ok=false, need_focus=true`，返回 `focus_questions`，退出码 3。

## 输出（JSON）
`ok=true` 时 `report` 为 Markdown：结论（共审阅段数、问题数、结构建议数）+ 风险清单（每条含出现段落、原文摘录、问题类型、改进建议），无问题时输出「未发现明显问题」；问题超过 25 条时仅展示前 25 条并提示整体排查。

## 用法
```bash
node scripts/review_report.mjs --file examples/input.txt
```
期望输出见 `examples/expected_output.json`。

## 检测信号（高置信度才报）
1. 未完成 / 占位内容：`TODO / TBD / FIXME / XXX / 待补充 / 待完善 / 待定 / 未完成 / 占位 ...`；
2. 口语化 / 主观表述：`我觉得 / 我认为 / 应该是 / 大概吧 / 差不多 ...`；
3. 标题后内容缺失：以冒号结尾且去空白长度 ≤ 20 的短行；
4. 断裂 / 冗余标点：连续省略号、连续句点、`、、`、`，，`；
5. 结构完整性（正文 ≥ 200 字时）：仅提示未检测到目的 / 方法 / 结果 / 结论的某部分，并注明「若采用其他表述可忽略」。

## 限制与边界
- 纯规则检测，**非模型审稿**，不理解论证逻辑、不判断数据真实性；
- 仅报告命中明确信号的段落，未命中段落不生成条目，避免泛化误报；
- 不修改原文，不读取其他文件，不联网。

## 来源说明
规则引擎移植自 CodeLens 前端 `utils/generators/aiGeneratorsImpl.js` 模块 5（`detectReportReview` / `buildReviewFocusQuestions` / `generateReportReview`）。
