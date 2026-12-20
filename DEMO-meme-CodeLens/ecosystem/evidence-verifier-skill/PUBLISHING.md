# 发布到 Agentic Hub（发布指南）

本文件说明如何将 `evidence-verifier` Skill 资产包发布到 openJiuwen Agentic Hub（或对应的技能市场）。**具体发布 CLI 与命令以官方最新文档为准**；本文件对尚不确定的信息一律标注 `TODO`，不填写任何不存在的链接。

## 1. 发布前检查清单

- [ ] `manifest.json` 字段完整：`name / version / entrypoint / runtime / inputs / outputs / license`。
- [ ] `SKILL.md` 包含 名称 / 用途 / 何时使用 / 输入输出 / 限制。
- [ ] `schema/input.json` 与 `schema/output.json` 为合法 JSON Schema，可被校验器解析。
- [ ] `examples/expected_output.json` 与本目录 `verifier/` 实际运行结果一致（可复现）。
- [ ] `verifier/evidence_verifier.py` 与 CodeLens 仓库版本一致、**仅标准库**。
- [ ] `LICENSE`（Apache-2.0）随包分发。

## 2. 建议发布步骤（以官方文档为准）

1. 校验 `manifest.json`（具体校验命令：TODO，以官方文档为准）。
2. 将本目录打包为 zip（保留目录结构）。
3. 登录发布账号并创建 Skill 条目（登录方式：TODO，以官方文档为准）。
4. 上传 zip、填写名称/简介/标签（可参考 `manifest.json`）。
5. 提交审核 → 审核通过后发布。

## 3. 待填写字段（TODO）

| 字段 | 值 | 说明 |
|---|---|---|
| 发布平台地址 | TODO | 官方 Agentic Hub 地址，以官方文档为准；**当前不填写，避免编造**。 |
| Skill 详情页链接 | TODO | 发布成功后回填。 |
| 发布账号 / 组织 | TODO | 发布者信息，发布时填写。 |
| 版本与变更记录 | 1.0.0（初始版本） | 后续迭代在此追加。 |
| 审核状态 | TODO | 提交后更新。 |

## 4. 版本

- **1.0.0**：初始版本，封装纯标准库证据核验器（单条 CLI + 批量 Python API）。