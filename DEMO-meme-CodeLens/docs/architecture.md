# CodeLens 系统架构（architecture）

> 适用版本：本提交包对应的代码（2026-12 决赛提交）。本文只描述**当前真实实现**，不含历史改造流水。
> 团队：meme ｜ 作品：CodeLens ｜ 仓库：https://github.com/Emily11-03/CodeLens

## 1. 总体架构

```mermaid
flowchart LR
  subgraph FE["前端（Vue3 + Vite）"]
    UI["视图 / 组件<br/>任务运行 · 报告 · 知识库 · 专项页"]
    EV["useTaskEvents<br/>SSE 客户端"]
  end

  subgraph BE["后端（FastAPI）"]
    API["api/routes.py<br/>REST + SSE 端点"]
    SER["api/serializers.py<br/>序列化 / SSE 拼装"]
    SVC["services/*<br/>报告指标 · 知识库 · 分享"]
    ORCH["任务编排<br/>_execute_code_review / _execute_special_task"]
  end

  subgraph CORE["核心域"]
    ADP["adapters/workswarm_adapter<br/>平台适配层 / 本地真实分析"]
    TOOLS["tools/<br/>FileParser · BanditScan"]
    VER["verifier/evidence_verifier<br/>纯标准库独立核验器"]
  end

  DBL[("SQLite<br/>SQLAlchemy ORM（WAL）")]
  WS["openJiuwen WorkSwarm 平台<br/>（默认降级，未接入真实平台）"]

  UI --> API
  EV -. SSE .- API
  API --> SER
  API --> SVC
  API --> ORCH
  ORCH --> ADP
  ADP --> TOOLS
  ADP -. 真实模式 .-> WS
  ORCH --> VER
  ORCH --> DBL
  SVC --> DBL
```

分层要点：

- **前端 → 后端**：前端通过 `/api/*` REST 接口交互；任务事件通过 `/api/tasks/{id}/events` 的 SSE 增量推送。
- **后端 → 服务层 → 数据库**：路由层仅做参数校验与响应；报告指标 / 知识库检索 / 分享令牌等纯逻辑收敛到 `services/`；持久化统一经 SQLAlchemy ORM 落到 SQLite。
- **后端 → 适配层 → 工具 / 核验器**：所有“平台调用 / 真实分析”收归 `adapters/workswarm_adapter.py`，业务层不直接接触平台 URL/token；适配层调用 `tools/` 的真实工具；证据核验由 `verifier/` 的**纯标准库独立脚本**完成。
- **可选真实平台**：`openJiuwen WorkSwarm` 为适配层预留的真实对接目标，当前默认降级（不真正调用），详见 `ecosystem/ecosystem_report.md`。

## 2. 模块职责

| 层 / 模块 | 路径 | 职责 |
|---|---|---|
| 前端视图与组件 | `frontend/src/views`、`components` | 项目 / 任务运行 / 报告 / 知识库 / 专项页等界面；统一 SVG 图标、可访问性（焦点环、对比度、`prefers-reduced-motion`）。 |
| 前端组合式函数 | `frontend/src/composables` | `useTaskEvents`（SSE 增量 + 断线续传 + 终态兜底）、`usePolling`、`useIdentity` 等。 |
| 前端 API 封装 | `frontend/src/api/index.js` | 统一请求封装、Form 契约、响应注入 `_source`（来源标注单一数据源）。 |
| 路由与编排 | `backend/codelens/api/routes.py` | REST + SSE；任务主编排（创建→抢占执行权→收集→落库→核验→报告→终态）。 |
| 序列化 | `backend/codelens/api/serializers.py` | ORM → dict / SSE 文本拼接的唯一实现。 |
| 服务层 | `backend/codelens/services/*` | `report_service`（三指标 / 跨版本 diff）、`knowledge_service`（检索 / 提纲）、`share_service`（分享令牌）。 |
| 数据模型 | `backend/codelens/models/orm.py`、`enums.py` | ORM 实体与六态状态枚举、任务类型枚举。 |
| 数据访问 | `backend/codelens/db/*` | 引擎/连接池/WAL 初始化、CRUD、任务状态机原子原语（抢占/终态/取消/清理）、事件流水。 |
| 平台适配层 | `backend/codelens/adapters/workswarm_adapter.py` | 平台调用封装 + **降级模式下的真实本地分析**（文件解析 + 规则 + bandit + goal 相关性）。 |
| 真实工具 | `backend/codelens/tools/*` | `FileParserTool`（目录解析/片段指纹）、`BanditScanTool`（静态扫描，缺失则 `tool_unavailable`）。 |
| 证据核验器 | `backend/codelens/verifier/evidence_verifier.py` | **纯标准库**、可独立 CLI；三步校验证据真实性与完整性。 |
| 配置 | `backend/codelens/config.py` | 平台地址/token/超时/降级、数据库与上传目录、鉴权与 CORS 等统一读取。 |

