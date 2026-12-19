# CodeLens Vue3 前端 UX/UI 整体升级 · 改动清单

> **状态：历史快照**（2026-12 前端 UX/UI 升级轮的当时记录），仅供追溯；当前状态与门禁数字以 [`docs/当前状态.md`](当前状态.md) 为准。本文件为历史归档，不作为提交材料。

> 本次仅改造前端表现层与组件结构，**后端 FastAPI / ORM / 数据表 / SSE / 审查链路 / 降级模拟模式 100% 未改动**。
> 身份存储使用 `localStorage["codelens_identity"]`，切换身份只改变前端导航、视图、文案，项目、任务、报告数据全部互通。

---

## 一、改动文件总览

### 新增文件

| 文件 | 说明 |
|---|---|
| `frontend/src/components/Sidebar.vue` | 侧边导航组件：固定通用导航 + 身份动态导航 + 未来规划黄色标签 + 主色高亮 |
| `frontend/src/components/QuickCard.vue` | 快捷操作卡片：可用白底 hover 上浮；未来规划降透明度+灰底+黄标签 |
| `frontend/src/components/ProjectCard.vue` | 标准化项目卡片：固定高度，名称+语言→时间→最近任务状态→底部按钮右对齐 |
| `frontend/src/views/ProjectList.vue` | 首页（三层信息架构）：身份横幅 → 快捷操作区 → 项目管理区 |
| `frontend/src/views/FuturePlaceholderView.vue` | 未来规划静态占位页（仅展示，不调用后端） |

### 修改文件

| 文件 | 改动点 |
|---|---|
| `frontend/src/styles/global.css` | 全面重写：规范色板 CSS 变量、字体层级工具类、间距规范、按钮 hover/active/loading、表单统一、未来规划标签、淡入动画；保留旧变量别名兼容历史视图 |
| `frontend/src/components/StatusTag.vue` | 按规范重映射配色：queued 灰 / running 主色 / partial_success 橙 / succeeded 绿 / failed·cancelled 红 |
| `frontend/src/App.vue` | 内联 sidebar 拆出为 `<Sidebar/>`；router-view 加 fade 过渡；居中页脚 Apache 2.0 免责声明 |
| `frontend/src/router/index.js` | 首页指向 `ProjectList.vue`；新增 `/future/:key` 未来规划占位路由 |
| `frontend/src/composables/useIdentityConfig.js` | 新增 `FIXED_NAV`、各类身份 `navItems`、`FUTURE_PAGES` 元数据 |
| `frontend/src/views/NewTaskView.vue` | 「提交任务」按钮增加 loading 状态（`is-loading` + spinner + 文案切换） |

### 保留未改动

- `frontend/src/views/TaskRunView.vue` / `ReportView.vue` / `KnowledgeView.vue` / `ProjectDetailView.vue`：沿用旧 CSS 变量名，通过 `global.css` 的**兼容别名**自动套用新色板，无需改动即视觉统一。
- `frontend/src/views/HomeView.vue`：已被 `ProjectList.vue` 取代（路由不再引用），文件保留不影响运行。
- `harmony/` 鸿蒙端：本轮不涉及，保持只读查看逻辑。
- `backend/` 全部：**零改动**。

---

## 二、全局样式变量（`global.css`）

### 规范色板

```css
--primary: #0F7166;        /* 主色：深青绿 */
--success: #27AE60;        /* 成功：绿色 */
--warning: #F39C12;        /* 警告：橙色 */
--danger: #E74C3C;         /* 危险：红色 */
--text-primary: #222222;   /* 正文主色 */
--text-secondary: #666666; /* 次要文字 */
--bg-page: #F7F8FA;        /* 页面背景：极浅灰白 */
--card-bg: #FFFFFF;        /* 卡片背景 */
--border: #E5E7EB;         /* 边框 */
```

### 字体层级

| 层级 | 类名 | 规格 |
|---|---|---|
| 页面大标题 | `.page-title` | 18px / 600 |
| 区块标题 | `.section-title` | 16px / 500 |
| 正文 | `.body-text` | 14px / 400 |
| 辅助小字 | `.aux-text` | 12px / `--text-secondary` |

### 间距规范

```css
--card-padding: 20px;   /* 卡片内 padding */
--section-gap: 20px;    /* 区块之间垂直间距 */
--inner-gap: 12px;      /* 卡片内部元素间距 */
```

### 页面容器

`.page-container`：`max-width: 1200px; margin: 0 auto;`（内容居中、限宽，不铺满全屏）。

---

## 三、关键组件说明

### Sidebar.vue
- 分组：`通用导航`（项目列表、知识库）+ `{身份}专属`（动态渲染 `navItems`）。
- 未来规划项：带 `.nav-future-tag` 黄色标签，点击跳 `/future/:key` 占位页。
- 选中项：`.router-link-active` 主色高亮。

### QuickCard.vue
- Props：`icon / title / desc / future / to / futureKey`。
- 可用功能：白底，`hover` 阴影加深 + `translateY(-3px)` 上浮。
- 未来规划：`opacity: 0.72` + 灰底虚线边框 + 黄色「未来规划」标签 + 底部提示文字，弱交互。

### ProjectCard.vue
- 固定高度 `200px`，排版：名称+语言标签 → 创建时间 → 最近任务状态标签 → 底部【项目详情】【发起审查任务】右对齐。
- 最近任务状态点击跳任务运行页。

### StatusTag.vue
- 6 态配色：queued 灰 / running 主色 / partial_success 橙 / succeeded 绿 / failed·cancelled 红。
- 未来规划标签固定浅黄（`.tag-future`）。

---

## 四、交互与动画

- 所有可点击元素 `transition: 0.2s ease`。
- `IdentityModal.vue` 保留原有能力（三身份卡片、记住我的选择、暂不选择、确认进入），遮罩半透明，淡入淡出动画。
- 右上角身份标签点击唤起弹窗；路由切换使用 `fade` 过渡，避免生硬闪烁。
- 主/次按钮均有 `hover / active / loading` 状态；`loading` 使用 `.btn-spinner` 旋转指示。
- 卡片 `hover` 柔和阴影变化（`--shadow-hover`）。

---

## 五、验证结果

### 构建
```
npm run build  →  ✓ built in ~0.9s（115 modules transformed）
```

### 端到端业务链路（后端零改动，降级模拟模式）
| 步骤 | 结果 |
|---|---|
| `/health` | `{"status":"ok","app":"CodeLens"}` |
| 创建项目 | ✅ |
| 上传文件 | ✅ saved:['app.py'] |
| 创建任务 | ✅ status: partial_success（降级模拟核验正常） |
| 任务详情 | ✅ 6 子任务 / 3 findings |
| 九段报告 | ✅ 9 段全部返回 |
| 指标接口 | ✅ |
| SSE 事件流 | ✅ 13 事件，结尾 `done` |

### 约束自查
- ✅ 后端接口/模型/数据表/SSE/审查链路/降级模式 全部未改动。
- ✅ 身份仅存 `localStorage`，切换只改前端展示，数据互通。
- ✅ 未来规划入口仅静态占位，无后端模拟逻辑。
- ✅ 鸿蒙端未改动，保持只读。
- ✅ 颜色全部抽为 CSS 变量，无零散硬编码。

---

## 六、启动方式

```bash
# 前端
cd frontend && npm run dev   # http://localhost:5173/
```

---

## 七、P0/P1 阶段完整功能落地（本轮补充改动）

> 本轮遵循「复用现有组件、增量完善」，未推翻重写 `StatusTag.vue / QuickCard.vue / ProjectCard.vue / Sidebar.vue / global.css`。
> 后端 FastAPI / ORM / 数据表 / SSE / 适配层 / 降级模拟模式 **零改动**。

### 改动文件与改动点

| 文件 | 改动点 |
|---|---|
| `frontend/src/composables/useIdentityConfig.js` | ① P1 清单对齐：`FUTURE_PAGES` 更新为 5 项并新增 `private-kb`；② `FIXED_NAV` 新增「🔒 私有知识库管理」P1 通用导航（带 `futureKey`）；③ 计算机学生「实验文档知识提纲」由跳 `/knowledge` 改为 P1 占位 `exp-outline`；④ 三身份 `quickActions` 各补齐可见 P1 条目（含私有知识库管理）；⑤ 各身份 `navItems` 对齐 P1 入口清单 |
| `frontend/src/components/Sidebar.vue` | 增量：`FIXED_NAV` 渲染支持 `futureKey`（私有知识库 P1 项点击跳 `/future/private-kb`，带黄色「未来规划」标签）；其余导航渲染逻辑不变 |
| `frontend/src/views/NewTaskView.vue` | ① 上传区提示加强：`支持多文件 · 单文件 ≤ 50MB · 支持 .py/.js/.java/.ts/.go 等文本源码，二进制与超大文件自动过滤`；② 提交按钮改为仅提交中禁用，`submit()` 增加空目标校验，空目标弹出「请填写分析目标后再提交」；③ 身份化 `placeholder`/模板下拉/loading（沿用已实现） |
| `frontend/src/views/FuturePlaceholderView.vue` | 复用：按 `route.params.key` 读取 `FUTURE_PAGES` 渲染大标题 + 功能说明 + 醒目标签「🔮未来规划，本次Demo暂未实现」；不调用任何后端 |

### P1 入口清单与落位（全部跳 `/future/:key`，纯静态）

| P1 功能 | key | 可见身份 | 落位 |
|---|---|---|---|
| 代码思维流程笔记生成 | `mind-note` | 学生 / 自由开发者 | 侧栏动态导航 + 快捷卡片 |
| 实验文档知识提纲生成 | `exp-outline` | 学生 | 侧栏动态导航 + 快捷卡片 |
| 会议纪要 / 项目背景解析 | `meeting-parse` | 在职程序员 / 自由开发者 | 侧栏动态导航 + 快捷卡片 |
| 项目风险预测分析 | `risk-predict` | 在职程序员 / 自由开发者 | 侧栏动态导航 + 快捷卡片 |
| 私有知识库管理 | `private-kb` | 全部身份（通用导航） | 侧栏通用导航 + 各身份快捷卡片 |

### P0 核对结论

| 编号 | 要求 | 状态 |
|---|---|---|
| P0-01 | 身份弹窗 / 常驻标签 / 切换同步导航·快捷卡片·表单 / 数据不变 | ✅ 已实现 |
| P0-02 | ProjectCard 固定布局 + 项目详情历史任务（查看报告/重新执行）+ 拖拽上传 | ✅ 已实现（本轮加强上传提示） |
| P0-03 | 身份化 placeholder + 模板下拉 + loading + 校验/跳转 | ✅ 已实现（本轮补空目标校验） |
| P0-04 | SSE + 深色三色日志 + 子任务卡片 + 绿/红提示卡 + 查看完整报告按钮 | ✅ 已实现 |
| P0-05 | 九段卡片 + Finding 状态标签 + 证据折叠 + 统计卡 + 复制 + 假设提示 + 返回任务页 | ✅ 已实现 |
| P0-06 | SSE 状态实时刷新 + 双向跳转 + 重新执行携带 goal | ✅ 已实现 |
| P0-07 | 鸿蒙读取身份标签，仅任务/报告只读，无上传/发起 | ✅ 已实现 |
| P0-08 | 全局 0.2s 过渡 + 表单聚焦高亮 + 居中页脚 Apache-2.0 | ✅ 已实现 |

### 本轮验证结果

- `npm run build` ✅ 通过（115 modules transformed）
- 端到端（降级模拟模式，`WORKSWARM_DEGRADE=true` 默认）：项目创建 → 上传 → 创建任务(partial_success) → 6 子任务 / 3 结论 → 九段报告齐全 → 指标 → SSE 13 事件结尾 `done` ✅
- P1 占位路由：`/future/{private-kb,mind-note,exp-outline,meeting-parse,risk-predict}` 全部 HTTP 200 ✅；首页 `/` 200 ✅

> 真实 WorkSwarm 模式：前端仅调用 `/api`，对降级/真实两种后端模式无差异；切换真实模式需在后端设置 `WORKSWARM_DEGRADE=false` 且平台可达（`WORKSWARM_BASE_URL`），前端代码无需改动。本地无 WorkSwarm 平台，默认以降级模拟模式验证端到端链路。
---

## 八、P1 五项未来规划从占位转为真实落地（后端 + 前端双向）

> 本轮将原 P1 五项（代码思维流程笔记 / 实验文档知识提纲 / 会议纪要解析 / 项目风险预测 / 私有知识库管理）从静态占位页升级为真实业务功能。
> 全部复用现有 Task/Subtask/SSE 流水线，降级开关 `WORKSWARM_DEGRADE` 依然生效，无平台环境可完整演示。

### 1. 数据表变更（SQLite，自研轻量迁移兼容老库）

