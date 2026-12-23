# codelens-report-review（报告检阅模块）

审阅学生实验报告/论文文本，输出含原文摘录、问题类型与改进建议的风险清单（占位内容、口语化主观表述、标题下内容缺失、标点断裂、结构完整性提示），不修改原文。

## 目录结构

```
codelens-report-review/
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
node scripts/review_report.mjs --file <报告文本>
```

示例与期望输出：见 `examples/` 目录；完整说明（输入输出字段、流程、限制、来源）见 `SKILL.md`。

## 许可证

Apache-2.0，见 `LICENSE`。