## 3. 数据流（一次代码审查任务）

1. **上传**：前端 `POST /api/projects/{id}/files`（或 zip）上传项目 → 后端存储到隔离上传目录，记录 `Project.root_path`。
2. **建任务**：`POST /api/tasks`（Form：`project_id`、`goal`，可选 `demo_tamper`）→ 创建 `Task`（`status=queued`），默认异步执行；可选 `TASK_SYNC_MODE=true` 同步执行。
3. **抢占执行权**：`try_acquire_execution` 以条件 UPDATE（仅 `queued→running`）原子抢占，防止重复执行。
4. **适配层分析**：`dispatch_task` + `collect_result(goal, demo_tamper)`：
   - 真实调用 `FileParserTool` 解析上传文件 → 文件清单 / 片段指纹；
   - 真实调用 `BanditScanTool` 扫描；**不可用时显式 `tool_unavailable=true`，不伪造告警**；
   - 基于文件内容规则（硬编码密钥 / SQL 注入 / 异常过宽 / 导入）与真实 bandit 告警产出候选 Finding；
   - 依据 `goal` 计算相关性（`goal_relevant` / `matched_terms`）并排序；当 goal 明确“只审查 X”时过滤无关项。
5. **落库证据与结论**：每条 Finding 绑定 `Evidence(file_path, line_start, line_end, snippet_hash, snippet_text)`（`evidence_id` 必填，无证据不落库）。
6. **独立核验**：`verify_evidence_batch(...)` 逐条校验路径存在 / 行号在范围内 / 片段 sha256 匹配；失败项关联 Finding 置 `is_assumption=true`（降级为假设）。
7. **终态**：全通过 `succeeded` / 部分失败 `partial_success` / 全失败 `failed`；`finalize_task` 以条件 UPDATE 写入终态并防止覆盖已取消任务。
8. **报告**：`_generate_report` 生成九段式报告（摘要 / 范围 / 总体结论 / 问题清单 / 证据详情 / 需求映射四态 / 待确认 / 执行记录 / 免责声明），并回填 goal 相关性。
9. **SSE 推送**：每个阶段写 `task_events`（`seq` 游标），SSE 端点按 `seq` 增量推 `stage / task_status / subtask / tool_call / finding`；终态推 `snapshot` + `done`；超时未终态仅推 `snapshot`（不发 `done`），前端继续兜底轮询。

## 4. 技术选型理由

| 选型 | 理由 |
|---|---|
| Vue3 + Vite | 组合式 API 便于抽 `useXxx` 复用；Vite 构建快、按需分包（重型解析库动态导入）。 |
| FastAPI | 类型友好、自动 OpenAPI、原生 `StreamingResponse` 支持 SSE、依赖注入管理会话生命周期。 |
| SQLAlchemy 2.x + SQLite | 轻量零运维，适合演示与单机部署；显式连接池 + WAL + `busy_timeout` 满足 30 并发稳定（见 T1）。 |
| 纯标准库核验器 | 核验逻辑与业务/大模型解耦，可独立运行、可审计；避免“自证清白”，是「证据绑定 + 独立核验」创新的可信基础。 |
| 适配层隔离平台调用 | 平台地址/token/降级开关集中；换真实平台不改业务层；运行时不依赖 CodeArts Agent。 |
| SSE 而非 WebSocket | 任务事件为“服务端→客户端”单向增量，SSE 更轻量、可断线续传（`Last-Event-ID` / `?after=`）。 |

## 5. 当前限制（如实标注）

- **未接入真实 openJiuwen WorkSwarm 平台**：默认 `WORKSWARM_DEGRADE=true`，适配层以真实本地工具 + 规则分析跑通闭环；真实平台路径已预留（`WORKSWARM_BASE_URL/TOKEN`）。详见 `ecosystem/ecosystem_report.md`。
- **bandit 为可选依赖**：未安装时静态扫描显式 `tool_unavailable`，不伪造告警；此时“误报抑制率”指标为 `None`（不可计算）。
- **多用户数据隔离 / 通知归属**：未来规划，本 Demo 未实现。
- **时区**：统一采用 naive UTC（不改变既有 `DateTime` 列类型）。
- **鸿蒙端**：只读查看，需 DevEco Studio（API 26）编译验证。
- **规模边界**：面向脱敏小型项目演示，不追求支持全部语言与超大仓库。