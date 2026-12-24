---
name: evidence-verifier
description: 对 Agent 结论绑定的证据（文件路径、行号区间、片段 sha256）做程序化真实性核验，输出 PASSED/FAILED，让结论可审计、不可造假。
version: 1.0.1
tags:
  - evidence
  - verification
  - code-review
  - audit
  - stdlib-only
---

# SKILL：evidence-verifier（证据核验器）

## 名称
`evidence-verifier`

## 用途
对“Agent 审查结论所绑定的证据”（文件路径 + 行号区间 + 片段 `sha256` 指纹）做**程序化真实性 / 完整性核验**，输出 `PASSED` / `FAILED` 及失败原因。用于让 Agent 结论**可审计、不可造假**：任何被篡改的文件、越界的行号、或与指纹不符的片段都会被判 `FAILED`，从而可将对应结论降级为“假设”。

## 何时使用
- Agent 产出“引用了代码某处”的结论，在落库为正式结论**之前**核验证据；
- 需要拦截“证据被篡改 / 行号越界 / 文件被替换”等不可信来源；
- CI 或离线审计中独立校验一批证据记录；
- 需要与业务/大模型解耦的**可信第三方**核验环节。

**不适用**：需要语义理解、需要大模型推理、需要修复代码的场景。

## 输入
批量核验（也可逐条调用 `verify_evidence`）：

```json
{
  "project_root": "可选，证据 file_path 为相对路径时的根目录",
  "items": [
    {"evidence_id": "EV-1", "file_path": "src/app.py", "line_start": 10, "line_end": 12, "snippet_hash": "<sha256>"}
  ]
}
```

## 输出

```json
{
  "results": [
    {"evidence_id": "EV-1", "status": "PASSED", "reason": null, "actual_hash": "<sha256>"}
  ]
}
```

`status` ∈ `PASSED` / `FAILED`；`FAILED` 时 `reason` ∈ {`路径越界（超出项目根目录）`, `路径不存在`, `行号越界`, `指纹不匹配`, `行号区间非法（line_start>line_end 或 <1）`}。`actual_hash` 仅在 `PASSED` 时返回，`FAILED` 恒为 `null`。

## 限制与安全边界
- **纯 Python 标准库**实现，无第三方依赖、无网络调用、不引入大模型 / ORM / openJiuwen。
- 仅校验“文件存在 + 行号在有效范围 + 片段 sha256 匹配”，**不理解语义**。
- 指纹算法固定：`sha256(片段文本 UTF-8 编码，保留换行)`。
- 只读文件，**不修改任何文件**。
- 行号语义为 1-based 闭区间 `[line_start, line_end]`。
- **路径沙箱**：给定 `project_root` 时，`file_path` 必须为相对路径，经 `os.path.realpath` 规范化后严格位于根目录之内；绝对路径、`../` 逃逸、指向根目录外的符号链接一律判 `FAILED(路径越界（超出项目根目录）)`，先于存在性判断以防探测越界文件。
- **无哈希探测通道**：任何 `FAILED` 结果都不回传 `actual_hash`，避免对不可信证据来源构成任意文件内容的哈希爆破/探测通道。

## 参考实现
- `verifier/evidence_verifier.py`（与 CodeLens 仓库同版本、纯标准库）
- 示例：`examples/`（含 `sample.py`、`evidence.json`、`expected_output.json`）