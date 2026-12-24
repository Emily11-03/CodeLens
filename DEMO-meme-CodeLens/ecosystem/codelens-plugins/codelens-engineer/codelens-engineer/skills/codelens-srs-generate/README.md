# codelens-srs-generate（业务需求提取分析（SRS 生成））

从业务描述/会议纪要文本提取并生成结构化 SRS 需求文档（业务目标、用户角色、功能需求、非功能需求、约束、风险与待确认），并检测信息缺失项。

## 目录结构

```
codelens-srs-generate/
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
node scripts/generate_srs.mjs --file <业务描述/纪要文本> [--project 名称] [--tags a,b] [--role 角色] [--now 时间]
```

示例与期望输出：见 `examples/` 目录；完整说明（输入输出字段、流程、限制、来源）见 `SKILL.md`。

## 许可证

Apache-2.0，见 `LICENSE`。
