# openJiuwen 生态使用与贡献说明（ecosystem_report）

> 团队：meme ｜ 作品：CodeLens ｜ 仓库：https://github.com/Emily11-03/CodeLens
> openJiuwen 官方参考仓：https://github.com/openJiuwen-ai/jiuwenswarm

## 1. 生态使用情况

| 维度 | 现状 | 说明 |
|---|---|---|
| 平台对接 | 自建 WorkSwarm 适配层，默认降级 | `backend/codelens/adapters/workswarm_adapter.py` 封装平台任务下发、结果收集、工具注册、回调接收的接口轮廓；当前未接入 `agent-core` / `JiuwenSwarm` 真实平台。默认 `WORKSWARM_DEGRADE=true`，适配层以真实本地工具（文件解析 + bandit）+ 文件内容规则产出结论，跑通端到端闭环。 |
| 真实平台路径 | 接口已预留，待接入验证 | 设置 `WORKSWARM_DEGRADE=false`、`WORKSWARM_BASE_URL`、`WORKSWARM_TOKEN` 即可切换真实模式；`dispatch/collect` 字段映射、回调落库、结果轮询、重试退避需接入真实平台后回归。 |
| 自定义工具 | 已实现并接入流水线 | `tools/file_parser_tool.py`、`tools/bandit_scan_tool.py` 只输出原始数据，由本地流水线直接调用；接入真实平台时可通过适配层注册工具。 |
| 运行时依赖 | 不调用 CodeArts Agent | CodeArts Agent 仅作开发期编码助手，不进入产品运行时链路。 |

未接入真实平台的原因：

1. 决赛周期内无稳定可用的 openJiuwen WorkSwarm 平台实例与凭据，无法保证演示稳定性与可复现。
2. 为保证「证据绑定 + 独立核验」核心创新的端到端可复现，以真实本地工具 + 规则分析保证输出真实性（非预设 / Mock 结果），不依赖不稳定的外部平台。
3. 适配层采用与真实平台同构的 DTO 与接口轮廓，降低后续接入成本。

相关文档与界面均以 `data_source=degrade` 标注当前数据来源。

## 2. 生态贡献资产

### 2.1 证据核验 Skill：`evidence-verifier`

| 项 | 内容 |
|---|---|
| 路径 | `ecosystem/evidence-verifier-skill/` |
| 功能 | 将纯标准库证据核验器封装为独立、可复用的 Skill：校验文件路径存在、行号区间合法、片段 sha256 指纹一致；返回 `PASSED / FAILED` 与失败原因。 |
| 规范内容 | `SKILL.md`（YAML frontmatter：`name/description/version/tags`）、`manifest.json`、`verifier/evidence_verifier.py`、`schema/input.json`、`schema/output.json`、`examples/`、`README.md`、`LICENSE`（Apache-2.0）、`PUBLISHING.md` |
| 安全加固（1.0.1） | 路径必须位于 `project_root` 沙箱内（`realpath` + `commonpath`，拒绝绝对路径、`../` 逃逸、越界符号链接）；核验 `FAILED` 时不回传 `actual_hash`；行号语义明确为 1-based 闭区间。 |
| 发布状态 | 已发布（1.0.1 安全加固版），详情页：https://agentichub.openjiuwen.com/skills/f069ab3636424d5f91dd66c0073d307f?version=1.0.1 |

### 2.2 业务模块 Skill 包：`codelens-skills`（11 个模块 + 核验器副本）

路径：`ecosystem/codelens-skills/`。按学生、在职两种身份的侧栏模块封装为可独立调用的 Skill，统一 `codelens-` 前缀，均已在 Agentic Hub 发布；在此基础上已按身份组合为 2 个插件上架（见 2.3）。

