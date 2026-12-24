---
name: codelens-exp-outline
description: 从实验指导书/实验文档文本提取 7 小节结构化知识提纲（实验目标、环境依赖、核心步骤、结果验证、思考题、注意事项、知识模块）、知识点清单与行号证据引用，并生成 Markdown。
version: 1.0.0
tags:
  - education
  - experiment
  - outline
  - knowledge-points
  - student
  - nodejs
---

# SKILL：codelens-exp-outline（实验文档知识提纲）

## 用途
把实验指导书 / 实验文档整理为固定 7 小节的**实验知识提纲**，同时抽取知识点清单与基于原文档行号的证据引用，输出结构化 JSON 与 Markdown，便于课前预习、实验报告撰写与知识点复习。

## 何时使用
- 拿到课程实验文档，需要快速梳理「目标—环境—步骤—验证—思考题—注意事项—知识模块」；
- 需要知识点清单与原文行号证据；
- 需要 Markdown 版提纲直接展示或导出。

不适用于：从图片 / PDF / Word 二进制直接抽取文本（请先转为纯文本）、需要理解代码语义的任务。

## 输入
`--file <实验文档文本>`（或 `--text` / 标准输入）；`--name <文件名>`（写入证据引用，默认「实验文档」）。

## 输出（JSON）
- `model.sections[]`：固定 7 小节 `goal / env / steps / verify / questions / notice / knowledge`，每项含 `title`、`items[{text,line,missing?}]`；原文缺失的小节写「文档未提供该部分描述」并标 `missing=true`；
- `model.knowledgePoints[]`：`point`、`evidence_id`（`KP-行号`）、`line`；
- `model.evidence_refs[]`：小节行号区间聚合证据与文档内显式 `file:line-line` 引用（`source=local-rule`、`check_passed=false`、`pending=true`）；
- `model.fileName`、`model.totalLines`；`markdown` 为渲染结果。

## 用法
```bash
node scripts/build_outline.mjs --file examples/input.txt --name "实验三_哈希证据指纹校验.md"
```
期望输出见 `examples/expected_output.json`。

## 工作流程
1. 按行切分文档，过滤邮箱 / 学校等页眉噪声、页码、文档标题行；
2. 按关键词优先级归类到 7 小节（目标 → 思考题 → 验证 → 注意事项 → 环境 → 知识 → 步骤默认），支持「一、xxx」等标题作为分段提示；
3. 去除重复句，缺失小节补齐占位说明；
4. 用规则抽取知识点（如“哈希算法 / 指纹 / 解析 / 规范”等名词短语）；
5. 聚合各小节行号区间及显式「文件:起-止」引用为待核验证据；
6. 输出 JSON 与 Markdown（证据标注为「规则提取·未经核验」）。

## 限制与边界
- 纯规则提取，**仅基于输入原文，不脑补、不调用模型**；
- 分类依赖关键词，可能将部分句子归入默认「核心实验步骤」；
- 证据为本地行号聚合，未经独立核验，统一标记待核验；对显式引用的越界行号会标 `行号越界或区间非法`，但最终判定请交给 `evidence-verifier`；
- 输入需为文本；二进制文档解析不在本脚本范围内。

## 来源说明
规则引擎移植自 CodeLens 前端 `utils/expOutlineEngine.js`（`buildExpOutline` / `buildExpOutlineMarkdown`），行为与产品一致。
