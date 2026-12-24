---
name: codelens-design-generate
description: 基于 SRS 需求文档生成概要设计与详细设计文档（架构方案、模块划分、技术选型、接口、数据结构、关键流程、异常处理、运行环境约束），并检测 SRS 缺失项。
version: 1.0.0
tags:
  - design
  - architecture
  - srs
  - engineer
  - rule-engine
  - nodejs
---

# SKILL：codelens-design-generate（概要&详细设计生成）

## 用途
以 SRS 需求文档为输入，生成结构化的**概要设计 + 详细设计**文档：概要设计包含架构方案、模块划分、技术选型；详细设计包含接口设计、数据结构、关键流程、异常处理、运行环境约束。生成前先检测 SRS 是否过短或缺少功能 / 非功能需求。

## 何时使用
- 已有 SRS（可用 `codelens-srs-generate` 生成或人工编写），需要快速产出设计文档初稿；
- 需要检查当前 SRS 是否足以进入设计阶段；
- 需要统一设计文档章节结构，便于后续评审补充。

不适用于：期望脚本根据业务自动推断具体模块/接口细节（设计为规则模板初稿，需工程师细化）。

## 输入
`--file` / `--text` / 标准输入提供 SRS 文本；可选 `--project`、`--tags`（规范标签）、`--env`（既定技术栈）、`--now`（固定生成时间）。

## 输出（JSON）
- `missing[]`：SRS 缺失要素（如「完整的 SRS 需求文档（当前缺失或过短）」「功能需求清单」「非功能需求」）；
- `design`：Markdown，含「一、概要设计」（架构方案 / 模块划分 / 技术选型）与「二、详细设计」（接口设计 / 数据结构 / 关键流程 / 异常处理 / 运行环境约束），并在末尾提示 SRS 中「待确认」项需补充后再细化。

## 用法
```bash
node scripts/generate_design.mjs --file examples/input_srs.md --project "课程实验管理系统"   --tags "安全,规范" --env "Python 3.10 + FastAPI + Vue3" --now "2026-12-23 16:00:00"
```
期望输出见 `examples/expected_output.json`。

## 工作流程
1. 检查输入长度（< 40 字提示 SRS 过短）及是否包含「功能需求」「非功能/性能/安全」关键词，得到 `missing`；
2. 输出概要设计：分层架构（表现层 / 应用层 / 领域层 / 基础设施层）、通用模块划分、按 `--env` 写入技术选型；
3. 输出详细设计：RESTful 接口约定、核心实体、主流程、异常处理原则、运行环境约束；
4. 若 `missing` 非空，先把缺失项反馈给用户补齐 SRS，再重新生成。

## 限制与边界
- 纯规则 / 模板引擎，**非模型推理**，不联网；
- 文档为通用设计骨架与模板化表述，不包含针对具体业务推导出的真实模块/表结构/接口清单，必须由工程师结合需求细化；
- 仅基于输入文本做长度与关键词检查，不做需求一致性或冲突分析；
- 不能替代架构评审。

## 来源说明
规则引擎移植自 CodeLens 前端 `utils/generators/aiGeneratorsImpl.js` 模块 3（`analyzeDesignMissing` / `generateDesign`），仅增加 `now` 参数以便输出可复现。
