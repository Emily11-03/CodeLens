# 发布到 Agentic Hub（发布指南）

本文件说明如何将 `evidence-verifier` Skill 资产包发布到 openJiuwen Agentic Hub（官方托管实例 `https://agentichub.openjiuwen.com/`），以及当前版本的发布结果。发布入口与审核流程以官方最新文档为准（`https://agentichub.openjiuwen.com/publish-guide`）。

## 1. 发布前检查清单

- [x] `manifest.json` 字段完整：`name / version / entrypoint / runtime / inputs / outputs / license`。
- [x] `SKILL.md` 位于根目录并含 YAML frontmatter（`name / description / version / tags`）及 名称 / 用途 / 何时使用 / 输入输出 / 限制。
- [x] `schema/input.json` 与 `schema/output.json` 为合法 JSON Schema，可被校验器解析。
- [x] `examples/expected_output.json` 与本目录 `verifier/` 实际运行结果一致（可复现）。
- [x] `verifier/evidence_verifier.py` 与 CodeLens 仓库版本一致、仅使用标准库，且具备路径沙箱与无哈希探测通道的安全约束。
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

1. 访问 `https://agentichub.openjiuwen.com/`，通过页面登录入口使用 GitCode 或 GitHub 账号授权登录。
2. 点击右上角「+ 发布」→ 类型选 **Skill** → 首次发布选「新 Skill」。
3. 填写包名 `evidence-verifier`（须与 `SKILL.md` frontmatter 的 `name` 及上传目录名一致）、显示名、版本 `1.0.1`（三段数字、无 `v` 前缀）、简介与标签；可见性选「公开」。若同版本已存在，勾选「强制覆盖」或升版本后再提交。
4. 选择本地 `evidence-verifier/` 文件夹（网页端自动打包并计算 SHA-256），并单独上传 PNG 图标。
5. 点击「上传发布」，在个人中心「我的 Skills」查看状态；状态流转为 `审查中` → `审核中` → `发布成功` / `发布失败`。审核通过后公开资产出现在市场。

## 3. 发布信息

| 字段 | 值 | 说明 |
|---|---|---|
| 发布平台地址 | `https://agentichub.openjiuwen.com/` | 官方托管实例；发布指南：`https://agentichub.openjiuwen.com/publish-guide`。 |
| Skill 详情页链接 | https://agentichub.openjiuwen.com/skills/f069ab3636424d5f91dd66c0073d307f?version=1.0.1 | 1.0.1 安全加固版已发布上架，公开可访问。 |
| 发布账号 / 组织 | 以实际登录授权的 GitCode / GitHub 账号为准 | 作者信息在个人中心可见。 |
| 版本与变更记录 | 1.0.0（初始版本）；1.0.1（安全加固版） | 见第 4 节。 |
| 审核状态 | 已发布（1.0.1） | 审核通过并公开上架。 |

配套的 11 个业务模块 Skill（`codelens-*`，1.0.0）详情页链接见 `../ecosystem_report.md` 第 4 节。

以本核验器为参考原型，已向上游 `openJiuwen-ai/jiuwenswarm` 提交功能提案 issue [#16956](https://github.com/openJiuwen-ai/jiuwenswarm/issues/16956)（ `[Feature]: 为文件/代码引用提供独立证据核验能力（路径 + 行号区间 + 片段 sha256）`，状态 open）；PR 待维护者确认能力归属后再按上游贡献规范提交。

## 4. 安全加固说明（1.0.1）

1. 新增 `_resolve_within_root()`：给定 `project_root` 时强制路径沙箱，`file_path` 须为相对路径，`os.path.realpath` 规范化后严格位于根目录内（`os.path.commonpath` 校验），拒绝绝对路径、`../` 逃逸与指向根目录外的符号链接；该校验先于文件存在性判断，避免探测越界文件。未给定 `project_root` 时同样禁止 `..` 穿越。
2. 任何 `FAILED` 结果都不回传 `actual_hash`（恒为 `None`），仅在 `PASSED` 时返回，消除对不可信证据来源的哈希探测通道。
3. 同步更新 `SKILL.md`、`schema/input.json`、`schema/output.json` 与 `backend/tests/test_verifier.py`（新增 4 项安全回归测试，后端全量 67 passed）。

## 5. 版本

- **1.0.0**：初始版本，封装纯标准库证据核验器（单条 CLI + 批量 Python API）。
- **1.0.1**：安全加固版，增加 `project_root` 路径沙箱、移除 `FAILED` 时的 `actual_hash` 回传，并完善发布指南。
