# openJiuwen 生态使用现状与贡献（ecosystem_report）

> 团队：meme ｜ 作品：CodeLens ｜ 仓库：https://github.com/Emily11-03/CodeLens
> openJiuwen 官方参考仓（生态使用 / 贡献对象，**非本作品仓库**）：https://github.com/openJiuwen-ai/jiuwenswarm

本文**如实**说明 CodeLens 与 openJiuwen 生态的关系与贡献现状，不夸大、不编造。

## 1. 生态使用现状（如实）

| 维度 | 现状 | 说明 |
|---|---|---|
| 平台对接 | **自建 WorkSwarm 适配层，默认降级** | `backend/codelens/adapters/workswarm_adapter.py` 封装了平台下发 / 结果收集 / 工具注册 / 回调接收的接口轮廓，但**当前未真正接入** `agent-core` / `JiuwenSwarm` 真实平台。默认 `WORKSWARM_DEGRADE=true`，适配层以**真实本地工具（文件解析 + bandit）+ 文件内容规则**产出结论，跑通端到端闭环。 |
| 真实平台路径 | **未接入 / 适配层待接真实平台** | 真实模式接口已预留：设置 `WORKSWARM_DEGRADE=false`、`WORKSWARM_BASE_URL`、`WORKSWARM_TOKEN` 即可切换；但本轮**未在真实平台环境验证**（`dispatch/collect` 的真实字段映射、回调落库、结果轮询、重试退避需接入真实平台后回归）。 |
| 自定义工具 | 已实现、已接入流水线 | `tools/file_parser_tool.py`、`tools/bandit_scan_tool.py` 为符合“工具只输出原始数据”的样板；当前由本地流水线直接调用。若接真实平台，可通过适配层 `register_tools` 注册。 |
| 运行时依赖 | 运行时不调用 CodeArts Agent | CodeArts Agent 仅作开发期编码助手，**不进入产品运行时链路**。 |

**未接入真实平台的原因（如实说明）**：

1. 决赛周期内无稳定可用的 openJiuwen WorkSwarm 平台实例 / 凭据，无法保证演示稳定性与可复现。
2. 为保证“证据绑定 + 独立核验”核心创新的端到端可复现，优先以真实本地工具 + 规则分析保证**输出真实性**（非预设/Mock 结果），而非依赖不稳定的外部平台。
3. 适配层刻意做了与真实平台**同构的 DTO 与接口轮廓**，降低后续接入成本。

> 说明：以上为客观现状陈述；**不存在**已真实调用平台产生的日志或截图，相关文档与界面均以 `data_source=degrade` 如实标注。

## 2. 生态贡献资产

| 资产 | 路径 | 说明 | 发布状态 |
|---|---|---|---|
| 证据核验 Skill 资产包 | `ecosystem/evidence-verifier-skill/` | 将纯标准库证据核验器封装为独立、可复用的 Skill：`SKILL.md`、`manifest.json`、独立 `verifier/` 源码副本、`schema/input.json`、`schema/output.json`、`examples/`、`README.md`、`LICENSE`、`PUBLISHING.md`。 | **已提交审核，首次未通过 → 已修复待重新提交（1.0.1）**：首次审核指出路径越界与 `actual_hash` 探测通道两项安全问题及 PUBLISHING.md 待填占位符残留，已全部修复（详见 `PUBLISHING.md` 第 4 节）；审核通过后的 Hub 链接将在发布成功时如实回填，**当前不填写任何不存在的链接**。 |

## 3. 待办（issue / PR）

- 接入真实 openJiuwen WorkSwarm / JiuwenSwarm：将适配层 `dispatch_task/collect_result` 对接真实平台 API，并回归回调落库、结果轮询、失败重试。
- 将 `evidence-verifier-skill` 1.0.1 重新提交至 Agentic Hub 审核，通过后补充发布后的可访问链接（当前尚未通过，不填写不存在的链接）。
- 视生态规范提交相关 issue / PR（当前**尚未提交**，故不列出任何虚构编号）。

## 4. 声明

- 本报告不包含任何虚构的 openJiuwen issue / PR / Agentic Hub 链接。
- 生态使用与贡献状态随项目进展更新；以本文件与代码实际状态为准。