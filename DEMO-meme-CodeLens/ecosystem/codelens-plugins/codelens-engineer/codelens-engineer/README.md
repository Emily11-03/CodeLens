# CodeLens 在职能力插件

> 团队：meme ｜ 作品：CodeLens ｜ 仓库：https://github.com/Emily11-03/CodeLens
> 定位：面向在职身份的 CodeLens 能力组合插件（`agent-plugin`），内置 8 个 Skill，挂载到宿主 Agent 后即可按需调用。

## 一、包含的 Skill（8 个）

| Skill 名 | 功能 | 能力来源（如实） |
|---|---|---|
| `evidence-verifier` | 证据核验（共享内核） | 路径沙箱 + 行号区间 + 片段 sha256 校验，FAILED 不回传 actual_hash |
| `codelens-code-review` | 代码审查 | 后端本地分析逻辑：文件解析 + 规则 + 可选 bandit + goal 相关性 + 证据核验 |
| `codelens-prompt-optimize` | 大模型提示词优化 | 前端规则引擎：要素检测 / 结构化优化 / 模型与技能建议 |
| `codelens-knowledge-base` | 私有知识库管理 | 本地 JSON 知识库 + 关键词召回（标题 3 分 / 正文 2 分） |
| `codelens-meeting-parse` | 会议纪要解析 | Agent 抽取需求 / 待办 / 风险 + 规则脚本生成分组、概要 / 详细设计、测试需求 |
| `codelens-risk-predict` | 项目风险预测分析 | Agent 识别风险 + 规则脚本展开原因 / 影响 / 触发条件 / 缓解建议 |
| `codelens-srs-generate` | 业务需求提取（SRS 生成） | 前端规则引擎：缺失要素检测 + SRS 模板生成 |
| `codelens-design-generate` | 概要&详细设计生成 | 前端规则引擎：SRS 缺失检测 + 概要 / 详细设计模板生成 |

## 二、挂载后的典型用法

- 代码审查：对上传的项目源码发起只读审查，结论必须绑定证据（文件路径 + 行号闭区间 + 片段 sha256），由 `evidence-verifier` 独立核验；核验失败的结论降级为假设。
- 通用辅助：用 `codelens-prompt-optimize` 优化提示词，用 `codelens-knowledge-base` 导入与检索私有知识库文档。
- 身份专属：按 `SKILL.md` 中的何时使用说明，直接调用上表对应模块 Skill。

## 三、能力边界（如实）

- `codelens-prompt-optimize`、`codelens-knowledge-base` 及在职专属模块中的规则/模板类能力为**本地规则引擎或本地文件检索**，不依赖大模型推理；
- 思维笔记、会议纪要、风险预测等 Skill 的语义抽取由宿主 Agent 按各 `SKILL.md` 执行，脚本只负责结构化渲染、分组与展开；
- 全部能力只读、本地运行、不修改用户源码；`evidence-verifier` 仅使用 Python 标准库。

## 四、源码与许可证

- 源码：https://github.com/Emily11-03/CodeLens （`ecosystem/codelens-skills/`）
- 许可证：Apache-2.0
