# codelens-exp-outline（实验文档知识提纲）

从实验指导书/实验文档文本提取 7 小节结构化知识提纲（实验目标、环境依赖、核心步骤、结果验证、思考题、注意事项、知识模块）、知识点清单与行号证据引用，并生成 Markdown。

## 目录结构

```
codelens-exp-outline/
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
node scripts/build_outline.mjs --file <实验文档文本> [--name <文档文件名>]
```

示例与期望输出：见 `examples/` 目录；完整说明（输入输出字段、流程、限制、来源）见 `SKILL.md`。

## 许可证

Apache-2.0，见 `LICENSE`。
