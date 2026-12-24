# codelens-code-review（代码审查（证据绑定 + 独立核验））

对本地项目源码做只读审查：规则检测硬编码敏感信息、SQL 注入、异常过宽与导入，按 goal 做相关性排序/过滤，并为每条结论绑定文件/行号/片段 sha256 证据并核验，输出 PASSED/FAILED 与是否降级为假设。

## 目录结构

```
codelens-code-review/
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

- Python 3.10+（仅标准库；bandit 为可选依赖）
- 本地运行，不联网；不修改用户源码（知识库脚本只写显式指定的 `--store` 文件）。

## 用法

```bash
python scripts/code_review.py --root <项目目录> --goal <审查目标> [--no-bandit] [--demo-tamper]
```

示例与期望输出：见 `examples/` 目录；完整说明（输入输出字段、流程、限制、来源）见 `SKILL.md`。

## 许可证

Apache-2.0，见 `LICENSE`。
