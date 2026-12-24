# evidence-verifier Skill 资产包

将 CodeLens 的**纯标准库证据核验器**封装为独立、可复用的 Skill 资产，供其他 Agent / 工作流直接调用。

- Agentic Hub 详情页（1.0.1）：https://agentichub.openjiuwen.com/skills/f069ab3636424d5f91dd66c0073d307f?version=1.0.1

## 目录结构

```
evidence-verifier-skill/
├── SKILL.md                     # 名称 / 用途 / 何时使用 / 输入输出 / 限制
├── manifest.json                # name/version/entrypoint/runtime/inputs/outputs/license
├── verifier/
│   └── evidence_verifier.py     # 独立源码副本（与 CodeLens 仓库一致，纯标准库）
├── schema/
│   ├── input.json               # 输入 JSON Schema
│   └── output.json              # 输出 JSON Schema
├── examples/
│   ├── sample.py                # 被引用真实文件
│   ├── evidence.json            # 证据（含一条合法 + 一条越界篡改）
│   ├── expected_output.json     # 实际运行得到的期望输出
│   └── README.md
├── LICENSE                      # Apache-2.0
├── PUBLISHING.md                # 发布到 Agentic Hub 指南
└── README.md                    # 本文件
```

## 运行要求
- Python 3.10+，**仅标准库**，无需安装任何第三方依赖。
- 只读文件，不联网、不修改任何文件。

## 使用方式

### 1. 命令行（单条）

```bash
cd evidence-verifier-skill
# 合法证据（应 PASSED）——HASH 取 examples/evidence.json 中 EV-OK 的 snippet_hash
python verifier/evidence_verifier.py --file examples/sample.py --line-start 1 --line-end 1 --hash <HASH>
# 篡改证据（应 FAILED / 行号越界）
python verifier/evidence_verifier.py --file examples/sample.py --line-start 9999 --line-end 9999 --hash tampered_for_demo
```

CLI 输出：

```
status=PASSED
actual_hash=<sha256>
# 或
status=FAILED
reason=行号越界
```

退出码：`PASSED` 为 0，`FAILED` 为 1（便于 CI 判定）。

### 2. Python 调用（批量）

```python
from verifier.evidence_verifier import verify_evidence_batch

items = [
    {"evidence_id": "EV-1", "file_path": "examples/sample.py",
     "line_start": 1, "line_end": 1, "snippet_hash": "<sha256>"},
]
results = verify_evidence_batch(items, project_root=".")
print(results)  # [{'evidence_id': 'EV-1', 'status': 'PASSED', ...}]
```

输入/输出字段见 `schema/input.json`、`schema/output.json`；示例的期望输出见 `examples/expected_output.json`。

## 许可证
Apache-2.0，见 `LICENSE`。