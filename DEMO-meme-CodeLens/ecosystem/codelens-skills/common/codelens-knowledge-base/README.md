# codelens-knowledge-base（私有知识库管理）

在本地 JSON 文件中管理私有知识库文档（导入/检索/列表/删除），按关键词召回（标题命中 3 分、正文命中 2 分）并返回匹配片段，作为审查与专项任务的辅助证据来源。

## 目录结构

```
codelens-knowledge-base/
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

- Python 3.10+（仅标准库）
- 本地运行，不联网；不修改用户源码（知识库脚本只写显式指定的 `--store` 文件）。

## 用法

```bash
python scripts/kb_store.py --store kb.json add --title <标题> --content-file <文件> [--tags a,b] | search --q <关键词> | list | remove --doc-id <id>
```

示例与期望输出：见 `examples/` 目录；完整说明（输入输出字段、流程、限制、来源）见 `SKILL.md`。

## 许可证

Apache-2.0，见 `LICENSE`。
