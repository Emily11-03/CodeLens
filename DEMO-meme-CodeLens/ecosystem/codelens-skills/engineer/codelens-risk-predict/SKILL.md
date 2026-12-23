---
name: codelens-risk-predict
description: 把项目风险分析结果扩展为结构化风险报告：按综合风险等级与逐条风险，补齐可能原因、影响、触发条件与缓解建议，并输出 Markdown。
version: 1.0.0
tags:
  - risk
  - analysis
  - engineer
  - nodejs
---

# SKILL：codelens-risk-predict（项目风险预测分析）

## 用途
把已识别的项目风险整理为可读性强的风险报告：对每条风险补齐「可能原因（cause）、可能影响（impact）、触发条件（trigger）、缓解建议（mitigation）」，并按综合等级与逐条等级输出 Markdown。

## 何时使用
- 上线前 / 迭代评审前，需要把风险清单展开为结构化说明；
- 结合代码、依赖与知识库规范评估业务与技术风险后，生成统一格式的报告；
- 需要向团队同步风险等级与缓解方向。

不适用于：期望脚本自动扫描代码识别风险（风险识别由宿主 Agent 完成，见流程）。

## 输入（JSON）
```json
{
  "risk_level": "high",
  "risks": [
    {"title": "硬编码敏感信息风险", "level": "high", "description": "配置文件中疑似存在硬编码口令常量。"}
  ]
}
```
`risks` 为空返回 `ok=false` 退出码 1。

## 输出（JSON）
`ok`、`risk_level`、`risks[]`（`no`、`title`、`level`、`description`、`cause`、`impact`、`trigger`、`mitigation`）、`markdown`（含综合风险等级与逐条说明）。

## 用法
```bash
node scripts/expand_risks.mjs --file examples/input.json
```
期望输出见 `examples/expected_output.json`。

## Agent 执行流程（识别风险时遵循）
1. 阅读项目代码 / 依赖 / 配置（可结合知识库检索结果或会议纪要），从正确性、安全性、稳定性、交付进度等维度识别潜在风险；
2. 每条风险给出：`title`、`level`（high/medium/low）、`description`（说明依据的事实），能引用代码位置时补充 `文件:行号`，并可交给 `evidence-verifier` 核验；
3. 综合等级取最高影响等级或整体判断，写入 `risk_level`；
4. 证据不足或信息缺失时标注「待确认」，不臆造不存在的缺陷；
5. 运行本脚本生成展开说明与 Markdown 报告，向用户说明风险识别依据。

## 限制与边界
- 脚本**不识别风险**，只做结构化展开与排版（`expandRiskDetail` 规则）；
- 展开的原因 / 影响 / 触发条件 / 缓解建议为规则化通用描述，需结合项目实际修正；
- 风险识别由宿主 Agent 完成，不得将结果声称为脚本静态扫描所得；
- 只处理输入 JSON，不读取或修改任何项目文件。

## 来源说明
展开规则移植自 CodeLens 前端 `utils/generators/aiGeneratorsImpl.js` 模块 8（`expandRiskDetail`），工作流与产品风险预测模块一致。
