# 篡改证据演示（tampered-evidence）

本目录用于**显式演示**「证据被篡改 → 被独立核验器拦截 → 降级为假设」的核心创新点。该演示**不会**默认注入到普通审查任务；只有在任务请求显式传入 `demo_tamper=true`（或使用本目录的独立演示命令）时才会触发。

## 文件

- `sample.py`：被引用的真实示例文件。
- `evidence.json`：两条证据记录
  - `EV-OK`：指向 `sample.py` 第 1 行，行号与片段指纹均真实 → 期望 `PASSED`。
  - `EV-TAMPERED`：行号被故意篡改为越界值 `9999`，片段指纹为伪造标记 → 期望 `FAILED`（原因：行号越界）。
- `expected_output.json`：批量核验的**期望输出**（由独立核验器实际运行生成，可复现）。

## 独立 CLI 复现

```bash
cd backend
# 合法证据（应 PASSED）——把 <HASH> 换成 evidence.json 中 EV-OK 的 snippet_hash
python -m codelens.verifier.evidence_verifier \
  --file ../examples/tampered-evidence/sample.py \
  --line-start 1 --line-end 1 --hash <HASH>
# 输出：status=PASSED

# 篡改证据（应 FAILED / 行号越界）
python -m codelens.verifier.evidence_verifier \
  --file ../examples/tampered-evidence/sample.py \
  --line-start 9999 --line-end 9999 --hash tampered_for_demo
# 输出：status=FAILED  reason=行号越界
```

## 说明

- 核验器 `codelens/verifier/evidence_verifier.py` **纯标准库实现、可独立运行**，不依赖大模型、ORM 或 openJiuwen。
- 核验失败时，关联的 Finding 在流水线中被标记 `is_assumption=true`（降级为假设，不进入正式结论）。
- 该拦截逻辑**不可被绕过或弱化**：任何路径下核验失败都会降级。