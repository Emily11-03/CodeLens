# 发布到 Agentic Hub（发布指南）

本文件说明如何将 `evidence-verifier` Skill 资产包发布到 openJiuwen Agentic Hub（官方托管实例 `https://agentichub.openjiuwen.com/`）。发布入口与审核流程以官方最新文档为准（`https://agentichub.openjiuwen.com/publish-guide`）；本文件对尚未产生的事实（如详情页链接）如实标注状态，**不填写任何不存在的链接**。

## 1. 发布前检查清单

- [x] `manifest.json` 字段完整：`name / version / entrypoint / runtime / inputs / outputs / license`。
- [x] `SKILL.md` 位于根目录并含 YAML frontmatter（`name / description / version / tags`）及 名称 / 用途 / 何时使用 / 输入输出 / 限制。
- [x] `schema/input.json` 与 `schema/output.json` 为合法 JSON Schema，可被校验器解析。
- [x] `examples/expected_output.json` 与本目录 `verifier/` 实际运行结果一致（可复现）。
- [x] `verifier/evidence_verifier.py` 与 CodeLens 仓库版本一致、**仅标准库**，且具备路径沙箱与无哈希探测通道的安全约束。
- [x] `LICENSE`（Apache-2.0）随包分发。
- [x] PNG 图标随发布表单单独上传（≤5MB）。

本地可执行校验命令（无需第三方工具）：

```bash
python -m json.tool manifest.json > /dev/null && python -m json.tool schema/input.json > /dev/null && python -m json.tool schema/output.json > /dev/null
python -m py_compile verifier/evidence_verifier.py
python - <<'PY'
import json, sys
sys.path.insert(0, '.')
from verifier.evidence_verifier import verify_evidence_batch
ev = json.load(open('examples/evidence.json', encoding='utf-8'))
items = [dict(it, file_path='examples/' + it['file_path']) for it in ev['items']]
out = {'results': verify_evidence_batch(items, project_root='.')}
assert out == json.load(open('examples/expected_output.json', encoding='utf-8'))
print('examples verified')
PY
```

## 2. 发布步骤（官方网页流程）

1. 访问 `https://agentichub.openjiuwen.com/`，点击页面登录入口，选择 **GitCode 或 GitHub** 账号完成授权登录。
2. 点击右上角「+ 发布」→ 类型选 **Skill** → 首次发布选「新 Skill」。
3. 填写包名 `evidence-verifier`（须与 `SKILL.md` frontmatter 的 `name` 及上传目录名一致）、显示名、版本 `1.0.1`（三段数字、无 `v` 前缀）、简介与标签；可见性选「公开」。若同版本已存在，勾选「强制覆盖」或升版本后再提交。
4. 选择本地 `evidence-verifier/` 文件夹（网页端自动打包并计算 SHA-256），并单独上传 PNG 图标。
5. 点击「上传发布」，在个人中心「我的 Skills」查看状态；状态流转为 `审查中` → `审核中` → `发布成功` / `发布失败`。审核通过后公开资产出现在市场。

## 3. 发布信息

| 字段 | 值 | 说明 |
|---|---|---|
| 发布平台地址 | `https://agentichub.openjiuwen.com/` | 官方托管实例（发布指南：`https://agentichub.openjiuwen.com/publish-guide`）。 |
| Skill 详情页链接 | 待重新提交审核通过后回填 | 初次提交审核未通过（见第 4 节），修复后重新提交，通过后以详情页真实地址回填，不编造链接。 |
| 发布账号 / 组织 | 以实际登录授权的 GitCode / GitHub 账号为准 | 发布时由登录账号确定，作者信息在个人中心可见。 |
| 版本与变更记录 | 1.0.0（初始版本）；1.0.1（安全加固版） | 1.0.1 增加路径沙箱并移除 FAILED 时的 `actual_hash` 回传，回填本指南全部待填占位符。 |
| 审核状态 | **发布失败（审核不通过）→ 已修复待重新提交** | 见第 4 节审核意见与修复记录。 |

## 4. 审核驳回与修复记录

**首次审核意见（发布失败）**：包结构与文档规范良好、无网络与执行类风险，但存在两项安全问题与一项待办残留：

1. `[major/security] verifier/evidence_verifier.py`：`verify_evidence` 将证据 `file_path` 与 `project_root` 直接 `os.path.join` 且未做规范化与越界校验——绝对路径原样使用、`../` 可逃逸根目录，能读取本地任意文件（如 `.env`、`.ssh` 等）；且指纹不匹配时回传 `actual_hash`，对不可信证据来源构成任意文件内容哈希探测通道。
2. `[minor/spec] PUBLISHING.md`：发布指南存在多处待填占位符尚未回填（校验命令、登录方式、发布平台地址、详情页链接、发布账号、审核状态）。

**已完成的修复（1.0.1）**：

1. 新增 `_resolve_within_root()`，给定 `project_root` 时强制路径沙箱：`file_path` 须为相对路径，`os.path.realpath` 规范化后严格位于根目录内（`os.path.commonpath` 校验），拒绝绝对路径、`../` 逃逸与指向根目录外的符号链接；该校验先于文件存在性判断，避免探测越界文件。未给定 `project_root` 时同样禁止 `..` 穿越。
2. 任何 `FAILED` 结果都不回传 `actual_hash`（恒为 `None`），仅在 `PASSED` 时返回，彻底消除哈希探测通道。
3. 同步更新 `SKILL.md`、`schema/input.json`、`schema/output.json` 与 `backend/tests/test_verifier.py`（新增 4 项安全回归测试，后端全量 67 passed）。
4. 回填本文件全部待填占位符为真实信息或明确状态。

## 5. 版本

- **1.0.0**：初始版本，封装纯标准库证据核验器（单条 CLI + 批量 Python API）。
- **1.0.1**：安全加固版，增加 `project_root` 路径沙箱、移除 FAILED 时的 `actual_hash` 回传，并完善发布指南。
