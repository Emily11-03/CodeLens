# CodeLens 模块 Skill 包（Agentic Hub 上传用）

> 团队：meme ｜ 作品：CodeLens ｜ 仓库：https://github.com/Emily11-03/CodeLens
> 说明：此前已提交的 `evidence-verifier`（1.0.1）只是**证据核验内核**（校验文件路径 / 行号区间 / 片段 sha256），不包含工作台各业务模块。本目录把学生、在职两种身份对应的模块功能全部封装为可独立上传的 Skill，并统一放置；已在此基础上按身份组合为 2 个插件上架。

## 一、Skill 清单与身份对应

| 分组 | 适用身份 | 对应模块（侧栏入口） | Skill 名（= 上传目录名） | 能力来源（如实） | 目录 | Agentic Hub 详情页 |
|---|---|---|---|---|---|---|
| 通用 | 学生 / 在职 / 自由开发者 | 代码审查 | `codelens-code-review` | 后端本地分析逻辑移植（文件解析 + 规则 + 可选 bandit + goal 相关 + 证据核验） | `common/codelens-code-review/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/08627bb3d6874b70a246f174da963ef2?version=1.0.0) |
| 通用 | 全部身份 | 大模型提示词优化 | `codelens-prompt-optimize` | 前端规则引擎（提示词要素检测 / 结构化优化 / 模型与技能建议） | `common/codelens-prompt-optimize/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/77399235dfd44b66a673bd70b6e35e67?version=1.0.0) |
| 通用 | 全部身份 | 私有知识库管理 | `codelens-knowledge-base` | 本地 JSON 知识库 + 关键词召回（标题 3 分 / 正文 2 分） | `common/codelens-knowledge-base/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/00fe055e3c994f1d8dcd8d4cc4275ae4?version=1.0.0) |
| 基础 | 共享内核 | 证据核验 | `evidence-verifier` | 纯标准库独立核验器（**已发布 1.0.1**；此处副本供插件整体打包） | `common/evidence-verifier/` | [v1.0.1](https://agentichub.openjiuwen.com/skills/f069ab3636424d5f91dd66c0073d307f?version=1.0.1) |
| 学生专属 | 计算机专业学生 | 代码思维流程笔记 | `codelens-mind-note` | Agent 阅读代码/文本填写正文 + 规则脚本渲染提纲与执行流程步骤 | `student/codelens-mind-note/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/8db2e2bbd7be4605b11036e4df5bc3bb?version=1.0.0) |
| 学生专属 | 计算机专业学生 | 实验文档知识提纲 | `codelens-exp-outline` | 前端规则引擎（7 小节提纲 / 知识点 / 行号证据引用） | `student/codelens-exp-outline/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/0bc4bbe1effb4dbf9991ddb256441c20?version=1.0.0) |
| 学生专属 | 计算机专业学生 | 课件辅助模块 | `codelens-courseware-assist` | 前端规则引擎（章节树 / 定义性质 / 对比 / 例题任务 / 速记版） | `student/codelens-courseware-assist/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/18dd70b774bc4337b2de71fcb4a82aa2?version=1.0.0) |
| 学生专属 | 计算机专业学生 | 报告检阅模块 | `codelens-report-review` | 前端规则引擎（问题信号检测 + 原文摘录 + 改进建议） | `student/codelens-report-review/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/5624849957b3481aad9585df161e25a0?version=1.0.0) |
| 在职专属 | 在职程序员 | 会议纪要解析 | `codelens-meeting-parse` | Agent 从纪要抽取需求/待办/风险 + 规则脚本生成分组、概要/详细设计、测试需求 | `engineer/codelens-meeting-parse/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/1e4ce56bbe244cbd9b1e619b352412de?version=1.0.0) |
| 在职专属 | 在职程序员 | 项目风险预测分析 | `codelens-risk-predict` | Agent 识别风险 + 规则脚本展开原因/影响/触发条件/缓解建议 | `engineer/codelens-risk-predict/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/f59420003f424ac7a107ff621056a2bf?version=1.0.0) |
| 在职专属 | 在职程序员 | 业务需求提取分析（SRS 生成） | `codelens-srs-generate` | 前端规则引擎（缺失要素检测 + SRS 模板生成） | `engineer/codelens-srs-generate/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/44dfa20126844dbc92984222fab45a4f?version=1.0.0) |
| 在职专属 | 在职程序员 | 概要&详细设计生成 | `codelens-design-generate` | 前端规则引擎（SRS 缺失检测 + 概要/详细设计模板生成） | `engineer/codelens-design-generate/` | [v1.0.0](https://agentichub.openjiuwen.com/skills/745430dd2a42428e904580466f551d4a?version=1.0.0) |

合计：**11 个新增模块 Skill + 1 个已有核验器 Skill = 12 个 Skill**（`codelens-` 前缀统一）。已按学生 / 在职身份组合为 2 个插件并上架，见 `../codelens-plugins/`。

每个 Skill 目录结构一致：`SKILL.md`（YAML frontmatter：`name/description/version/tags` + 用途/何时使用/输入输出/流程/限制）、`manifest.json`、`scripts/`、`schema/input.json`、`schema/output.json`、`examples/`（可复现输入与期望输出）、`README.md`、`LICENSE`（Apache-2.0）。

## 二、图标

`icons/<skill-name>.png`：512×512 PNG，均小于 50KB（平台要求 ≤5MB）。上传时在发布表单里单独上传对应图标。

## 三、上传步骤（Agentic Hub，已完成的流程记录）

1. 打开 `https://agentichub.openjiuwen.com/` → 右上角「+ 发布」→ 类型选 **Skill** →「新 Skill」。
2. 选择单个 Skill 目录上传（不要选 `codelens-skills/` 整包），例如 `codelens-skills/common/codelens-code-review/`；**包名须与目录名一致**（`codelens-code-review`）。
3. 版本填 `1.0.0`（三段数字、无 `v` 前缀）；可见性选「公开」；简介与标签可直接复制对应目录 `manifest.json` 的 `description` 与 `tags`。
4. 单独上传图标：`icons/codelens-code-review.png`。
5. 建议顺序：先传通用 3 个（`codelens-code-review`、`codelens-prompt-optimize`、`codelens-knowledge-base`）→ 再传学生专属 4 个 → 再传在职专属 4 个。
6. `evidence-verifier` 使用 `../evidence-verifier/`（1.0.1）与 `../evidence-verifier-icon.png` 提交，本目录 `common/evidence-verifier/` 只是同版本副本，**不要重复上传同名同版本**。
7. 插件升级：已完成。上述 Skill 已全部发布，并按身份组合为 `codelens-student`、`codelens-engineer` 2 个插件上架（见 `../codelens-plugins/README.md`）。

## 四、本地验证

需要 Python 3.10+ 与 Node.js 18+（仅用标准库 / 内置模块）。在本目录执行：

```bash
python verify_examples.py
```

脚本会：① 校验每个 Skill 的目录名 / `SKILL.md` frontmatter / `manifest.json` / schema / 图标；② 逐一运行各 Skill 的脚本并与 `examples/` 期望输出比对；③ 对知识库脚本用临时 store 验证导入与检索。全部通过输出 `ALL CHECKS PASSED`。

## 五、能力边界说明（如实）

- 提示词优化、实验提纲、课件辅助、报告检阅、SRS、概要&详细设计为**本地规则 / 模板引擎**（非大模型推理），与 CodeLens 产品内「本地规则引擎」标注一致；
- 代码审查为真实本地分析（可选 bandit；未安装时显式 `tool_unavailable`，不伪造告警），证据核验为纯标准库程序化校验；
- `codelens-mind-note`、`codelens-meeting-parse`、`codelens-risk-predict` 的语义抽取 / 风险识别由宿主 Agent 按 `SKILL.md` 执行，脚本负责结构化渲染、分组与展开，不把规则模板声称为模型生成；
- 所有脚本本地运行、不联网、不修改用户源码；知识库脚本仅写入显式指定的 `--store` 文件。