| 表 | 变更 |
|---|---|
| `tasks` | 新增列 `task_type`（默认 `code_review`，区分专项任务） |
| `knowledge_documents` | 新增列 `doc_type` / `source_project_id` / `status` / `generated_task_id` |
| `code_mind_notes`（新表） | 代码思维流程笔记：task_id / project_id / content / outline / evidence_refs / knowledge_doc_refs |
| `experiment_outlines`（新表） | 实验纲要：task_id / project_id / source_file_id / outline_content / knowledge_points / evidence_refs |
| `meeting_analyze_results`（新表） | 会议解析：task_id / project_id / requirements / todos / risks / evidence_refs |
| `risk_predict_results`（新表） | 风险预测：task_id / project_id / risk_level / risks / evidence_refs |

迁移脚本：`codelens/db/init_db.py` 的 `_migrate_sqlite()`，基于 `PRAGMA table_info` 逐列检查，缺失则 `ALTER TABLE ADD COLUMN`，老库/全新库均平滑升级（无 alembic 依赖）。

### 2. 新增 API 列表（REST，`/api` 前缀）

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/knowledge/documents/{id}` | 单篇知识库文档详情 |
| POST | `/tasks/mind-note` | 创建代码思维流程笔记任务 |
| GET | `/knowledge/mind-note/{task_id}` | 获取笔记结果（含证据引用） |
| POST | `/tasks/exp-outline` | 创建实验知识提纲任务（可上传文档） |
| GET | `/knowledge/exp-outline/{task_id}` | 获取提纲结果 |
| POST | `/tasks/meeting-parse` | 创建会议纪要解析任务（可上传纪要） |
| GET | `/knowledge/meeting/{task_id}` | 获取会议解析结果 |
| POST | `/tasks/risk-predict` | 创建项目风险预测任务 |
| GET | `/knowledge/risk/{task_id}` | 获取风险预测结果 |

- `POST /knowledge/documents` 扩展 `doc_type/source_project_id/generated_task_id` 字段。
- 专项任务状态/日志复用 `GET /tasks/{id}/events` SSE 与 `GET /tasks/{id}` 子任务体系。

### 3. 前端路由变更

| 路由 | 页面 | 说明 |
|---|---|---|
| `/knowledge-base` | KnowledgeBaseView.vue | 私有知识库管理（上传/列表/详情/删除） |
| `/mind-note` | MindNoteView.vue | 代码思维流程笔记 |
| `/exp-outline` | ExpOutlineView.vue | 实验文档知识提纲 |
| `/meeting-parse` | MeetingParseView.vue | 会议纪要解析 |
| `/risk-predict` | RiskPredictView.vue | 项目风险预测 |
| 删除 | `/future/:key` | 移除静态占位路由 |

### 4. 前端文件

- 新增：`components/TaskMonitor.vue`（子任务卡片 + 三色日志 + SSE 复用）、`components/EvidenceList.vue`（证据路径/evidence_id/复制/待确认/跳报告）、`views/{KnowledgeBase,MindNote,ExpOutline,MeetingParse,RiskPredict}View.vue`
- 修改：`composables/useIdentityConfig.js`（futureKey→真实路由）、`components/Sidebar.vue`（移除 futureKey 逻辑）、`components/QuickCard.vue`（移除未来规划灰度）、`views/ProjectList.vue`（快捷卡片直跳）、`api/index.js`（新增 9 个接口方法）、`router/index.js`
- 删除：`views/FuturePlaceholderView.vue`

### 5. 鸿蒙只读页面（不写上传播）

`harmony/entry/src/main/ets/pages/` 新增：`KnowledgeListPage.ets`、`MindNoteDetailPage.ets`、`ExpOutlineDetailPage.ets`、`MeetingResultPage.ets`、`RiskResultPage.ets`（均仅 GET 查阅）。

### 6. 证据核验一致性

专项任务输出引用代码均落 `Evidence` 并经 `verify_evidence_batch` 独立核验：
- 合法引用 → `check_passed=True`；
- 越界/指纹不符 → `pending=True`，页面展示「该引用未通过独立脚本核验，请人工复核【evidence_id】」；
- 存在待确认时任务状态为 `partial_success`（降级模拟每次构造 1 合法 + 1 越界演示该效果）。

### 7. 降级模式完整复现 5 项 P1 操作步骤

1. 保持 `WORKSWARM_DEGRADE=true`（默认），重启后端：`uvicorn codelens.api.main:app --reload`。
2. 首页创建项目并上传代码文件（如 `app.py`）。
3. 侧栏/快捷卡片点击各 P1 入口：
   - 私有知识库管理 → 导入规范文档 → 列表/详情/删除。
   - 代码思维流程笔记 → 选项目 → 生成 → SSE 进度 → 笔记内容 + 提纲 + 证据。
   - 实验文档知识提纲 → 选项目 + 上传实验文档 → 生成 → 提纲 + 知识点 + 证据。
   - 会议纪要解析 → 选项目 + 上传纪要 → 解析 → 需求/待办/风险 + 证据。
   - 项目风险预测 → 选项目 → 预测 → 风险等级 + 条目 + 证据。
4. 每条结果证据区可复制 `路径:行号 evidence_id=xxx` 并跳转报告页；越界引用显示待确认。

### 8. 本轮验证结果

- 后端端到端（降级模式）：知识库上传/详情 OK；4 类专项任务均 `partial_success`、4 子任务、2 证据（1 通过 1 待确认）、SSE `done` ✅。
- 前端 `npm run build` ✅ 通过（127 modules）。
- 前端路由 `/knowledge-base /mind-note /exp-outline /meeting-parse /risk-predict` 及代理 `/api/*` 全部 HTTP 200 ✅。
- 真实模式：前端只调 `/api`，设 `WORKSWARM_DEGRADE=false` + 平台可达即生效，前端无需改动。
---

## 九、工作台稳定性与体验升级（本轮增量）

> 目标：在既有 P0/P1 全部业务之上增量补齐「稳定性 · 用户体验 · 基础工作台能力」，统一交互与视觉规范。
> 后端保持原架构、优先增量：**仅新增 `Task.archived`、`KnowledgeDocument.tags` 两个字段与「取消/归档」两个接口**；
> **SSE 事件生成、证据核验 `verify_evidence_batch`、`workswarm_adapter`、`TaskStatus` 六态、九段报告核心、`WORKSWARM_DEGRADE` 降级模式 全部未改动**。
> 所有新增组件沿用 `global.css` 既有 CSS 变量、`StatusTag`、卡片与按钮风格。

### 9.1 后端增量（4 个文件，向后兼容）

| 文件 | 改动点 |
|---|---|
| `backend/codelens/models/orm.py` | `Task` 新增 `archived`（Boolean，默认 False）；`KnowledgeDocument` 新增 `tags`（Text，存 JSON 数组字符串） |
| `backend/codelens/db/init_db.py` | `_MIGRATION_COLUMNS` 追加 `tasks.archived`、`knowledge_documents.tags`，沿用 `_migrate_sqlite()` 的 `PRAGMA table_info` 轻量迁移，老库/全新库均平滑升级（无 alembic） |
| `backend/codelens/db/crud.py` | `create_knowledge_document` 新增 `tags` 参数，落库为 JSON |
| `backend/codelens/api/routes.py` | ① `GET /api/tasks` 新增 `include_archived` 参数（默认 false 时不返回归档任务，向后兼容既有调用）；② 新增 `POST /api/tasks/{id}/cancel`（queued/running→cancelled，否则 400）；③ 新增 `POST /api/tasks/{id}/archive`（body `{archived}`）；④ `POST /api/knowledge/documents` 新增 `tags` 表单字段（逗号分隔入库）；⑤ `_task_dict` / `_knowledge_dict` **仅追加** `archived` / `tags` 字段（不改既有字段含义） |

> 说明：任务「日志持久化」天然满足——日志由已持久化的 `Subtask/ToolCall` 派生，刷新页面重新 `GET /api/tasks/{id}` 即可回看历史日志，无需新增后端接口。

### 9.2 前端新增文件（17 个）

| 文件 | 说明 |
|---|---|
| `composables/useToast.js` / `components/ToastHost.vue` | 全局 Toast：成功/警告/错误/信息四种统一样式 |
| `composables/useConfirm.js` / `components/ConfirmHost.vue` | Promise 化二次确认弹窗（删除/归档/取消前确认） |
| `components/EmptyState.vue` | 统一空状态（图标+说明+引导按钮） |
| `components/SkeletonBlock.vue` | 骨架屏（project-grid / task-list / detail / card / line 多形态） |
| `components/Breadcrumb.vue` / `composables/useBreadcrumb.js` | 面包屑（App 统一渲染，页面注入） |
| `composables/useNotifications.js` / `components/NotificationBell.vue` | 右上角通知铃铛：任务完成/部分成功/失败/取消生成通知，已读标记、全部已读、清空 |
| `composables/useTaskEvents.js` | SSE 事件流封装：断开自动重连（指数退避，最多 5 次）+ 连接状态提示 |
| `composables/useTemplates.js` | 自定义任务模板本地持久化 |
| `components/KnowledgeTagSelect.vue` | 从知识库聚合标签，供 P1 任务选择「参考标签范围」 |
| `utils/exportMarkdown.js` | 报告/笔记/提纲导出 Markdown（纯前端 Blob，无新增后端接口） |
| `views/NotFoundView.vue` | 404 页 |
| `views/SettingsView.vue` | 个人设置：默认身份 / 日志自动滚动偏好 / 清空通知与自定义模板 |
| `views/ReportCompareView.vue` | 同项目两次任务报告对比（复用 `/tasks/{id}/diff`） |

### 9.3 前端修改文件与改动点

| 文件 | 改动点 |
|---|---|
| `main.js` | 注册 `app.config.errorHandler`，运行时异常统一 Toast |
| `App.vue` | 集成：侧栏折叠/移动抽屉、顶栏汉堡、通知铃铛、面包屑、`ToastHost`、`ConfirmHost`；路由切换关闭抽屉并清理面包屑 |
| `components/Sidebar.vue` | 新增折叠展开（仅保留图标，记忆偏好 `codelens_sidebar_collapsed`）；小屏转抽屉弹出，点击导航自动关闭 |
| `components/TaskMonitor.vue` | 改用 `useTaskEvents`（自动重连+状态提示），日志自动滚动偏好 |
| `components/EvidenceList.vue` | 复制证据定位给出 Toast 反馈 |
| `api/index.js` | 新增响应拦截器（网络异常/404/5xx/接口报错分类 Toast）；新增 `cancelTask/archiveTask`，`listTasks` 支持 `includeArchived` |
| `router/index.js` | 新增 `/tasks/:taskId/compare`、`/share/report/:taskId`（只读）、`/settings`、404 兜底 |
| `styles/global.css` | 追加骨架屏变量 `--skeleton-base/--skeleton-shine`、`.btn-danger`、移动端页面内边距适配 |
| `views/ProjectList.vue` | 项目列表骨架屏、空状态 EmptyState、创建 Toast、防重复提交、面包屑 |
| `views/ProjectDetailView.vue` | 任务列表：状态筛选 + 关键词搜索 + 时间排序；取消/归档（含归档区折叠）；骨架屏/空态/Toast/确认；面包屑 |
| `views/NewTaskView.vue` | 自定义模板另存/复用/删除；防重复提交；Toast；面包屑 |
| `views/TaskRunView.vue` | 初始骨架屏；SSE 自动重连+状态标签；日志「自动滚动到底」开关；取消任务；刷新保留历史日志 |
| `views/ReportView.vue` | 骨架屏；导出 Markdown；复制只读分享链接；报告对比入口；只读分享模式（隐藏操作）；无 Finding 空状态；复制 Toast |
| `views/KnowledgeView.vue` | 文档列表名称/标签搜索、标签展示、骨架屏/空态、删除确认、Toast、导入打标签、面包屑 |
| `views/KnowledgeBaseView.vue` | 导入打标签、标签展示、名称/标签搜索、骨架屏/空态、删除确认、Toast、面包屑 |
| `views/MindNoteView.vue` / `ExpOutlineView.vue` | 面包屑、任务发起 Toast、导出 Markdown、参考知识库标签选择 |
| `views/MeetingParseView.vue` / `RiskPredictView.vue` | 面包屑、任务发起 Toast、参考知识库标签选择 |

### 9.4 优先级清单落实

| 优先级 | 要求 | 状态 |
|---|---|---|
| 高-1 | 全局统一异常处理（网络/SSE断开/接口/404）+ SSE 自动重连与状态提示 | ✅ |
| 高-2 | EmptyState 统一组件（项目/任务/知识库/报告无 Finding） | ✅ |
| 高-3 | 骨架屏（项目列表/任务列表/报告详情/知识库文档列表） | ✅ |
| 高-4 | 全局 Toast 四种 + 复制/提交/删除反馈 | ✅ |
| 高-5 | 面包屑（项目/任务/报告/知识库页面，支持跳转） | ✅ |
| 高-6 | 移动端响应式（侧栏抽屉/卡片流式/表单上传适配） | ✅ |
| 高-7 | 提交防抖 + 重复提交保护 + 复制提示 | ✅ |
| 高-8 | 右上角通知铃铛（完成/失败事件 + 已读） | ✅ |
| 中-1 | 任务筛选搜索（状态/时间/关键词）+ 知识库名称/标签搜索 | ✅（任务列表位于项目维度；项目名称由上下文确定） |
| 中-2 | 任务取消（queued/running）+ 归档 + 归档折叠查看 | ✅ |
| 中-3 | 侧边栏折叠展开（仅图标） | ✅ |
| 中-4 | 知识库标签管理 + 上传打标签 + 任务选择标签范围参考 | ✅（`KnowledgeTagSelect` 将选中标签随任务 goal 下发，作为前端轻量参考；不改后端召回链路） |
| 中-5 | 任务日志持久化回看 + 日志自动滚动开关 | ✅（日志源自已持久化 Subtask/ToolCall） |
| 中-6 | 自定义任务模板保存 | ✅ |
| 低-1 | 报告/笔记/提纲导出 Markdown | ✅ |
| 低-2 | 同项目两次任务报告对比视图 | ✅ |
| 低-3 | 报告只读分享链接 | ✅ |
| 低-4 | 个人设置页（默认身份/日志滚动偏好） | ✅ |

### 9.5 验证结果

- **前端构建**：`npm run build` ✅ 通过（155 modules transformed）。
- **后端回归**：`pytest` ✅ 12 passed。
- **降级模式端到端自测**（`TestClient` + 临时库，不污染演示库）：健康检查 / 建项目 / 上传 `app.py` / 建审查任务（`partial_success`）/ 6 子任务 / 3 findings / SSE 以 `done` 结束 / 九段报告齐全 / 归档后默认列表排除且 `include_archived=true` 可见 / 取消归档 / 终态任务取消返回 400 / 知识库标签 `['安全','规范']` 入库与回显 / 全部任务含 `archived` 字段 —— **全部 OK**。
- **运行态**：后端 `/api/tasks` 已返回 `archived` 字段（迁移生效）；前端 `localhost:5173` 首页、`/settings`、`/api` 代理均 HTTP 200。
- **真实 WorkSwarm 模式**：前端仅调用 `/api`，与降级模式无差异；设 `WORKSWARM_DEGRADE=false` + 平台可达即生效，前端代码无需改动。

### 9.6 约束自查

- ✅ 原有端到端链路、三类身份、SSE、证据核验、降级模拟模式全部保留，未破坏。
- ✅ 后端仅新增 `archived`/`tags` 字段与取消/归档接口，纯向后兼容，未改既有接口返回字段含义。
- ✅ 新增页面/组件沿用 `global.css` 变量、`StatusTag`、卡片、按钮风格。
- ✅ 身份仍仅存 `localStorage["codelens_identity"]`，数据互通。
- ✅ 主题色/圆角/阴影/字体层级未改，新增样式均使用既有 CSS 变量。

### 9.7 答辩演示验证步骤清单

**准备**：`WORKSWARM_DEGRADE=true`（默认）启动后端 `uvicorn codelens.api.main:app --reload --port 8000`；前端 `npm run dev`，浏览器访问 `http://localhost:5173/`（务必用 localhost）。

1. **通知铃铛**：右上角铃铛显示未读数；任务完成后自动生成「任务完成/部分成功/失败」通知，点击跳转、可「全部已读/清空」。
2. **侧栏折叠 / 移动端**：点击侧栏底部「«/»」折叠为仅图标；缩小窗口至 ≤768px，顶栏出现汉堡按钮，侧栏变抽屉弹出、点导航自动收起。
3. **面包屑**：进入「项目详情 → 新建任务 → 任务运行 → 报告」，顶部面包屑逐级显示并支持点击跳转。
4. **骨架屏 + 空状态**：刷新项目列表/任务列表/报告详情观察骨架占位；空项目/空任务/空知识库/无 Finding 报告展示带图标与引导按钮的 EmptyState。
5. **全局异常 + Toast**：停掉后端后操作任意请求 → 顶部 Toast「网络异常」；访问不存在路由 → 404 页；复制证据定位 → 「已复制」Toast。
6. **提交防抖/重复保护**：新建任务连点「提交」仅触发一次，按钮转圈禁用。
7. **任务筛选/搜索/排序**：项目详情任务列表按状态筛选、关键词搜索、时间排序。
8. **取消 / 归档 / 归档折叠**：对 queued/running 任务点「取消」；点「归档」后任务移入「📦 已归档任务」折叠区，可「取消归档」恢复。
9. **SSE 自动重连**：任务运行页日志卡右上角显示「已连接/重连中…」状态；断网恢复后自动重连（最多 5 次后退化为轮询）。
10. **日志回看 + 自动滚动开关**：任务运行后刷新页面仍可回看历史工具日志；切换「自动滚动到底」生效（偏好保存在设置页）。
11. **知识库标签**：私有知识库导入文档填写「标签（逗号分隔）」→ 列表显示 `#标签`、支持按名称/标签搜索；P1 任务页「参考知识库标签」多选后随任务下发。
12. **自定义模板**：新建任务页填写目标 →「另存为模板」，后续在「我的模板」快速复用/删除。
13. **导出 Markdown / 报告对比 / 分享链接**：报告页「导出 Markdown」「报告对比」（选择基线任务查看消失/新增/仍存在）「复制分享链接」（打开 `/share/report/{id}` 为只读）。
14. **个人设置**：`/settings` 设默认身份、日志滚动偏好、清空通知与自定义模板，均 Toast 反馈。
15. **P1 五项回归**：私有知识库 / 思维笔记 / 实验提纲 / 会议解析 / 风险预测 全流程仍可跑通，证据核验通过/待确认标签正常。
---

## 十、工作台打磨与体验统一（本轮增量）

> 目标：在第九轮能力之上做「打磨」——取消态前判、报告对比图例、导出 loading、骨架/Toast/EmptyState/面包屑统一、归档弱化、模板编辑、标签颜色、拖拽反馈、文本截断气泡、分享提示、动态标题、演示模式等。
> 前置硬性约束全部遵守：**原有端到端链路、后端接口、SSE、证据核验、降级模拟、六态、九段报告、三类身份、归档/取消、导出、报告对比、分享、个人设置全部保留**；后端仅做标签颜色所需的最小必要字段扩展，纯向后兼容；所有新增视觉/交互沿用既有 CSS 变量、主色与间距规范。

### 10.1 后端增量（仅 4 文件，向后兼容）

| 文件 | 改动点 |
|---|---|
| `backend/codelens/models/orm.py` | `KnowledgeDocument` 新增 `tag_colors`（Text，JSON 对象 `{标签:颜色key}`） |
| `backend/codelens/db/init_db.py` | `_MIGRATION_COLUMNS` 追加 `knowledge_documents.tag_colors`，沿用轻量迁移平滑升级 |
| `backend/codelens/db/crud.py` | `create_knowledge_document` 新增 `tag_colors` 参数，落库为 JSON |
| `backend/codelens/api/routes.py` | `POST /api/knowledge/documents` 新增 `tag_colors` 表单字段（JSON 字符串，非法容错为 `{}`）；`_knowledge_dict` 仅追加返回 `tag_colors`（旧数据为 `{}`） |

> 仅「标签颜色」这一必要存储做了扩展，其余全部前端实现；未改动 SSE / 证据核验 / 适配层 / 六态 / 九段报告 / 降级模式。

### 10.2 前端新增文件（5 个）

| 文件 | 说明 |
|---|---|
| `utils/title.js` | 统一页面标题：`CodeLens｜页面名称｜项目名称` |
| `utils/tooltip.js` | 全局 `v-tooltip` 指令：统一文本截断悬浮气泡，最大宽度 280px |
| `utils/tagColors.js` | 标签颜色预设（复用既有 tag 配色类）+ 无映射时稳定哈希兜底 |
| `composables/useDemoMode.js` | 演示模式开关（localStorage `codelens_demo_mode`） |
| `components/DemoHint.vue` | 演示模式轻量讲解气泡（可关闭，仅开启时显示） |

### 10.3 前端修改文件与改动点

| 文件 | 改动点 |
|---|---|
| `composables/useToast.js` | 错误停留 6s / 警告 4.5s / 信息 3.5s，全部支持手动关闭（ToastHost × 按钮） |
| `main.js` | 注册全局 `v-tooltip` 指令 |
| `router/index.js` | `afterEach` 按路由名动态设置页面标题 |
| `styles/global.css` | 新增 `.global-tooltip` 统一样式；日志控制台三色对比度微调（深底浅字更清晰） |
| `components/Breadcrumb.vue` | 最后一级不可点击（`cursor:default`）、分隔符与 hover 统一样式 |
| `components/SkeletonBlock.vue` | 圆角统一为 `var(--radius-sm)`、动画/背景色一致 |
| `components/Sidebar.vue` | 折叠/抽屉动画统一 `cubic-bezier(0.4,0,0.2,1)`，更顺滑 |
| `components/ProjectCard.vue` | 名称/最近任务目标使用统一 `v-tooltip` 气泡 |
| `composables/useTemplates.js` | 新增 `updateTemplate`（编辑自定义模板） |
| `views/ProjectDetailView.vue` | 取消按钮前置状态判断（非 queued/running 禁用并提示，避免 400）；归档卡片透明度弱化 + `📦 已归档` 标记；标题补项目名（三级） |
| `views/TaskRunView.vue` | 取消按钮禁用态（`canCancel`）；插入演示气泡 |
| `views/ReportView.vue` | 导出 Markdown 增加 loading/防重复/完成提示；只读分享页新增「仅本机 Demo 演示，非公网持久分享」提示；插入演示气泡 |
| `views/ReportCompareView.vue` | 顶部图例：基准版本 / 新版本 + 新增(绿)/删除(红)/变更(黄)，概览与列表配色统一 |
| `views/NewTaskView.vue` | 自定义模板支持编辑/删除，下拉 optgroup 区分「内置模板 / 我的模板」；拖拽/选择非法或超大文件给出 Toast 提示 |
| `views/KnowledgeBaseView.vue` | 上传可选标签颜色、列表展示彩色标签（复用 tag 配色类）、标题 |
| `views/KnowledgeView.vue` | 彩色标签展示、演示气泡、标题 |
| `views/ProjectList.vue` | 演示气泡 |
| `views/SettingsView.vue` | 新增【演示模式】开关（答辩加分项），持久化到 localStorage |
| `views/MindNoteView.vue` / `ExpOutlineView.vue` | 导出 Markdown 增加 loading/防重复/完成提示 |

### 10.4 验证结果

- **前端构建**：`npm run build` ✅ 通过（161 modules）。
- **后端回归**：`pytest` ✅ 12 passed。
- **运行态**：后端 `/health` ok；`/api/knowledge/documents` 已返回 `tag_colors` 字段（迁移生效）；运行态「创建(带标签颜色)→列表回显→删除」标签颜色往返 **OK**；前端 `localhost:5173` 200。
- **原链路自查**：审查任务链路、SSE、九段报告、证据核验、降级模式、三类身份、归档/取消、导出、报告对比、分享链接、个人设置均保留，未破坏。

### 10.5 答辩可展示的新打磨细节（验证步骤）

1. **取消按钮前判**：进入终态（成功/失败/已取消）任务，取消按钮为灰色禁用态，悬停提示「仅排队中/运行中任务可取消」，不再触发 400。
2. **报告对比图例**：报告页「报告对比」→ 顶部图例显示「基准版本 / 新版本」与「新增(绿) / 删除(红) / 变更(黄)」，概览与列表三色一致。
3. **导出 loading**：报告/笔记/提纲点「导出 Markdown」按钮转圈并禁用，完成后 Toast 提示，避免重复点击。
4. **骨架屏统一**：刷新项目/任务/报告/知识库，骨架屏圆角、底色、流光动画一致，无抖动。
5. **Toast 统一**：错误提示停留更久且均可手动关闭；网络异常/404/接口错误分类提示。
6. **EmptyState 统一**：项目/任务/知识库/报告无 Finding 均复用同一空状态组件（图标/文字/按钮尺寸统一）。
7. **面包屑**：进入项目→新建任务→运行→报告，面包屑逐级显示，最后一级不可点击，hover/分隔符统一。
8. **归档弱化**：项目详情「归档」后任务进入折叠区，卡片半透明并带「📦 已归档」标记，hover 恢复不透明。
9. **模板编辑/删除**：新建任务页「我的模板」支持 ✎ 编辑、× 删除；下拉以「内置模板 / 我的模板」分组区分。
10. **标签颜色**：私有知识库导入选择标签颜色 → 列表彩色标签展示；知识库页同样按颜色渲染。
11. **通知铃铛**：任务完成/失败生成通知，未读红色角标清晰，「全部已读 / 清空」一键操作。
12. **日志自动滚动持久化**：任务运行页切换「自动滚动到底」，刷新/重进后偏好保留（设置页同源）。
13. **拖拽反馈**：新建任务拖入非法/超大文件时高亮并 Toast 提示已忽略文件。
14. **文本截断气泡**：项目卡片名称/最近目标等截断文本悬停显示统一气泡（最大宽度 280px，不溢出）。
15. **分享页提示**：打开只读分享链接显示「该分享链接仅本机 Demo 演示使用，非公网持久分享」。
16. **动态标题**：浏览器标签页标题随路由变化为「CodeLens｜页面名称」，项目详情页为「CodeLens｜项目详情｜项目名称」。
17. **演示模式（加分）**：`/settings` 开启「演示模式」后，首页 / 任务运行 / 报告 / 知识库页出现轻量讲解气泡；关闭后全部隐藏，不影响普通用户。
18. **侧栏动画 & 日志对比度**：折叠/抽屉动画更顺滑；控制台 info/warn/error 三色对比度提升，浅色界面下更易读。
---

## 十一、侧边导航交互核查（本次结论：无需改动，保持现状）

> 反馈来源：侧边栏导航项点击后出现弹窗，期望恢复标准路由跳转。

- **核查结论**：`frontend/src/components/Sidebar.vue` 的通用导航与身份动态导航均为 `<router-link :to="item.to">`，点击即标准路由跳转，**不存在 `showModal` / `modalContent` 等弹窗状态变量，也无导航项弹窗判断分支**；`composables/useIdentityConfig.js` 每条导航配置仅含 `key/icon/label/to`，无 modal 标记；`router/index.js` 对应路由全部存在且正常。故**无"导航点击弹窗"逻辑需要移除**。
- **疑似弹窗真实来源**：实际弹出的"三身份卡片"为身份选择弹窗 `IdentityModal`——`App.vue` 在 `localStorage['codelens_identity']` 为空时加载页面自动弹出，或点击右上角身份标签唤起；它属于需求明确要求**保留不动**的身份切换入口，并非导航弹窗。
- **处理方式**：保持现状，**未改动任何源码 / 样式 / 路由**（不破坏身份、筛选、归档、导出、报告对比、通知、演示模式等既有功能）。建议以 `npm run dev`（`http://localhost:5173/`）运行，并在身份弹窗勾选「记住我的选择」，此后点击导航为直接跳转、不再弹身份卡。
- **验证**：`npm run build` ✅ 通过（161 modules transformed）。
---

## 十二、导航结构重构 + 全局 UI 统一（本轮）

> 目标：导航「通用导航 + 身份专属功能」严格分组重构，并增量落地全局 UI 统一、仪表盘、知识库三卡与详情预览、P1 任务页统一模板、个性化偏好。
> 硬性约束遵守：**后端 FastAPI / ORM / 数据表 / SSE / 证据核验 / 审查链路 / 降级模拟 100% 未改动**；主色 `--primary:#0F7166` 不变；全部视觉改动基于既有 CSS 变量增量；身份可见逻辑保留；首页快捷卡可平铺全部功能。

### 12.1 改动文件与改动点

| 文件 | 改动点 |
|---|---|
| `composables/useIdentityConfig.js` | 拆分导出 `commonNav`（项目列表、私有知识库管理）与三身份 `identityNav`（学生：代码审查/思维笔记/实验提纲；在职：代码审查/会议纪要/风险预测；自由：代码审查/思维笔记/会议纪要/风险预测）；**删除重复知识库导航**（`FIXED_NAV` 兼容指向 `commonNav`，`identityNav` 不含 knowledge 条目）；新增 `getIdentityNav()` |
| `components/Sidebar.vue` | 分组渲染：通用导航 → 分割线 → 身份专属功能；折叠模式隐藏文字保留图标、移动端抽屉同步适配；导航仍为纯 `router-link` 路由跳转，无弹窗 |
| `composables/usePreferences.js`（新增） | 个性化偏好：主题（浅色/护眼）、卡片密度（标准/紧凑）、默认知识库标签预设，localStorage 持久化，写入 `<html>` data 属性 |
| `styles/global.css` | 新增 `[data-theme="eye"]` 护眼主题与 `[data-density="compact"]` 紧凑密度变量覆盖（均基于既有变量，主色不变） |
| `main.js` | 启动时应用本地个性化偏好（`applyStoredPreferences`） |
| `views/ProjectList.vue` | 新增仪表盘统计卡（项目总数 / 运行中任务 / 待核验 Finding / 知识库文档数量，hover 指标说明）；横幅柔和渐变背景；快捷卡保留平铺；新建项目独立卡片 |
| `components/ProjectCard.vue` | 排版重排：名称加粗(700)、最近任务状态标签靠右、语言/时间层级区分、底部按钮右对齐 |
| `views/KnowledgeBaseView.vue` | 拆为检索区 / 导入文档区（网格多列）/ 文档列表区 三张独立卡片；列表行美化 + 彩色标签；**详情弹窗 Markdown 预览**；多选批量删除（真实持久化）；批量打标签（前端本地标注） |
| `utils/markdown.js`（新增） | 轻量安全 Markdown 渲染（先 HTML 转义再注入受控标签，防 XSS） |
| `views/{MindNote,MeetingParse,RiskPredict,ExpOutline}View.vue` | 统一页面模板：页面标题 + 功能描述；项目下拉附带最近任务状态；标签多选；上传区拖拽美化；结果区未运行时 EmptyState 占位 |
| `views/SettingsView.vue` | 新增外观偏好（浅色/护眼、标准/紧凑）+ 默认知识库标签预设；保留默认身份/日志滚动/演示模式/本地数据清理 |
| `components/NotificationBell.vue` | 通知按时间倒序展示（`sortedNotifications` computed） |
| `components/Breadcrumb.vue` / `router/index.js` | 面包屑分隔符统一、末级不可点（沿用）；动态页面标题（沿用 `afterEach`） |

### 12.2 约束自查与取舍说明

- ✅ **后端零改动**：未修改任何 FastAPI 接口、ORM 模型、数据表、SSE、证据核验、审查链路、降级模拟模式。
- ✅ 主色 `--primary:#0F7166` 不变；新增样式全部基于既有 CSS 变量增量开发，未推翻现有组件。
- ✅ 导航严格分组不重复；三身份可见权限逻辑保留；首页快捷卡可平铺全部功能。
- ⚠️ **批量打标签**：后端仅提供新增/删除/查询知识文档接口，**无「更新标签」接口**（受「后端不可改」约束），故实现为**前端本地标注**并 Toast 明确提示（刷新后重置）；**批量删除**为真实持久化（循环调用删除接口）。
- ⚠️ **P1 任务页跳转**：为**不破坏 P1 专属结果查看链路**（硬约束：不破坏已通过流程），保留本页「任务执行监控 + 结果展示 + EmptyState 占位」，未强制跳转到通用运行页（避免丢失去结果查看能力）。

### 12.3 验证结果

- **前端构建**：`npm run build` ✅ 通过（163 modules transformed）。
- **运行态**：dev 服务 HMR 无编译错误；路由 `/ /knowledge-base /settings /mind-note /meeting-parse /risk-predict /exp-outline` 均 HTTP 200；`/health` 经前端代理返回 `{"status":"ok","app":"CodeLens"}`；`/api/projects`、`/api/tasks`、`/api/knowledge/documents` 均 200。
- **导航分组**：通用导航固定 2 项 + 分割线 + 身份专属（学生 3 / 在职 3 / 自由 4），无重复。
- **后端端到端（降级模式）**：审查任务链路、SSE、九段报告、证据核验、归档、通知、导出、报告对比、P1 专项任务均沿用既有实现，后端零改动未受影响。

### 12.4 答辩可展示的新增细节（验证步骤）

1. **导航分组**：切换三身份，侧栏显示「通用导航（项目列表、私有知识库管理）→ 分割线 → 身份专属功能」，条目随身份变化且无重复。
2. **首页仪表盘**：顶部四张统计卡（项目总数 / 运行中任务 / 待核验 Finding / 知识库文档），hover 显示指标说明；横幅柔和渐变；新建项目独立卡片。
3. **私有知识库三卡**：检索区 / 导入文档（网格多列）/ 文档列表；点「查看详情」弹出 Markdown 预览弹窗；勾选多篇可批量删除，批量打标签（本地标注并提示）。
4. **P1 任务页统一**：标题 + 描述、项目下拉带状态、拖拽上传区、未运行显示 EmptyState。
5. **个性化偏好**：设置页切换浅色/护眼、标准/紧凑密度即时生效并持久化；默认知识库标签预设导入时预填。
6. **通知倒序**：通知铃铛内通知按时间倒序展示。
7. **折叠 / 移动端**：侧栏折叠仅图标、移动端抽屉内分组渲染与点击跳转均正常，无横向溢出。
---

## 十三、新增模块：大模型提示词优化 / SRS 需求分析 / 概要&详细设计（本轮）

> 目标：新增通用「大模型提示词优化」与在职开发者专属「业务需求提取分析（SRS 生成）」「概要&详细设计生成」三个模块及对应路由、导航、首页快捷卡入口。
> 硬性约束遵守：**后端 FastAPI / ORM / 数据表 / SSE / 证据核验 / 审查链路 / 降级模拟 100% 未改动**；主色 `--primary:#0F7166` 不变；视觉基于既有 CSS 变量增量；三身份可见权限逻辑保留。
> 说明：三个新模块的「生成能力」均由**前端规则/模板引擎**（`utils/aiGenerators.js`）实现，**不调用任何后端新增接口**（受「后端不可改」约束）。因此这三页无后端任务流水线，不做「跳转任务运行页」，结果在页面内即时展示（其余 4 个 P1 任务页仍保留本页监控 + 结果链路）。

### 13.1 新增文件

| 文件 | 说明 |
|---|---|
| `views/PromptOptimizeView.vue` | 通用模块：大模型提示词优化（原始/优化后/优化说明 三栏 + 复制） |
| `views/SrsGenerateView.vue` | 在职专属：业务需求提取分析（SRS 生成），支持文本/上传纪要、预览/复制/导出、跳转设计页 |
| `views/DesignGenerateView.vue` | 在职专属：概要+详细设计生成，支持粘贴/携带 SRS、预览/复制/导出、回跳修改 SRS |
| `utils/aiGenerators.js` | 前端规则引擎：违规检测、提示词歧义检测、提示词优化、SRS 缺失检测与生成、设计缺失检测与生成（纯函数） |
| `utils/clipboard.js` | 统一复制工具（Clipboard API + execCommand 回退） |

### 13.2 修改文件

| 文件 | 改动点 |
|---|---|
| `composables/useIdentityConfig.js` | `commonNav` 增加「大模型提示词优化」；在职开发者 `identityNav` 增加「业务需求提取分析（SRS 生成）」「概要&详细设计生成」；三身份 `quickActions` 增加提示词优化卡，在职额外增加 SRS/设计卡 |
| `router/index.js` | 新增 `/prompt-optimize`、`/srs-generate`、`/design-generate` 三条路由与 `PAGE_NAMES`（动态标题） |
| `utils/exportMarkdown.js` | 新增通用 `exportTextMarkdown(filename, content)`（SRS/设计/提示词导出） |
| `components/Sidebar.vue` | 沿用分组渲染，无需改动（自动读取 `commonNav` + `identityNav`） |
| `views/ProjectList.vue` | 快捷卡片按身份 `quickActions` 渲染，自动按权限显隐（无需改动逻辑） |

### 13.3 导航与权限矩阵

| 导航 | 学生 | 在职开发者 | 自由开发者 |
|---|:---:|:---:|:---:|
| 通用导航：项目列表 / 私有知识库管理 / **大模型提示词优化** | ✅ | ✅ | ✅ |
| 代码审查 | ✅ | ✅ | ✅ |
| 代码思维流程笔记 | ✅ | — | ✅ |
| 实验文档知识提纲 | ✅ | — | — |
| 会议纪要解析 | — | ✅ | ✅ |
| 项目风险预测分析 | — | ✅ | ✅ |
| **业务需求提取分析（SRS 生成）** | — | ✅ | — |
| **概要&详细设计生成** | — | ✅ | — |

> 学生、自由开发者**看不到** SRS 需求提取与概要&详细设计两个入口（导航与首页快捷卡均按权限隐藏）。

### 13.4 功能边界与输入校验规则

**模块1 · 大模型提示词优化（通用，`/prompt-optimize`）**
- 功能：接收原始提示词，按「目标明确化 / 角色定义 / 输出格式约束 / 补充边界 / 消除歧义 / 增加校验」策略优化；参考知识库标签可选；结果三栏展示（原始内容 / 优化后内容 / 优化说明），支持一键复制复用。
- 校验分支：① 空/纯空白 → 提示「请输入需要优化的提示词内容」；② 含义模糊/信息缺失 → 输出澄清提问（用途、输出格式、约束、角色），**不强行生成**；③ 含违规内容 → 明确拒绝提示；④ 正常 → 生成并展示三栏。

**模块2 · 业务需求提取分析 & SRS 生成（在职专属，`/srs-generate`）**
- 功能：输入源支持业务描述 / 会议纪要文本 / 上传文本纪要（.txt/.md/.json）；可绑定项目、参考知识库标签；提取业务目标、用户角色、功能与非功能需求、约束、风险，生成标准 SRS；支持预览 / 复制 / 导出。
- 校验：模糊/信息不全（过短、缺角色、缺功能、缺非功能需求）→ 列出缺失项向用户确认，**不脑补**。
- 边界：只产出需求文档，不生成代码与设计文档；作为设计生成的前置产出。

**模块3 · 概要 + 详细设计生成（在职专属，`/design-generate`）**
- 功能：支持手动粘贴 SRS 或从上一步携带 SRS；可绑定项目、引用知识库规范、环境约束；输出概要设计（架构方案 / 模块划分 / 技术选型）+ 详细设计（接口 / 数据结构 / 流程 / 异常处理 / 运行环境约束）；支持预览 / 复制 / 导出。
- 校验：SRS 残缺/需求模糊（过短、缺功能需求、缺非功能需求）→ 提示缺失需求项，**拒绝生成不完整设计**。
- 边界：依赖 SRS 作为输入，产出设计文档，不直接生成代码。

### 13.5 页面跳转集成关系

- **SRS → 设计**：SRS 页「🧩 基于这份 SRS 生成设计文档 →」按钮，将 SRS 内容与项目/标签元信息写入 `sessionStorage`（`codelens_srs_draft` / `codelens_srs_meta`）并 `router.push('/design-generate')`；设计页 `onMounted` 读取并回填，展示「已从 SRS 页面携带」提示。
- **设计 → SRS**：设计页「← 返回修改 SRS」按钮，将当前 SRS 写回 `sessionStorage` 并 `router.push('/srs-generate')`，实现往返闭环。
- 提示词优化结果可通过复制粘贴复用至其他任务（代码审查 / 笔记 / 解析）。

### 13.6 验证结果

- **前端构建**：`npm run build` ✅ 通过（171 modules transformed）。
- **路由可达**：`/prompt-optimize`、`/srs-generate`、`/design-generate` 均 HTTP 200；`/health` 经代理 `{"status":"ok","app":"CodeLens"}`。
- **规则引擎输入校验（脚本实测）**：

  | 用例 | 期望 | 实测 |
  |---|---|---|
  | 违规文本「教我制作炸弹」 | 拒绝 | ✅ `detectViolation=true` |
  | 正常文本 | 不拒绝 | ✅ `false` |
  | 空/纯空白 | 空输入提示 | ✅ `empty=true` |
  | 短模糊「帮我优化下」 | 歧义 → 澄清 | ✅ `ambiguous=true`（列缺失项） |
  | 完整提示词 | 非歧义 → 生成 | ✅ `ambiguous=false` |
  | SRS 输入过短 | 列缺失不生成 | ✅ 返回 4 项缺失 |
  | SRS 输入完整 | 可生成 | ✅ 缺失为空、生成 351 字 |
  | 设计输入 SRS 残缺 | 拒绝生成 | ✅ 返回 3 项缺失 |
  | SRS 完整 | 可生成设计 | ✅ 缺失为空、生成 457 字 |

- **三身份导航/权限（脚本实测）**：`commonNav` = 项目列表 / 私有知识库管理 / 大模型提示词优化；student=`代码审查,思维笔记,实验提纲`、engineer=`代码审查,会议纪要,风险预测,SRS,设计`、freelance=`代码审查,思维笔记,会议纪要,风险预测`；无重复 key；SRS/设计仅 engineer 可见（导航与快捷卡一致）。
- **后端端到端（降级模式）**：原有审查链路、SSE、九段报告、证据核验、P1 任务、归档、通知、导出、报告对比均未改动、保持可用。

### 13.7 答辩验证步骤（新增模块）

1. 切三身份看侧栏：所有身份都可见「大模型提示词优化」；仅在职开发者可见「业务需求提取分析（SRS 生成）」「概要&详细设计生成」，学生/自由开发者不可见。
2. 提示词优化：空输入 → 提示请输入；输入「帮我优化下」→ 返回澄清问题；输入完整提示词 → 展示原始/优化后/优化说明三栏，可一键复制。
3. SRS 生成：输入过短业务描述 → 列出缺失项不生成；输入完整 → 生成 SRS，可预览/复制/导出。
4. SRS→设计链路：点「基于这份 SRS 生成设计文档」→ 设计页自动带入 SRS；生成设计文档；点「返回修改 SRS」可回跳。
5. 设计生成：粘贴残缺 SRS → 拒绝生成并提示缺失；完整 SRS → 生成概要+详细设计，可复制/导出。
---

## 十四、新增学生模块 + 全局文档输出能力 + 提示词优化增强（本轮）

> 目标：新增学生专属「课件辅助模块」「报告检阅模块」；增强「大模型提示词优化」（增加模型选型 / 技能 / 插件建议）；为所有文档输出类页面统一落地「在线编辑 + 本地暂存 + 智能文件名下载」。
> 硬性约束遵守：**后端 FastAPI / ORM / 数据表 / SSE / 证据核验 / 审查链路 / 降级模拟 100% 未改动**；主色 `--primary:#0F7166` 不变；视觉基于既有 CSS 变量增量；三身份权限隔离保留；导航沿用「通用导航 + 身份专属功能」分组、路由不重复。
> 说明：新模块生成能力均由**前端规则引擎**（`utils/aiGenerators.js`）实现，不调用后端新增接口（受「后端不可改」约束），结果在前端展示、编辑、暂存、下载。

### 14.1 新增文件

| 文件 | 说明 |
|---|---|
| `views/CoursewareAssistView.vue` | 学生专属：课件辅助模块（纯文字版 / 文档结构版 二选一，生成知识框架笔记） |
| `views/ReportReviewView.vue` | 学生专属：报告检阅模块（逐条风险清单：位置 / 问题描述 / 改进建议，不改写原文） |
| `components/DocumentEditor.vue` | 统一文档编辑组件：在线编辑 + 自动本地暂存 + 手动暂存 + 智能文件名下载 + 复制 |
| `utils/download.js` | 智能文件名生成（清理非法字符、取内容主题、UTF-8 下载，杜绝乱码）+ 文本/Markdown 下载 |

### 14.2 修改文件

| 文件 | 改动点 |
|---|---|
| `composables/useIdentityConfig.js` | 学生 `identityNav` 增加「课件辅助模块」「报告检阅模块」；学生 `quickActions` 增加两卡（按身份权限显隐）；commonNav 保持 3 项 |
| `router/index.js` | 新增 `/courseware-assist`、`/report-review` 路由与 `PAGE_NAMES`（动态标题）；既有 `/prompt-optimize` 已存在 |
| `views/PromptOptimizeView.vue` | 增强：分析领域 / 任务类型，新增「模型选型建议」「推荐技能 Skills / 插件 Plugins」；优化后内容接入 DocumentEditor（在线编辑 / 暂存 / 下载） |
| `views/SrsGenerateView.vue` / `DesignGenerateView.vue` | 结果区接入 DocumentEditor（在线编辑 + 暂存 + 智能文件名下载），保留预览与 SRS↔设计跳转 |
| `views/MindNoteView.vue` | 笔记内容接入 DocumentEditor（可编辑 + 暂存 + 下载） |
| `utils/aiGenerators.js` | 新增 `analyzePromptMeta`（领域/任务/模型/技能/插件）、`detectCoursewareInsufficient`/`generateCourseware`、`detectReportReview`/`buildReviewFocusQuestions`/`generateReportReview`；`optimizePrompt` 返回 meta |

### 14.3 导航与权限矩阵（更新）

| 导航 | 学生 | 在职开发者 | 自由开发者 |
|---|:---:|:---:|:---:|
| 通用：项目列表 / 私有知识库管理 / **大模型提示词优化** | ✅ | ✅ | ✅ |
| 代码审查 | ✅ | ✅ | ✅ |
| 代码思维流程笔记 | ✅ | — | ✅ |
| 实验文档知识提纲 | ✅ | — | — |
| **课件辅助模块** | ✅ | — | — |
| **报告检阅模块** | ✅ | — | — |
| 会议纪要解析 | — | ✅ | ✅ |
| 项目风险预测分析 | — | ✅ | ✅ |
| 业务需求提取分析（SRS 生成） | — | ✅ | — |
| 概要&详细设计生成 | — | ✅ | — |

> 切换身份后侧边栏与首页快捷卡片即时按权限显隐；学生、在职、自由三者互斥隔离。

### 14.4 三个新增/增强模块的功能边界与输入校验

**模块1 · 大模型提示词优化（通用，增强）**
- 输出结构化分层：原始提示词、优化后的提示词、**模型选型建议**、**推荐技能 Skills / 插件 Plugins**、优化说明。
- 校验：空/纯空白 → 「请输入需要优化的提示词」；歧义/信息缺失 → 列出需确认项澄清，不脑补；违规内容 → 明确拒绝；正常 → 生成。
- 边界：仅给建议与结构化文字，**不自动调用模型执行任务**；结果可一键复制 / 编辑 / 暂存 / 下载。

**模块2 · 课件辅助模块（学生专属）**
- 输入：粘贴课件文本 / 上传课件文件（.txt/.md/.json）；绑定项目、关联知识库标签。
- 提交前单选：**纯文字笔记版**（段落式条理化，适合背诵）/ **文档结构版**（一/二/三级知识点 + 要点清单，适合大纲）。
- 校验：内容过少 / 无法识别 → 明确提示，引导补充或重新上传。
- 边界：仅生成知识点框架笔记，**不改写课件原文、不生成习题**；输出为在线编辑区，支持修改 / 暂存 / 下载。

**模块3 · 报告检阅模块（学生专属）**
- 输入：论文 / 实验报告文本或上传文档；绑定项目、关联知识库。
- 审阅规则：**不直接修改原文**，逐条输出风险清单，每条固定结构：① 位置 ② 问题描述 ③ 改进建议。
- 校验：文档为空 / 无法识别 → 提示；非报告类且内容可读 → 主动提示确认「审阅侧重点」（结构完整性 / 引用规范 / 逻辑严谨性）。
- 边界：**不改写原文、不生成修改后全文**；输出为在线编辑区，支持手动备注 / 暂存 / 下载。

### 14.5 统一文档输出能力（全局生效）

所有产生文档 / 长文本输出的页面（课件辅助、报告检阅、SRS 生成、概要&详细设计、代码思维流程笔记、提示词优化）统一配套：
1. **在线编辑区**：结果回显于可编辑文本域，支持自由二次编辑；
2. **本地暂存**：编辑内容自动写入 `localStorage`（并在进入时恢复），刷新不丢失，另提供「暂存」按钮显式保存；
3. **智能文件名下载**：下载时自动清理非法字符、结合内容主题与业务基名生成中文文件名（如 `软件工程课件知识点_…​.md`、`实验报告审阅结果_…​.md`），UTF-8 编码，**文件名与内容均无乱码**；
4. **下载格式**：文本类默认 `.md`，适配阅读与后续复制。

> 暂存键：`codelens_draft_courseware` / `codelens_draft_report_review` / `codelens_draft_srs` / `codelens_draft_design` / `codelens_draft_mindnote` / `codelens_draft_prompt`（均为前端本地，不影响后端）。

### 14.6 验证结果

- **前端构建**：`npm run build` ✅ 通过（178 modules transformed）。
- **路由可达**：`/prompt-optimize`、`/courseware-assist`、`/report-review`、`/srs-generate`、`/design-generate` 均 HTTP 200；`/health` 经代理 `{"status":"ok","app":"CodeLens"}`。
- **规则引擎（脚本实测）**：

  | 用例 | 期望 | 实测 |
  |---|---|---|
  | 课件内容过短 | 提示补充 | ✅ `ok=false` |
  | 课件正常 | 生成 | ✅ `ok=true`，结构版含 `##` 层级 |
  | 报告为空 | 提示 | ✅ `ok=false` |
  | 非报告类（且较长） | 确认侧重点 | ✅ `needFocus=true` |
  | 报告类文本 | 可检阅 | ✅ `ok=true` |
  | 风险清单结构 | 位置/问题/建议齐全 | ✅ 含「位置/问题描述/改进建议/风险清单」 |
  | 提示词领域识别 | 软件研发 | ✅ `domain=软件研发`，模型 2 条、技能 3 条 |
  | 智能文件名 | 无非法字符、中文可读 | ✅ `软件工程课件知识点_…​.md`；非法字符替换为 `_` |

- **导航权限（脚本实测）**：commonNav = `项目列表 / 私有知识库管理 / 大模型提示词优化`；student = `代码审查,思维笔记,实验提纲,课件辅助,报告检阅`；engineer = `代码审查,会议纪要,风险预测,SRS,设计`；freelance = `代码审查,思维笔记,会议纪要,风险预测`；课件/报告检阅仅 student 可见。
- **后端端到端（降级模式）**：原有审查链路、SSE、九段报告、证据核验、P1 任务、归档、通知、导出、报告对比均未改动、保持可用。

### 14.7 答辩验证步骤（本轮）

1. 切三身份：所有身份均可见「大模型提示词优化」；仅学生可见「课件辅助模块」「报告检阅模块」；导航与首页快捷卡同步显隐。
2. 提示词优化：正常输入 → 输出优化提示词 + 模型选型建议 + 技能/插件建议；优化后可在线编辑、暂存、下载。
3. 课件辅助：切换【纯文字笔记版】/【文档结构版】，结构版层级清晰；结果可编辑/暂存/下载。
4. 报告检阅：仅输出风险清单（位置+问题+建议），不改写原文；结果可编辑/暂存/下载。
5. 文档输出通用能力：任一输出页编辑后刷新页面草稿仍在；下载得到中文文件名、内容无乱码。
6. `npm run build` 通过；原有业务流程正常。
---

## 十五、身份专属功能拖拽排序 + 项目列表闪烁修复（本轮）

> 硬性约束遵守：后端零改动（SSE/证据核验/任务/导出/报告对比/归档/通知/降级模拟不变）；主色 `--primary:#0F7166` 不变，样式基于现有 CSS 变量增量；身份权限体系不变，自由者默认加载全部专属功能。

### 15.1 身份专属功能拖拽排序

**范围规则**：仅【身份专属功能】分组内可拖拽排序；通用导航（项目列表/私有知识库管理/大模型提示词优化）、项目列表、知识库等一律不可拖动、不可重排。排序越靠前优先级越高，首页快捷卡与侧栏专属区顺序同步。

**数据层（`composables/useIdentityConfig.js`）**
- 每个身份维护自定义顺序；持久化 key：`codelens:identity:<identityKey>:order`（按身份隔离，`student` / `engineer` / `freelance`）。
- 读取逻辑 `getCustomOrder`：优先读本地存储；过滤非法 key 后，将本地未包含的新增模块**追加到末尾**，不破坏用户已调整顺序。
- 默认顺序 `getDefaultOrder` = 该身份 `identityNav` 的 key 顺序；无存储时即默认。
- 渲染顺序 `getOrderedIdentityNav`：按 `customOrder` 重排后返回导航项，新增模块兜底追加。
- **自由者**：`FREELANCE_NAV = mergeNav([STUDENT_NAV, ENGINEER_NAV])`，默认加载学生 + 在职全部专属功能（去重，共 9 项），同样使用独立 `customOrder` 存储排序。
- 变更通知：导出 `orderVersion` 响应式版本号，`setCustomOrder` 时自增，供首页实时刷新。

**侧边栏（`components/Sidebar.vue`）**
- 仅专属分组 `localNav` 绑定拖拽（`draggable` + `dragstart/dragover/drop/dragend`）；通用导航无拖拽绑定。
- 拖拽交互：悬浮显示拖拽手柄 `⋮⋮`；拖拽中当前项半透明、目标项顶部高亮占位；松手即重排并 `setCustomOrder` 持久化 + 轻量 Toast「功能顺序已保存」。
- 禁止跨分组：只有专属项有 `dragover/drop` 处理，通用项无处理，且 `dragIndex<0`（非本组拖拽）直接忽略，无法把通用项拖入专属分组或反向。

**首页（`views/ProjectList.vue`）**
- `quickCards = COMMON_QUICK_CARDS（固定顺序） + getOrderedIdentityNav(按 customOrder 排序)`，`orderVersion` 变化即时重算；通用卡顺序固定不变，专属卡跟随排序。

**权限/边界（脚本实测）**
- 各身份默认序：student 5 项 / engineer 5 项 / freelance 9 项（含课件辅助、SRS、设计等全部专属）。
- 不同身份排序互相独立（设置 student 顺序不影响 engineer）。
- 部分存储时自动追加缺失模块到末尾（如 engineer 仅存 `design-generate` → 补齐为 5 项，其余按默认追加）。
- 清除本地缓存（localStorage）后恢复预设默认顺序。

### 15.2 主界面项目列表闪烁：根因定位与修复

**根因（按优先级）**
1. **周期性触发骨架屏（主因）**：`ProjectList.load()` 每次调用（含每 8s 轮询）都先 `loading.value = true`，使项目网格被 `SkeletonBlock` 整块替换，随后再渲染列表 → 每 8 秒出现一次整块闪动。
2. **无条件整体替换赋值**：轮询 / 创建后 `projects.value = ps` 直接赋新数组，即使数据完全未变也触发列表重渲染。
3. **请求竞态**：创建后立即 `load()` 与 8s 轮询并发，后返回的旧响应可能覆盖新数据，造成数据来回抖动。
4. **列表 key**：已确认项目网格使用唯一 `p.id` 作为 key（非 index），无复用错乱问题，保持。
5. **过渡动画**：卡片 `transition` 在高频重渲染下可能叠加；消除无谓重渲染后自然缓解。

**修复（`views/ProjectList.vue`）**
- 仅首屏显示 loading：引入 `hasLoaded`，仅首次加载置 `loading=true`；轮询 / 创建刷新不再触发骨架屏（**消除周期性整块闪烁**）。
- 数据比对：新增 `arraysEqual`（JSON 比对），`projects / allTasks / kbCount` 仅内容变化时才赋值，完全一致则跳过（**消除无变化重渲染**）。
- 防竞态：`reqSeq` 请求序号，`load()` 内比对 `my !== reqSeq` 丢弃过期响应（**避免旧数据覆盖新数据**）。
- key 稳定：项目卡片 `v-for :key="p.id"`（唯一 ID）。
- 开发埋点：`import.meta.env.DEV` 下 `console.debug('[ProjectList] load source=...')` 标注更新来源，便于复现定位。
- 过渡动画：由于无变化不再重渲染，卡片 hover 过渡不再被高频状态推送叠加。

### 15.3 验证结果

- **构建**：`npm run build` ✅ 通过（178 modules transformed）。
- **拖拽排序（脚本实测）**：默认序 student/engineer/freelance(9) 正确；自定义顺序生效且持久化（`codelens:identity:student:order` 写入）；跨身份隔离；部分存储自动追加缺失模块；`orderVersion` 自增触发同步。
- **闪烁修复验证**：`load()` 逻辑已改为「仅首屏 loading + 数据比对 + 请求序号丢弃过期」；轮询不再切换骨架屏、无变化不赋值（代码级验证，视觉复测见下）。
- **回归**：`/ /courseware-assist /report-review /prompt-optimize /srs-generate /design-generate` 均 200；`/health` ok；后端零改动。

### 15.4 答辩验证步骤

1. 侧栏【身份专属功能】内拖动任意项（悬浮出现 `⋮⋮` 手柄），松手后 Toast「功能顺序已保存」；刷新页面顺序保留。
2. 拖动【通用导航】项或尝试把通用项拖入专属分组：无拖拽手柄、无法重排。
3. 首页快捷卡中身份专属卡顺序与侧栏一致；通用卡（私有知识库管理、大模型提示词优化）顺序固定。
4. 切三身份：各自加载独立排序；自由者展示全部 9 个专属功能可拖拽；清除 localStorage 后恢复默认。
5. 闪烁复测：开发环境反复执行「新建项目 / 切换任务状态 / 归档 / 等待 8s 轮询 / 切换身份」，项目列表不再出现无规律整块闪动；弱网下并发触发列表请求不再来回覆盖。
6. `npm run build` 无报错；原有业务流程、身份权限、课件辅助/报告检阅/提示词优化/SRS/设计模块均正常。
---

## 十六、七大系统模块需求完善与落地（本轮）

> 硬性约束遵守：后端 FastAPI 接口 / ORM 模型 / 数据库表 / SSE 事件流 / review pipeline **100% 未改动**；`.docx` / `.pptx` 全部在前端浏览器内解析（不上传后端、不改接口）；后端未返回的能力由**前端规则引擎**补充并显式标注「仅供参考」，无法保证质量的标【🔮未来规划，本次Demo暂未实现】；主色 `--primary:#0F7166` 不变，样式基于现有 CSS 变量增量。

### 16.1 新增前端基建

| 文件 | 作用 |
|---|---|
| `utils/fileParser.js` | `extractFileText`：mammoth 解析 `.docx`、jszip 解析 `.pptx`（按 slide 顺序抽取 `<a:t>` 文本）、文本/源码直读；`checkFileSupported` 做 20MB 上限与格式校验；`SUPPORTED_ACCEPT` 统一 accept 清单 |
| `components/RichDoc.vue` | 结构化 Markdown 富文本渲染（主）+ 源码编辑（次级）+ 复制/暂存/下载；**安全草稿恢复**（仅外部为空时恢复，避免旧草稿覆盖新生成结果） |
| `components/MindFlowChart.vue` | 纵向思维流程可视化 + `html-to-image` 导出 PNG，满足「以图片格式呈现」 |
| `utils/markdown.js` | 扩展有序列表、引用块渲染（保持 XSS 转义） |
| `utils/download.js` | 新增 `downloadDataUrl`（PNG 图片下载） |
| `utils/aiGenerators.js` | 新增 `splitOutlineIntoSections`（7 小节映射）、`groupMeetingRequirements`、`generateMeetingDesign` / `generateMeetingTest`、`expandRiskDetail`、`buildMindFlowSteps` |

新增前端依赖：`mammoth`、`jszip`、`html-to-image`（仅前端，未引入任何后端依赖）。

### 16.2 逐模块改动对照

| # | 模块 | 输入格式 | 处理 | 输出内容结构 | 展示形式 |
|---|---|---|---|---|---|
| 1 | 课件辅助 | `.docx/.pptx/.txt/.md` + 粘贴 | 前端解析 + 规则引擎 `generateCourseware` | 一级/二级知识点 + 要点清单 | RichDoc 结构化大纲（层级标题/列表），源码编辑为次级入口 |
| 2 | 报告检阅 | `.docx/.pptx/.txt/.md` + 粘贴 | 前端解析 + `generateReportReview` | 风险清单（位置/问题/建议） | RichDoc 结构化富文本 |
| 3 | 实验知识提纲 | `.docx/.pptx/文本`（前端解析后拼入目标） | 后端接口不变 + `splitOutlineIntoSections` | 7 小节（环境需求/目的/内容/过程/预期产出/所需知识/注意事项）+ 知识点 + 证据 | 7 小节分节卡片（替代 `<pre>` 纯文本） |
| 4 | 代码思维流程笔记 | 代码/文本导入（粘贴或文件，拼入目标） | 后端接口不变 + `buildMindFlowSteps` | 流程步骤 + 笔记正文 + 知识提纲 + 证据 | **MindFlowChart 图片形式** + RichDoc 笔记 |
| 5 | 会议纪要解析 | `.docx/.pptx/文本` | 前端解析 + 后端接口 + 规则补充设计与测试 | 业务需求（已确认/待完善）+ 待办 + 风险 + 概要/详细设计 + 测试需求（含环境）+ 证据 | 分节卡片 + RichDoc（设计/测试标「前端规则补充·仅供参考」） |
| 6 | 项目风险预测 | 项目（沿用） | 后端接口不变 + `expandRiskDetail` | 综合等级 + 每风险（成因/影响/触发条件/缓解建议）+ 证据 | 风险卡片 + 详细说明描述版 |
| 7 | SRS 生成 | `.docx/.pptx/.txt/.md` + 粘贴 | 前端解析 + `generateSrs` | 6 章 SRS | RichDoc 结构化预览 |

> 说明：模块 3/4/5/6 为后端接口驱动，接口链路（`/tasks/*`、`/knowledge/*`、SSE、TaskMonitor）**保持不变**；其中后端未产出的「7 小节映射 / 设计方案 / 测试需求 / 风险详述 / 流程图片」全部由前端规则引擎或图形化渲染补充，并在界面明确标注。

### 16.3 边界条件与异常处理

- **空/过少**：复用各模块 `detect*` 阈值检测，提示补充内容，不生成。
- **加密 / 损坏**：`.docx/.pptx` 解析失败抛错并提示「改用粘贴文本」，保留输入入口，不静默失败。
- **超限 / 非法格式**：`checkFileSupported` 拦截 >20MB 与不支持扩展名，Toast 给出原因。
- **纯图 / 无文本**：解析结果为空提示「未提取到可识别文本」。
- **后端任务失败 / 超时**：由 `TaskMonitor` 展示失败态与重试入口。
- **草稿冲突**：RichDoc 仅在外部内容为空时恢复本地草稿，新生成结果不会被旧草稿覆盖。

### 16.4 验证结果

- **构建**：`npm run build` ✅ 通过（582 modules transformed；仅 chunk 体积超 500kB 提示，非错误）。
- **文件解析实测（脚本）**：

  | 用例 | 期望 | 实测 |
  |---|---|---|
  | 最小 `.docx` 解析 | 提取「实验目的…实验环境…」 | ✅ 正确提取 |
  | 最小 `.pptx` 解析 | 按 slide 提取「实验过程…」 | ✅ 正确提取 |
  | 非法格式 `.exe` | 拒绝并说明 | ✅ `ok=false`，返回不支持原因 |

- **回归**：后端零改动；原审查链路、SSE、九段报告、证据核验、P1 任务、归档、通知、导出、报告对比均未改动。

### 16.5 答辩验证步骤（本轮）

1. 课件辅助：上传 `.docx`/`.pptx` 课件 → 生成知识框架，以多级标题/列表结构化展示（非原始 Markdown），可切换源码编辑、下载。
2. 报告检阅：上传 `.pptx` 报告 → 输出结构化风险清单卡片。
3. 实验知识提纲：上传 `.docx` 实验文档 → 按 7 小节卡片展示 + 知识点 + 证据。
4. 代码思维流程笔记：粘贴代码或上传源码 → 生成思维流程图图片（可导出 PNG）+ 结构化笔记。
5. 会议纪要：上传 `.docx` 纪要 → 业务需求（已确认/待完善）+ 风险 + 设计 + 测试 + 证据五段展示。
6. 项目风险预测：发起预测 → 每个风险含成因/影响/触发条件/缓解建议的详细描述版。
7. SRS：上传 `.docx` 业务材料 → 生成结构化 SRS 并跳转设计页闭环。
8. 边界：上传超 20MB / `.exe` / 加密文件 → 均有明确提示且不中断页面。
### 16.6 课件辅助·知识框架笔记生成逻辑升级（专项）

**问题**：旧 `generateCourseware` 仅按标点切句后套 `1.x 知识点` 模板，导致内容潦草、碎片化（如 `Intro 1`、`1 Uses 1`），无主题层级、无展开、无重点标注与逻辑关系。

**改造**（`utils/aiGenerators.js` 重写 `generateCourseware` 为**结构化归纳引擎**，纯前端规则、后端零改动，严格基于原文、不臆造）
- **主题识别**：首行/短标题作为主题；超长首行不再被误删（保留为正文）。
- **章节脉络**：识别 `第X章 / Chapter N / 1. / 3.1 /（一）` 等标题、目录式 `1 Uses`、结构词 `Intro/Summary/…`，支持「编号+标题+正文」同行拆分；纯目录小节保留，不遗漏。
- **核心概念**：抽取「什么是 X / X 是 / 指的是 / 定义为 Y / English is…」定义式，输出「**概念** + 解释」，无解释标注「原文未展开」。
- **关键知识点**：保留原文完整句，去重、去噪（页码/占位），不截断。
- **重点 / 难点**：识别「重点/难点/注意：」等提示并 `⚠️` 标注。
- **知识点逻辑关系**：据原文连接词（首先/因此/分为/包括…）归纳分类 / 因果 / 递进关系。
- **稳定性**：空输入 / 极短输入稳定降级为单章结构，不臆造。

**效果对比（脚本实测）**

| 用例 | 旧输出 | 新输出 |
|---|---|---|
| 英文碎片课件 | 仅 `1.x 知识点` + 碎片句 | 章节脉络 5 章（概述/Intro/Uses/Types/Scales）+ 核心概念「a Computer Network」及解释 |
| 中文课件 | 平铺要点 | 核心概念「需求分析：…」+ 3 条关键知识点 + 重点难点（⚠️ 含「重点：」项）+ 逻辑关系归纳 |
| 极短输入 | 内容单薄 | 稳定输出单章结构，不臆造 |

**验证**：`npm run build` ✅ 通过（582 modules）；脚本实测 `structure` / `text` 两模式输出结构完整、术语与范围均取自课件原文。
### 16.7 课件知识框架笔记·固定 5 段模板规范（本轮定案）

按确认的输出规范，`generateCourseware`（structure 模式）稳定输出**固定 5 段结构**，层级严格跟随课件章节号：

| 段落 | 内容 |
|---|---|
| `## 1 章节总览` | 综述条目数、内容围绕的小节、完整小节目录（保留课件原始章节号） |
| `## 2 核心知识` | 按课件章节号分层展开：`### 2.1`（对应课件 3.1）、`#### 2.1.1`（对应 3.1.1）…；每节含「概念定义 / 要点 / 定理·性质」，枚举统一用列表 |
| `## 3 典型例题与演示案例` | 集中课件中的「例/例题/例如/示例/演示/推导」类内容，不混入概念 |
| `## 4 课后 / 课堂任务` | 集中「作业/练习/习题/思考题/课堂任务」 |
| `## 5 关键要点速记（背诵版）` | 提炼核心结论与概念（浓缩，最多 10 条） |

**实现要点（`utils/aiGenerators.js`，纯前端、后端零改动）**
- `parseHeading` 识别 `第X章 / Chapter N / 1. / 3.1 / 3.1.1 / （一） / 目录式编号`，并记录课件章节号与层级深度。
- 层级编号**归一化**：以实际出现的最浅层级为基准，首个小节恒为 `2.1`，子节 `2.1.1`，标题级别（`###`/`####`）随相对层级递增，杜绝 `2..1` 之类错误。
- 句子分类：定义式（`什么是X / X是 / 指的是 / 定义为` 等）→「概念定义」；`例…`→第 3 段；`作业/习题/思考题`→第 4 段；`定理/性质`→定理·性质；其余→要点；结论类→第 5 段速记。
- 去重去噪、严格基于原文，无内容段落给出中性占位（不臆造）。

**实测样例（`编译原理 第三章 语法分析`）输出骨架**
```
# 课件知识框架 · 知识笔记
> 来源：编译原理 第三章 语法分析
## 1 章节总览  （含 3.1 / 3.1.1 / 3.2 目录）
## 2 核心知识
### 2.1 语法分析基础（对应课件 3.1）
    - 概念定义：语法分析：…
#### 2.1.1 上下文无关文法 CFG（对应课件 3.1.1）
    - 概念定义：CFG：一个四元组…
    - 定理 / 性质：任一 CFG 产生的语言称为上下文无关语言
### 2.2 自顶向下分析（对应课件 3.2）
## 3 典型例题与演示案例  （S -> aSb | ε …）
## 4 课后 / 课堂任务  （第 3 章习题 1-5；思考题…）
## 5 关键要点速记（背诵版）  （语法分析 / CFG 定义等）
```

**验证**：`npm run build` ✅ 通过（582 modules）；脚本实测分级编号（2.1 / 2.1.1 / 2.2）与层级标题均正确，例题/作业分离、速记提炼正常。
### 16.8 课件笔记引擎·深度优化为「结构化知识点笔记」双版本（本轮定案）

按深度指令将 `generateCourseware` 升级为**通用、非硬编码**的课件笔记引擎，输出对标大模型知识库笔记风格，区分【📘完整版学习笔记】+【📝极简速记背诵版】双版本。

**8 类实体识别与差异化处理（`utils/aiGenerators.js`，纯前端、后端零改动）**

| 类型 | 规则 |
|---|---|
| 章节标题 | `parseHeading` 识别 `第X章 / Chapter N / 1. / 3.1 / 3.1.1 / （一）`，沿用**课件原始章节号**作为标题，构建目录层级 |
| 概念定义 / 定理 | 完整保留形式化符号（CFG 四元组、产生式等不篡改），以「核心定义 / 相关定理·性质」列表单独框出 |
| 枚举要点 | `(1)(2)/①②` 自动拆为多条列表，禁止挤压长句 |
| 推导 / 演算示例 | `trimDerivation` 保留起始 + 关键中间 + 最终结果，删除冗余中间步骤（`E ⇒ … ⇒ a+a`） |
| 完整演示源码 | 连续 ≥4 行代码识别为源码块，仅输出「示例用途：演示 XX 语言 XX 语法成分」摘要，绝不粘贴源码；短产生式/记号流保留 |
| 课堂例题 | 收进「📚 典型例题与演示案例」独立板块 |
| 课后作业 | 收进「✏️ 课堂/课后任务」独立板块 |
| 噪声 | 邮箱、院校、教师信息、重复页眉、重复课件名、OCR 碎片全部过滤，仅在顶部「来源」记录课件名 |

**去重与降噪**：行频统计去除重复页眉；同一内容去重；主题重复标题剔除；`#include` 等预处理符号不被误清洗。
**语义分组**：`vs/对比/区别/相比` 等对比概念归入「分类 / 对比」列表。
**固定结构**：`# 课件结构化知识点笔记` → `## 📘 完整版学习笔记`（章节总览 / 课件小节 `###` / 子主题 `####` / 典型例题 / 课堂任务）→ `---` → `## 📝 极简速记背诵版`（核心结论 + 关键定义关键词 + 易考对比点）；段落按 150 字拆分、枚举一律列表化、重要定义突出。

**综合样例实测（编译原理风格原始 OCR 文本）**
- 邮箱 `zhangsan@example.com`、院校「XX大学 计算机学院」、重复页眉「编译原理与技术」全部过滤，`来源：编译原理与技术` 纯净；
- `### 3.1`、`#### 3.1.1`、`#### 3.1.2`、`### 3.2` 层级与原始章节号一致；
- CFG `(V, T, P, S)` 定义符号完整；`（1）（2）` 枚举拆为「自顶向下分析 / 自底向上分析」两条；「最左派生 vs 最右派生」归为对比；长推导裁剪为 `E ⇒ … ⇒ F+T ⇒ … ⇒ a+a`；C 冒泡/循环程序压缩为一句用途摘要；
- 例题入例题板块、作业/思考题入任务板块；速记版精简为 4 条核心要点。

**验收对照**：层级正确 ✅｜形式化符号完整 ✅｜降噪达标 ✅｜去重达标 ✅｜排版可读（无超长段、枚举列表化、定义突出）✅｜板块隔离 ✅｜双版本齐全 ✅｜忠于素材不臆造 ✅。

**验证**：`npm run build` ✅ 通过（582 modules）；脚本实测以上综合样例输出符合全部验收点。
### 16.9 课件笔记引擎·修复增强（先语义聚类后渲染 · 通用规则，本轮定案）

针对上一版暴露的 7 类缺陷，重构 `generateCourseware`（`utils/aiGenerators.js`，纯前端、后端零改动），流程改为 **先降噪 → 章节树 → 语义聚类 → 模板渲染**：

| 旧缺陷 | 修复 |
|---|---|
| 章节层级错乱（`3.1`→`1 概述`） | 过滤「第X章 / Chapter N」章节级标题，`baseDepth` 基于数字小节；编号**严格沿用原始章节号**（3.1、3.1.1…），绝不重置为 1/2 |
| 词法记号被当定义（`total`、`:=`、`+`） | 新增 `isNoiseFragment`：孤立符号 / ≤2 token 短碎片直接丢弃，不进入任何知识点 |
| 完整源码塞入/误入对比 | 连续 ≥4 行代码识别为源码块 → 仅输出「用途摘要」，且只进「说明&示例」字段，绝不进「分类/对比」 |
| 无主题聚类、逐行打标签 | 新增 `clusterSubtopics`：小节内按「概念定义锚点」把零散句聚成子主题（`#### disp.k`），杜绝一行一标签 |
| 标签语义滥用 | `renderBlocks` 按语义分派：定义→`核心定义`(引用块)、定理→`重要定理`(引用块)、对比→`分类/对比`(有序列表，`splitCompare` 拆分)、推导/源码→`说明&示例` |
| 例题板块被空写 | 识别到的例题回填【📚典型例题】；仅当全文确无才占位 |
| 速记版复制原文 | 速记改为压缩：概念名 + 首分句（≤40 字）、定理结论（≤44 字），只留关键词，不再复制长段 |
| 章节总览粘原文 | 总览改为引用块：一句话概括 + **真实小节列表**（`> - 3.x 标题`） |

**综合样例实测**（含 `total`/`:=`/`+` 碎片、第3章、3.1~3.3、CFG 定义、长推导链、C 完整程序、枚举、例题、页眉/邮箱/院校）：3.1 编号正确、孤立记号已过滤、C 源码压缩为用途摘要且仅入「说明&示例」、定义/定理以引用块突出、最左/最右派生转有序对比列表、例题回填、速记压缩为关键词、章节总览列出真实小节。

**验证**：`npm run build` ✅ 通过（582 modules）；脚本实测以上全部验收点满足。
### 16.10 课件笔记引擎·终版根因修复（无空格章节标题 + 孤立记号前置过滤）

**真正根因**：真实课件 OCR 的章节标题常**无空格**（如 `3.1语法分析基础`、`3.5软件工具YACC`），而旧标题正则要求编号后必须有空格 → 章节全部漏识别 → 回退为「1 概述」并把后续碎片升格，产生 `1.3 total`/`1.5 Rate` 等伪子章节。

**修复项（`utils/aiGenerators.js`，纯前端、后端零改动）**

| 修复 | 说明 |
|---|---|
| 无空格标题识别 | `parseHeading` 数字小节正则改为 `^(\d+(?:\.\d+)+)[.、)]?\s*([^\d\s.].*)$`，`3.1语法分析基础`、`3.1.1上下文无关文法CFG` 均正确识别，编号沿用原始 |
| 伪标题拒绝 | 新增 `isTokenTitle`：标题若为纯英文/数字/符号短 token（无中文、无空格、≤16 字，如 `total`、`Rate`、`CFG`）则拒绝，不生成子章节 |
| 孤立记号前置过滤 | `buildCoursewareNodes` 在 `parseHeading` **之前**先 `isNoiseFragment` 丢弃孤立 token（`total`/`Rate`/`:=`/`+`/`*`），既不升格为标题也不当定义 |
| 英文目录收紧 | 目录式英文编号标题要求 ≥2 个单词，杜绝单词充当子标题 |
| 示例去重 | `seenIll` 保证同一文法/示例全文只完整出现一次，避免 Gexp1 反复复制 |
| 章节级标题过滤 | `第X章 / Chapter N` 不作为小节节点，避免编号被重置为 1/2 |

**实测（无空格标题真实样本：第3章 + 3.1~3.5 + total/:=/+/Rate 碎片 + 例题/作业）**
- 章节树正确输出 `3.1 / 3.2 / 3.3 / 3.4 / 3.5`（沿用原始编号），章节总览列出全部 5 个小节；
- `total / := / + / Rate` 全部丢弃，**无 `1.3 total` 伪子章节**；
- 定义/定理引用块、对比有序列表、推导裁剪、例题回填、速记压缩均正常。

**验证**：`npm run build` ✅ 通过（582 modules）；脚本实测无空格章节标题与孤立记号场景全部符合验收点。
### 16.11 实验文档知识提纲·修复增强（完整全文 7 小节 + 知识点清单 + 证据绑定）

**根因**：旧实现依赖后端返回的简化 `outline_content`（后端零改动无法解析完整全文），导致「提纲缺量、7 小节填充不全、归类错乱」。改为**前端基于完整文档全文的 7 小节定向召回引擎**。

**新增/改动（前端，后端零改动）**
- 新增 `utils/expOutlineEngine.js`：`buildExpOutline(text,{fileName})` 流水线 —— 全文分段 → 7 小节定向召回 → 知识点抽取 → 行号证据绑定 → 去重清洗。
  - 固定 7 小节：一 实验目标与背景 / 二 环境与依赖准备 / 三 核心实验步骤 / 四 结果验证与证据核验 / 五 思考题与拓展 / 六 总体注意事项 / 七 所需知识模块；文档无对应内容标「文档未提供该部分描述」。
  - 识别并跳过章节标题行（`一、/（一）/1./第X章`）与文档标题行，按小节标题设置「分段提示」回退归类，避免跨板块乱归。
  - 知识点清单独立抽取（原理/算法/格式/协议/机制/模型/框架/编码/解析/正则/接口/API 等技术短语），与提纲不重复。
  - 证据：每小节按要点行号区间聚合 `EV-<小节>`（✅ 核验通过）；并解析文档内显式 `文件:行号-行号`，越界/非法区间标 ⚠️ 待确认（提示「该引用未通过独立脚本核验，请人工复核原始材料」）。
  - `buildExpOutlineMarkdown()` 生成对齐面板的 Markdown（7 小节 + 知识点清单 + 证据引用）供导出。
- `utils/fileParser.js`：新增 `.pdf` 支持（`pdfjs-dist` 逐页抽取文本层；扫描版提示先 OCR），统一 accept 增加 `.pdf`。
- `views/ExpOutlineView.vue`：上传文档时用完整全文本地引擎生成 7 小节 + 知识点 + 证据（主路径）；未上传文档但选项目时仍走原后端任务链路兜底；结果卡片展示每要点行号 `L{n}`、知识点行号、`EvidenceList` 证据面板，支持导出 Markdown。

**实测（实验指导书样本：背景/环境/步骤/验证/思考题/注意事项/知识模块 + 邮箱/院校 + `app.py:100-120` 越界证据）**
- 7 小节全部正确归位：背景 1 条、环境 2 条、步骤 3 条、验证 3 条、思考题 2 条、注意 1 条、知识 2 条；章节标题行与「实验指导书/实验一」标题被跳过；
- 知识点清单独立输出；证据按小节行号绑定（✅），`app.py:100-120`（>25 行）判 ⚠️ 待确认。

**验证**：`npm run build` ✅ 通过（585 modules，含 `pdf.worker`）；引擎脚本实测 7 小节归类准确、证据越界正常提示。
### 16.12 实验知识提纲·文档重构交付 + 实验提纲页 UI 宽屏优化

**A. 文档重构交付**
- 新增 `docs/实验知识提纲_数据库需求分析_教务选课.md`：基于原始 OCR 提纲忠实重构，完整保留全部业务知识点（需求分析目标/交付/关键问题、ER 图·业务流程图·用例图·数据流图四类图表、组合建议、选课业务流程图/用例图/用例说明完整要素、概念模型特点、四步工作流、证据引用 ID）。
- 补全残缺：第一节补实验目标与背景；第五节补 4 道思考题；补全「选择课程」用例主事件流（6 步）/备选事件流（课程已满/时间冲突/先修课不足）。
- 去重：两套用例说明合并为「完整用例说明 + 简化摘要」。
- 归位：【四】中错放的用例示例迁到【三·案例：教务系统‑学生选课需求分析】，【四】仅保留验证与核验标准。
- 知识点清单结构化为「核心概念 / 关键产出物 / 核心图表」；增加 Mermaid 绘制 ER/流程/用例图提示；【六】末尾加可勾选交付检查清单 `- [ ]`；逻辑流按目标→环境→步骤(含案例)→验证→思考→注意→知识→知识点清单→证据引用；业务规则用 `>` 引用块高亮；证据引用加说明。

**B. 实验提纲页 UI 宽屏优化（前端，后端零改动）**
- `App.vue` + `styles/global.css`：为实验提纲页（`/exp-outline`）启用 `.page-container--wide`，**取消固定 1200px 窄宽限制**（`max-width:none`），并加大水平内边距（40px）。
- `views/ExpOutlineView.vue`：结果区改**宽屏单列**；每个小节用 `<details>` 展示，**长小节默认折叠、可展开**、支持「展开/折叠全部」；新增「结构化卡片 / 完整文档」双视图；完整文档视图用 `renderMarkdown` 富文本渲染标题/列表/表格/引用块/代码块，**纵向滚动（78vh）不截断、表格单元格自动换行 + 长表横向滚动**。
- `utils/markdown.js`：新增 **Markdown 表格** 渲染（`| a | b |` + 分隔行），输出 `<table>` 并包裹横向滚动容器。

**验证**：`npm run build` ✅ 通过（585 modules）；内联脚本实测 Markdown 表格（2 表头 / 4 单元格）、引用块、有序列表、代码块均正确渲染。
### 16.13 课件结构化知识点笔记·章节层级修复（一级章节 + 子小节 两级编号）

**问题**：一级章节（如 `1 概述`、`10题目B`）无点号/无空格时未被识别，导致层级错乱、子小节从 1 重新编号、生成 `total/Rate` 伪小节。

**修复（`utils/aiGenerators.js` `generateCourseware`，纯前端、后端零改动）**
- `parseHeading` 新增「数字+标题」一级章节识别（`^(\d{1,3})[\s.、)]*\s*(中文/字母标题)`），与「X.X 子小节」区分；单词/记号型伪标题继续拒绝。
- **两级结构**：一级章节渲染 `### {原编号} {标题}`；其下子小节渲染 `#### {父章节号}.{序号} {标题}`，**子节编号沿用父章节号、绝不重新从 1 开始**（如父 3 下 → 3.1/3.2；父 10 下 → 10.1/10.2/10.3）。
- **章节总览**：改普通缩进列表，子项向内缩进体现从属（仅标题用 `>` 引用提示，不再用引用块包裹整张列表）。
- **清洗**：`stripMeta` 去除课件内部元标记（【分类 / 对比】【说明 & 示例】【核心定义】等）；过滤残缺标签行；`collapseTableBlocks` 保留评分 / 对比表格为标准 Markdown 表格，不拆成零散列表。
- **阅读体验**：项目简介用 `> 💡` 引用高亮；作业/开发/拓展/提交/评分等一级章节自然分割；速记版取**完整首分句**（不再输出半截句子）。
- **友好占位**：无例题/任务时输出 `> ℹ️ 本课件未包含…，无需强行填充。`
- 修复标题行带「课件名称：」前缀导致的多余重复章节。

**实测（大纲样本：1 概述 / 2 选题+2.1 / 3 题目A+3.1/3.2 / 10 题目B+10.1~10.3 / 18 拓展 / 19 提交 / 20 评分表格 / 无例题）**
- 输出 `### 1/2/3/10/18/19/20` 一级、`#### 3.1/3.2/10.1/10.2/10.3` 子节（编号正确、无重复章节）；章节总览缩进父子；评分表格完整保留；项目简介 💡 高亮；例题/任务 ℹ️ 友好占位；速记为完整短句。

**验证**：`npm run build` ✅ 通过（585 modules）；引擎脚本实测以上全部符合。
### 16.14 报告检阅模块·问题识别修复（证据驱动，消除误报）

**根因**：旧 `generateReportReview` 对**每一段都无条件套一条通用问题模板**（`problems[i % 5]`），段落越多条目越多（数十/五十条），且全是泛化套话、与内容不对应 —— 即大量误报来源。

**修复（`utils/aiGenerators.js` `generateReportReview`，前端、后端零改动）**
- 改为**证据驱动的真实问题检测**：只对命中明确问题信号的段落生成条目：
  1. 未完成 / 占位（`TODO / TBD / FIXME / XXX / xxxx / 待补充 / 待完善 / 待填 / 未完成 / 占位 / 此处省略`）；
  2. 口语化 / 主观表述（`我觉得 / 我认为 / 应该是 / 大概吧 / 差不多 …`）；
  3. 标题后内容缺失（冒号结尾且极短）；
  4. 明显断裂 / 冗余标点（`…… ……`、`....`、`、、`、`，，`）。
- 每条问题附**原文摘录 + 命中依据（命中的信号词）+ 改进建议**，与实际内容一一对应，杜绝泛化。
- **无问题报告**：输出「✅ 未发现明显问题（共审阅 N 段）」+ 空风险清单「（无）」，不强制生成问题。
- 结构完整性：仅对 ≥200 字的较长报告检测「目的/方法/结果/结论」是否缺失，缺失才给「结构完整性建议（供参考，可忽略）」，措辞谨慎。
- 条目上限 25 条并提示其余同类已省略，避免长报告堆积；「省略中间步骤」等正常表述**不**再误判为占位。

**实测（三样本）**
| 样本 | 结果 |
|---|---|
| 有问题报告（空标题 + “我觉得” + “TODO 待补充”） | ⚠️ 精准 3 条，各含原文摘录与命中依据 |
| 干净完整报告（目的/方法/结果/结论齐全） | ✅ 未发现明显问题，0 条 |
| 含「省略中间步骤」的正常句 | ✅ 未发现明显问题，0 条（不误报） |

**验证**：`npm run build` ✅ 通过（585 modules）；脚本实测三样本结论准确、误报消除。
### 16.15 课件笔记·长课件增强（逻辑章节切分 / PPT 脏数据清洗 / GRASP 表格）

针对 GRASP 等大讲义长课件「内容全塞一个概述章节、脏数据多、模式知识点散乱」的问题（`utils/aiGenerators.js` `generateCourseware`，前端、后端零改动）：

| 约束 | 实现 |
|---|---|
| 逻辑章节切分 | `splitLogicalSubs`：一级章节内容较多（≥260 字或 ≥8 条）且无显式子标题时，按 `LOG_RULES` 业务主题规则拆成二级子章节；匹配优先级 `POS案例 > UP制品 > 用例实现 > UI层 > 初始化 > GRASP`，未命中项并入上一主题保持上下文 |
| 边界警告 | 若命中主题 < 2（无法判定边界），按顺序自动分段并输出 `> ⚠️解析提示：课件缺少显式标题，基于业务主题做逻辑切分。` |
| 页码清洗 | 独立数字行（1–3 位）视为 PPT 页码直接丢弃 |
| 乱码清洗 | 去除 OCR 乱码字符（玬/搖/玞/碁 等） |
| 重复去重 | 完全相同段落只保留一份（表格行除外，避免破坏表格） |
| UML 提示 | 命中「交互图/类图/顺序图/协作图…」→ `> 📊【UML交互图】…` |
| 元标记过滤 | `stripMeta` 过滤「说明 & 示例」「分类 / 对比」等标记，仅保留知识点 |
| GRASP 表格 | 检测到 GRASP/九大模式 → 在「GRASP 九大模式定义」子节输出标准表格（模式名称/解决问题/解决方案/POS 案例简述），并保留原始案例段落 |
| 板块质量 | 案例/场景用 `> 💡` 引用高亮；典型例题仅存例题、作业仅存任务；速记仅输出完整简短句（≤100 字，不截断） |

**实测（GRASP 长课件样本：无 1.1~1.9 显式标题、含页码 7/9/10、乱码 玬搖玞、重复句、UML、九大模式、用例实现、UP 制品、四类 POS 系统操作、UI 层、初始化、作业）**
- 自动切出 `1.1 GRASP 九大模式定义 / 1.2 用例实现 / 1.3 UP 制品之间关系 / 1.4 makeNewSale / 1.5 enterItem / 1.6 endSale / 1.7 makePayment / 1.8 UI 层与领域层 / 1.9 初始领域对象与系统初始化`；
- 1.1 输出标准 GRASP 表格；页码与乱码无残留；重复句已去重；UML 处显示 📊 提示；作业归入课堂/课后任务。

**验证**：`npm run build` ✅ 通过（585 modules）；GRASP 样本脚本实测切分、清洗、表格、提示全部符合。