| 分组 | 适用身份 | 模块 | Skill 名 | 能力来源 | Agentic Hub 详情页 |
|---|---|---|---|---|---|
| 通用 | 全部身份 | 代码审查 | `codelens-code-review` | 后端本地分析逻辑（文件解析 + 内容规则 + 可选 bandit + goal 相关性 + 证据核验） | [v1.0.0](https://agentichub.openjiuwen.com/skills/08627bb3d6874b70a246f174da963ef2?version=1.0.0) |
| 通用 | 全部身份 | 大模型提示词优化 | `codelens-prompt-optimize` | 前端规则引擎（提示词要素检测 / 结构化优化 / 模型与技能建议） | [v1.0.0](https://agentichub.openjiuwen.com/skills/77399235dfd44b66a673bd70b6e35e67?version=1.0.0) |
| 通用 | 全部身份 | 私有知识库管理 | `codelens-knowledge-base` | 本地 JSON 知识库 + 关键词召回（标题 3 分 / 正文 2 分） | [v1.0.0](https://agentichub.openjiuwen.com/skills/00fe055e3c994f1d8dcd8d4cc4275ae4?version=1.0.0) |
| 基础 | 共享内核 | 证据核验 | `evidence-verifier` | 纯标准库独立核验器（1.0.1 副本，供插件整体打包） | [v1.0.1](https://agentichub.openjiuwen.com/skills/f069ab3636424d5f91dd66c0073d307f?version=1.0.1) |
| 学生专属 | 计算机专业学生 | 代码思维流程笔记 | `codelens-mind-note` | Agent 填写正文 + 规则脚本渲染提纲与执行流程步骤 | [v1.0.0](https://agentichub.openjiuwen.com/skills/8db2e2bbd7be4605b11036e4df5bc3bb?version=1.0.0) |
| 学生专属 | 计算机专业学生 | 实验文档知识提纲 | `codelens-exp-outline` | 前端规则引擎（7 小节提纲 / 知识点 / 行号证据引用） | [v1.0.0](https://agentichub.openjiuwen.com/skills/0bc4bbe1effb4dbf9991ddb256441c20?version=1.0.0) |
| 学生专属 | 计算机专业学生 | 课件辅助模块 | `codelens-courseware-assist` | 前端规则引擎（章节树 / 定义性质 / 对比 / 例题任务 / 速记版） | [v1.0.0](https://agentichub.openjiuwen.com/skills/18dd70b774bc4337b2de71fcb4a82aa2?version=1.0.0) |
| 学生专属 | 计算机专业学生 | 报告检阅模块 | `codelens-report-review` | 前端规则引擎（问题信号检测 + 原文摘录 + 改进建议） | [v1.0.0](https://agentichub.openjiuwen.com/skills/5624849957b3481aad9585df161e25a0?version=1.0.0) |
| 在职专属 | 在职程序员 | 会议纪要解析 | `codelens-meeting-parse` | Agent 抽取需求 / 待办 / 风险 + 规则脚本生成分组、概要 / 详细设计、测试需求 | [v1.0.0](https://agentichub.openjiuwen.com/skills/1e4ce56bbe244cbd9b1e619b352412de?version=1.0.0) |
| 在职专属 | 在职程序员 | 项目风险预测分析 | `codelens-risk-predict` | Agent 识别风险 + 规则脚本展开原因 / 影响 / 触发条件 / 缓解建议 | [v1.0.0](https://agentichub.openjiuwen.com/skills/f59420003f424ac7a107ff621056a2bf?version=1.0.0) |
| 在职专属 | 在职程序员 | 业务需求提取分析（SRS 生成） | `codelens-srs-generate` | 前端规则引擎（缺失要素检测 + SRS 模板生成） | [v1.0.0](https://agentichub.openjiuwen.com/skills/44dfa20126844dbc92984222fab45a4f?version=1.0.0) |
| 在职专属 | 在职程序员 | 概要&详细设计生成 | `codelens-design-generate` | 前端规则引擎（SRS 缺失检测 + 概要 / 详细设计模板生成） | [v1.0.0](https://agentichub.openjiuwen.com/skills/745430dd2a42428e904580466f551d4a?version=1.0.0) |

每个 Skill 目录结构一致：`SKILL.md`（YAML frontmatter）、`manifest.json`、`scripts/`、`schema/input.json`、`schema/output.json`、`examples/`（可复现输入与期望输出）、`README.md`、`LICENSE`（Apache-2.0）。图标位于 `ecosystem/codelens-skills/icons/`（512×512 PNG，均小于 50KB）；完整清单与上传指引见 `ecosystem/codelens-skills/README.md`。

资产校验：`python ecosystem/codelens-skills/verify_examples.py` —— 校验 12 个 Skill 的元数据、frontmatter、入口脚本、图标、schema，并逐一运行示例与期望输出比对。

### 2.3 身份能力插件：`codelens-student` / `codelens-engineer`

路径：`ecosystem/codelens-plugins/`。将已发布的 Skill 按工作台侧栏身份组合为 2 个 `agent-plugin` 插件：每个插件自包含 8 个 Skill（共享核验内核 + 通用 3 + 身份专属 4），挂载一个插件即可获得该身份的完整能力；12 个单 Skill 保持独立可用，插件是其组合形态。

| 插件名 | 显示名 | 适用身份 | 内置 Skill（8 个） | 版本 | Agentic Hub 详情页 |
|---|---|---|---|---|---|
| `codelens-student` | CodeLens 学生能力插件 | 计算机专业学生 | `evidence-verifier`、`codelens-code-review`、`codelens-prompt-optimize`、`codelens-knowledge-base`、`codelens-mind-note`、`codelens-exp-outline`、`codelens-courseware-assist`、`codelens-report-review` | 1.0.0 | [v1.0.0](https://agentichub.openjiuwen.com/assets/1bdcad5fe7a84ce29c98890dc2c9931a?version=1.0.0) |
| `codelens-engineer` | CodeLens 在职能力插件 | 在职程序员 | `evidence-verifier`、`codelens-code-review`、`codelens-prompt-optimize`、`codelens-knowledge-base`、`codelens-meeting-parse`、`codelens-risk-predict`、`codelens-srs-generate`、`codelens-design-generate` | 1.0.0 | [v1.0.0](https://agentichub.openjiuwen.com/assets/ad4325d6e18c4f298940799101fb6195?version=1.0.0) |

包结构：zip 顶层唯一目录 `<name>/`，含外层 `plugin.yaml`（`runtime.type: agent-plugin`、`metadata.author: meme`）与 512×512 `icon.png`；内层 `<name>/manifest.json`（`package_type: "plugin"`、`id` 等于插件名、`skills[]` 8 项 `mode: "all"`）、`README.md` 详情说明与 `skills/` 内嵌 Skill 目录。插件详情页地址为 `/assets/<id>?version=1.0.0`（单 Skill 为 `/skills/<id>`）。

资产校验：`python ecosystem/codelens-plugins/verify_plugins.py` —— 校验 zip 顶层结构、`plugin.yaml` / `manifest.json` 字段、Skill 路径与 frontmatter、图标 PNG、无缓存文件与越界路径，结果 `ALL PLUGIN CHECKS PASSED (2 plugins)`；内置 Skill 与 `ecosystem/codelens-skills/` 源逐文件 SHA-256 一致。打包文件：`codelens-student.zip`、`codelens-engineer.zip`。

## 3. 使用说明与调用示例

### 3.1 独立核验器 CLI

在仓库 `backend/` 目录执行（`--root` 指定沙箱根，`--file` 为相对根目录的路径）：

```bash
# 合法证据 → PASSED
python -m codelens.verifier.evidence_verifier --root .. --file examples/tampered-evidence/sample.py --line-start 1 --line-end 1 --hash 9f589ce0512dfdd05527e883c2f623e2db9e17cf3aff4e2b569f162265dad0ae

# 篡改行号（9999）→ FAILED / 行号越界
python -m codelens.verifier.evidence_verifier --root .. --file examples/tampered-evidence/sample.py --line-start 9999 --line-end 9999 --hash tampered_for_demo

# 沙箱越界（../.env）→ FAILED / 路径越界
python -m codelens.verifier.evidence_verifier --root .. --file ../../.env --line-start 1 --line-end 1 --hash any
```

### 3.2 模块 Skill 示例

```bash
# 代码审查 Skill（goal=审查硬编码 → 硬编码结论置顶；--demo-tamper 演示篡改拦截）
python ecosystem/codelens-skills/common/codelens-code-review/scripts/code_review.py \
  --root ecosystem/codelens-skills/common/codelens-code-review/examples/sample-project \
  --goal "审查硬编码" --no-bandit

# 学生专属：实验文档知识提纲
node ecosystem/codelens-skills/student/codelens-exp-outline/scripts/build_outline.mjs \
  --file ecosystem/codelens-skills/student/codelens-exp-outline/examples/input.txt \
  --name "实验文档.md"

# 在职专属：SRS 生成
node ecosystem/codelens-skills/engineer/codelens-srs-generate/scripts/generate_srs.mjs \
  --file ecosystem/codelens-skills/engineer/codelens-srs-generate/examples/input.txt \
  --project "课程实验管理系统" --tags "教育,实验" --role "学生与教师" --now "2026-12-23 16:00:00"
```

## 4. 发布状态与链接

- 项目仓库：https://github.com/Emily11-03/CodeLens
- 资产源码路径：`ecosystem/evidence-verifier-skill/`、`ecosystem/codelens-skills/`、`ecosystem/codelens-plugins/`
- Agentic Hub 发布：**12 个 Skill 与 2 个插件已全部发布上架**（公开可检索），清单如下：

| 资产 | 版本 | 详情页链接 |
|---|---|---|
| Skill `evidence-verifier` | 1.0.1 | https://agentichub.openjiuwen.com/skills/f069ab3636424d5f91dd66c0073d307f?version=1.0.1 |
| `codelens-code-review` | 1.0.0 | https://agentichub.openjiuwen.com/skills/08627bb3d6874b70a246f174da963ef2?version=1.0.0 |
| `codelens-prompt-optimize` | 1.0.0 | https://agentichub.openjiuwen.com/skills/77399235dfd44b66a673bd70b6e35e67?version=1.0.0 |
| `codelens-knowledge-base` | 1.0.0 | https://agentichub.openjiuwen.com/skills/00fe055e3c994f1d8dcd8d4cc4275ae4?version=1.0.0 |
| `codelens-mind-note` | 1.0.0 | https://agentichub.openjiuwen.com/skills/8db2e2bbd7be4605b11036e4df5bc3bb?version=1.0.0 |
| `codelens-exp-outline` | 1.0.0 | https://agentichub.openjiuwen.com/skills/0bc4bbe1effb4dbf9991ddb256441c20?version=1.0.0 |
| `codelens-courseware-assist` | 1.0.0 | https://agentichub.openjiuwen.com/skills/18dd70b774bc4337b2de71fcb4a82aa2?version=1.0.0 |
| `codelens-report-review` | 1.0.0 | https://agentichub.openjiuwen.com/skills/5624849957b3481aad9585df161e25a0?version=1.0.0 |
| `codelens-meeting-parse` | 1.0.0 | https://agentichub.openjiuwen.com/skills/1e4ce56bbe244cbd9b1e619b352412de?version=1.0.0 |
| `codelens-risk-predict` | 1.0.0 | https://agentichub.openjiuwen.com/skills/f59420003f424ac7a107ff621056a2bf?version=1.0.0 |
| `codelens-srs-generate` | 1.0.0 | https://agentichub.openjiuwen.com/skills/44dfa20126844dbc92984222fab45a4f?version=1.0.0 |
| `codelens-design-generate` | 1.0.0 | https://agentichub.openjiuwen.com/skills/745430dd2a42428e904580466f551d4a?version=1.0.0 |
| 插件 `codelens-student`（学生能力插件，8 Skill） | 1.0.0 | https://agentichub.openjiuwen.com/assets/1bdcad5fe7a84ce29c98890dc2c9931a?version=1.0.0 |
| 插件 `codelens-engineer`（在职能力插件，8 Skill） | 1.0.0 | https://agentichub.openjiuwen.com/assets/ad4325d6e18c4f298940799101fb6195?version=1.0.0 |

- 插件升级：已完成。11 个 `codelens-*` 模块 Skill 与共享内核 `evidence-verifier` 已按学生 / 在职身份组合为 2 个插件（`codelens-student`、`codelens-engineer`）并在 Agentic Hub 上架；单 Skill 仍可按需独立调用。
- 上游 issue / PR：已向 `openJiuwen-ai/jiuwenswarm` 提交 1 条功能提案 issue（未提交 PR，待维护者确认能力归属后再按贡献规范提交）：
  - [#16956 `[Feature]: 为文件/代码引用提供独立证据核验能力（路径 + 行号区间 + 片段 sha256）`](https://github.com/openJiuwen-ai/jiuwenswarm/issues/16956)（提交者 `Emily11-03`，状态 open）
  - 提案以 `evidence-verifier` 1.0.1 为参考原型，聚焦「通用文件/行号引用证据核验」这一上游缺口，并如实界定其能力边界为一致性核验 / 接地门槛；候选落点为 `workswarm-builtin` 内置能力或 Hub 独立 Skill。
