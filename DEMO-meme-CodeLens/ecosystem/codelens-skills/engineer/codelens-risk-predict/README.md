# codelens-risk-predict（项目风险预测分析）

把项目风险分析结果扩展为结构化风险报告：按综合风险等级与逐条风险，补齐可能原因、影响、触发条件与缓解建议，并输出 Markdown。

## 目录结构

```
codelens-risk-predict/
├── SKILL.md              # 名称 / 用途 / 何时使用 / 输入输出 / 流程 / 限制
├── manifest.json         # name / version / entrypoint / runtime / inputs / outputs / license
├── scripts/              # 可执行脚本（见下）
├── schema/
│   ├── input.json        # 输入 JSON Schema
│   └── output.json       # 输出 JSON Schema
├── examples/             # 示例输入与期望输出（可复现）
├── LICENSE               # Apache-2.0
└── README.md             # 本文件
```

## 运行要求

- Node.js 18+（仅内置模块）
- 本地运行，不联网；不修改用户源码（知识库脚本只写显式指定的 `--store` 文件）。

## 用法

```bash
node scripts/expand_risks.mjs --file <结构化 JSON>  # 输入 {risk_level, risks[]}
```

示例与期望输出：见 `examples/` 目录；完整说明（输入输出字段、流程、限制、来源）见 `SKILL.md`。

## 许可证

Apache-2.0，见 `LICENSE`。
