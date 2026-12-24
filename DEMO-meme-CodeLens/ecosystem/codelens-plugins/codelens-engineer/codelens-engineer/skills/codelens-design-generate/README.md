# codelens-design-generate（概要&详细设计生成）

基于 SRS 需求文档生成概要设计与详细设计文档（架构方案、模块划分、技术选型、接口、数据结构、关键流程、异常处理、运行环境约束），并检测 SRS 缺失项。

## 目录结构

```
codelens-design-generate/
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
node scripts/generate_design.mjs --file <SRS 文本/Markdown> [--project 名称] [--tags a,b] [--env 技术栈] [--now 时间]
```

示例与期望输出：见 `examples/` 目录；完整说明（输入输出字段、流程、限制、来源）见 `SKILL.md`。

## 许可证

Apache-2.0，见 `LICENSE`。
