# 示例（examples）

本目录演示证据核验器对“合法证据”与“被篡改证据”的判定。

## 文件

- `sample.py`：被引用的真实示例文件（第 1 行为 `def add(a, b):`）。
- `evidence.json`：两条证据记录
  - `EV-OK`：`sample.py` 第 1 行，行号与片段指纹真实 → 期望 `PASSED`；
  - `EV-TAMPERED`：行号被篡改为越界值 `9999`、指纹为伪造标记 → 期望 `FAILED`（行号越界）。
- `expected_output.json`：用本目录 `verifier/` 实际运行 `verify_evidence_batch` 得到的**期望输出**（可复现）。

## 复现

```bash
cd ..   # 回到 evidence-verifier-skill 根目录
python verifier/evidence_verifier.py --file examples/sample.py --line-start 1 --line-end 1 \
  --hash 9f589ce0512dfdd05527e883c2f623e2db9e17cf3aff4e2b569f162265dad0ae
# → status=PASSED

python verifier/evidence_verifier.py --file examples/sample.py --line-start 9999 --line-end 9999 \
  --hash tampered_for_demo
# → status=FAILED  reason=行号越界
```

`expected_output.json` 中：`EV-OK` 为 `PASSED`，`EV-TAMPERED` 为 `FAILED`（`reason=行号越界`）。