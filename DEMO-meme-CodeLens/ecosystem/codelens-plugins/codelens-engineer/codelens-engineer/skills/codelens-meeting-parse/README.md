# codelens-meeting-parse（会议纪要解析）

把会议纪要整理为业务需求（已确认/待确认分组）、待办与风险摘要，并生成概要设计、详细设计与测试需求：条目由 Agent 按规范从纪要中提取，分组与设计/测试文档由本地规则脚本生成。

## 目录结构

```
codelens-meeting-parse/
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
node scripts/build_artifacts.mjs --file <结构化 JSON>  # 输入 {requirements[], todos[], risks[]}
```

示例与期望输出：见 `examples/` 目录；完整说明（输入输出字段、流程、限制、来源）见 `SKILL.md`。

## 许可证

Apache-2.0，见 `LICENSE`。
