---
name: codelens-meeting-parse
description: 把会议纪要整理为业务需求（已确认/待确认分组）、待办与风险摘要，并生成概要设计、详细设计与测试需求：条目由 Agent 按规范从纪要中提取，分组与设计/测试文档由本地规则脚本生成。
version: 1.0.0
tags:
  - meeting
  - requirements
  - design
  - engineer
  - nodejs
---

# SKILL：codelens-meeting-parse（会议纪要解析）

## 用途
把会议纪要转化为可执行的研发输入：业务需求条目（已确认 / 待确认分组）、待办清单、风险条目，以及基于需求条目生成的**概要设计、详细设计与测试需求**草稿。

## 何时使用
- 需求评审会 / 项目例会结束后，需要把纪要沉淀为需求清单与待办；
- 需要基于会议需求快速产出设计 / 测试文档初稿（仅供参考，需人工评审）；
- 需要区分已确认项与待确认项，避免把模糊信息当成定论。

不适用于：期望脚本直接读懂原始纪要文本（语义抽取由宿主 Agent 完成，见下方流程）。

## 输入（JSON）
```json
{
  "requirements": [{"item": "实现用户登录与身份鉴权", "status": "已明确", "evidence_id": "EV-1"}],
  "todos": [{"item": "梳理鉴权接口清单", "owner": "后端"}],
  "risks": [{"item": "令牌存储位置尚未确定", "level": "medium"}]
}
```

## 输出（JSON）
`ok`、`grouped{confirmed[],pending[]}`（`pending` 判定：`pending=true` 或 `status` 含「待确认 / 待完善 / 待定 / 不明确 / 未明确」）、`summary_markdown`、`design_markdown`（概要设计 + 详细设计）、`test_markdown`（测试需求，含功能 / 非功能 / 环境 / 风险相关用例）。

## 用法
```bash
node scripts/build_artifacts.mjs --file examples/input.json
```
期望输出见 `examples/expected_output.json`。

## Agent 执行流程（从纪要文本提取条目时遵循）
1. 通读会议纪要，只抽取**明确出现**的信息，分别填入 `requirements`、`todos`、`risks`；
2. 每条需求标注 `status`：明确承诺 / 已确认的写「已明确」；含糊、待定、依赖外部条件的写「待确认」；
3. 不臆造负责人、时间点或技术方案；纪要未提及的字段留空；
4. 如需引用项目代码位置，记录为 `evidence_id` / 证据对象，并可用 `evidence-verifier` 校验；
5. 将结构化 JSON 交给本脚本生成分组、设计与测试文档，并在输出中保留「待确认」标记。

## 限制与边界
- 脚本**仅做规则分组与模板化文档生成**，不解析原始纪要文本、不做语义抽取、不调用模型；
- `design_markdown` / `test_markdown` 为规则模板草稿（产品内已标注仅供参考），不能替代正式设计与测试评审；
- 需求 / 风险条目质量取决于 Agent 的抽取，必须忠于纪要原文；
- 只处理输入 JSON，不读取或修改任何项目文件。

## 来源说明
分组逻辑（`groupMeetingRequirements`）与设计 / 测试生成（`generateMeetingDesign` / `generateMeetingTest`）移植自 CodeLens 前端 `utils/generators/aiGeneratorsImpl.js` 模块 7。
