---
name: codelens-mind-note
description: 把代码阅读结果整理为结构化「代码思维流程笔记」：输出含提纲、正文与执行流程步骤的 Markdown 笔记；流程步骤由本地规则脚本生成，正文由 Agent 基于代码/文档分析填写。
version: 1.0.0
tags:
  - learning
  - code-reading
  - notes
  - student
  - nodejs
---

# SKILL：codelens-mind-note（代码思维流程笔记）

## 用途
面向课程学习与源码阅读：把对一段代码 / 项目的理解整理成结构化笔记，包含**提纲、正文与执行流程步骤**（用于流程化复习或图片化展示）。正文由 Agent 基于真实代码或文本分析填写；提纲与流程步骤的渲染由本地规则脚本完成。

## 何时使用
- 读懂一个课程项目 / 算法实现后，需要输出「执行流程 + 知识点」的结构化笔记；
- 需要把阅读笔记导出为 Markdown，或按提纲生成步骤清单；
- 需要配合证据核验：正文中引用代码位置时，可用 `evidence-verifier` 校验文件 / 行号 / 片段指纹。

不适用于：让脚本自动理解代码语义、生成代码、修改源码。

## 输入（JSON）
```json
{
  "title": "证据核验执行流程笔记",
  "goal": "梳理证据核验器的执行流程",
  "content": "正文（由 Agent 基于代码/文档填写，建议按提纲分点）",
  "outline": ["输入解析与路径校验", "片段提取与指纹计算", "核验判定与结果输出"]
}
```
`content` 与 `outline` 至少提供一项；均缺失时返回 `ok=false` 退出码 1。

## 输出（JSON）
`ok`、`flow_steps[]`（`title` / `desc`）、`outline[]`、`markdown`（含标题、分析目标、提纲、正文、执行流程步骤）。

## 用法
```bash
node scripts/render_note.mjs --file examples/input.json
```
期望输出见 `examples/expected_output.json`。

## Agent 执行流程（生成正文时遵循）
1. 确认阅读对象（项目目录或粘贴的代码/文本）与分析目标 `goal`；
2. 按 `outline` 逐条梳理：入口与调用顺序、关键数据结构、核心判断逻辑、异常/边界分支；
3. 每条关键结论尽量标注来源位置（`文件:行号` 或粘贴文本中的行号）；引用源码片段时可记录片段文本用于 sha256 指纹核验；
4. 信息不足时明确写「待确认 / 文档未提供」，**不臆造**未看到的代码或行为；
5. 用本脚本渲染为 Markdown；如需核验引用，交给 `evidence-verifier` 判定 `PASSED / FAILED`。

## 限制与边界
- 脚本只做结构渲染与规则式流程步骤提取（`buildMindFlowSteps`），**不做语义理解、不分析代码**；
- 正文内容质量取决于 Agent 的阅读与归纳，必须基于真实代码/文本；
- 只处理传入文本，不读取或修改任何项目文件；
- 无提纲且正文为空时无法生成有效笔记。
