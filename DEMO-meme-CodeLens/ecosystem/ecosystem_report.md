# openJiuwen 生态使用现状与贡献（ecosystem_report）

> 团队：meme ｜ 作品：CodeLens ｜ 仓库：https://github.com/Emily11-03/CodeLens
> openJiuwen 官方参考仓（生态使用 / 贡献对象）：https://github.com/openJiuwen-ai/jiuwenswarm

## 1. 生态使用现状

| 维度 | 现状 | 说明 |
|---|---|---|
| 平台对接 | 自建 WorkSwarm 适配层，默认降级 | `backend/codelens/adapters/workswarm_adapter.py` 封装了平台任务下发、结果收集、工具注册、回调接收的接口轮廓；当前未接入 `agent-core` / `JiuwenSwarm` 真实平台。默认 `WORKSWARM_DEGRADE=true`，适配层以真实本地工具（文件解析 + bandit）+ 文件内容规则产出结论，跑通端到端闭环。 |
| 真实平台路径 | 接口已预留，待接入验证 | 设置 `WORKSWARM_DEGRADE=false`、`WORKSWARM_BASE_URL`、`WORKSWARM_TOKEN` 即可切换真实模式；当前未在真实平台环境验证，`dispatch/collect` 字段映射、回调落库、结果轮询、重试退避需接入真实平台后回归。 |
| 自定义工具 | 已实现并接入流水线 | `tools/file_parser_tool.py`、`tools/bandit_scan_tool.py` 为符合「工具只输出原始数据」的样板，由本地流水线直接调用；接入真实平台时可通过适配层 `register_tools` 注册。 |
| 运行时依赖 | 不调用 CodeArts Agent | CodeArts Agent 仅作开发期编码助手，不进入产品运行时链路。 |

未接入真实平台的原因：

1. 决赛周期内无稳定可用的 openJiuwen WorkSwarm 平台实例与凭据，无法保证演示稳定性与可复现。
2. 为保证「证据绑定 + 独立核验」核心创新的端到端可复现，优先以真实本地工具 + 规则分析保证输出真实性（非预设 / Mock 结果），不依赖不稳定的外部平台。
3. 适配层采用与真实平台同构的 DTO 与接口轮廓，降低后续接入成本。

相关文档与界面均以 `data_source=degrade` 标注当前数据来源。

## 2. 生态贡献资产

| 资产 | 路径 | 说明 | 发布状态 |
|---|---|---|---|
| 证据核验 Skill 资产包 | `ecosystem/evidence-verifier-skill/` | 将纯标准库证据核验器封装为独立、可复用的 Skill：`SKILL.md`、`manifest.json`、`verifier/evidence_verifier.py`、`schema/input.json`、`schema/output.json`、`examples/`、`README.md`、`LICENSE`、`PUBLISHING.md`。 | **1.0.1（安全加固版）**：已按 Agentic Hub Skill 规范完成打包，待平台审核发布；详情页链接以审核通过后的真实地址为准。 |
