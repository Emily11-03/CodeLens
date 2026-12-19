# CodeLens 核心技术方案（technical_solution）

> 适用版本：本提交包对应代码（2026-12 决赛提交）。以 `docs/功能-代码-验收对照表.md` 与本次实测为骨架，**只写当前真实实现**，不写历史改造流水。
> 团队：meme ｜ 作品：CodeLens ｜ 仓库：https://github.com/Emily11-03/CodeLens

## 1. 多智能体编排

- **六角色子任务流程**：每次审查以“感知 → 规划 → 执行 → 汇总 → 核验 → 交付”六阶段组织子任务（`Subtask`），逐阶段写 `task_events`，SSE 增量可见。
- **适配层统一入口**：`adapters/workswarm_adapter.py` 封装平台下发（`dispatch_task`）、结果收集（`collect_result`）、工具注册、状态回调接收；业务层不接触平台 URL/token。
- **降级模式下的真实本地分析**（当前默认路径，`WORKSWARM_DEGRADE=true`）：
  - 真实调用 `FileParserTool` 解析上传项目目录（文件清单 + 文本片段 + sha256 指纹）；
  - 真实调用 `BanditScanTool` 做静态扫描；**bandit 不可用时 `tool_unavailable=true`，绝不伪造告警**；
  - 基于文件内容规则产出候选结论：硬编码敏感信息、SQL 注入（字符串拼接/格式化构造查询）、异常处理过宽且静默吞没、导入语句记录；
  - 结果结构为与真实平台同构的 DTO，便于后续无缝切换真实平台。
- **普通任务不再注入预设模板结论、不再固定 `line=9999`**；输出完全由上传文件的真实内容驱动。

## 2. goal 驱动的相关性排序与过滤

- 从 `goal` 文本匹配问题类别与关键词（硬编码 / SQL 注入 / 异常处理 / 导入 / 安全）。
- 对每条候选 Finding 计算 `goal_relevant` 与 `matched_terms`，排序规则：`goal 相关优先 → severity 高优先 → 文件/行号稳定`。
- 当 `goal` 明确“只审查 X / 仅审查 X / 只看 X”时，过滤掉与 X 无关的候选。
- 报告摘要体现“已应用目标类别”；报告条目回填 `goal_relevant` / `matched_terms`（新增可选字段，向后兼容）。
- 效果：**同一份文件、不同 goal → 不同排序与过滤结果**（示例：`examples/sample-project`，`goal="审查硬编码密钥"` 与 `goal="只审查 SQL 注入"`）。

## 3. 证据绑定与独立核验（核心创新）

- **证据对象**：`Evidence(file_path, line_start, line_end, snippet_hash, snippet_text)`；`Finding.evidence_id` 必填且非空 —— **无合法证据不得落库为正式结论**（`crud.create_finding` 强校验）。
- **独立核验器** `verifier/evidence_verifier.py`：
  - **纯 Python 标准库实现**，不依赖大模型 / ORM / openJiuwen；
  - 提供 `verify_evidence` / `verify_evidence_batch` 供后端调用，同时提供**独立 CLI**（`python -m codelens.verifier.evidence_verifier --file ... --line ... --hash ...`）；
  - 三步校验：① 文件路径真实存在；② 行号在有效范围内（`1 ≤ line_start ≤ line_end ≤ 总行数`）；③ 计算片段 sha256 与预期指纹比对。返回 `PASSED/FAILED` 及失败原因（路径不存在 / 行号越界 / 指纹不匹配 / 行号区间非法）。
- **核验失败即降级**：流水线对每条证据批量核验，失败项把关联 `Finding.is_assumption` 置 `true`；**该逻辑不可绕过、不可弱化**。
- **篡改拦截演示（显式入口，非默认）**：示例数据在 `examples/tampered-evidence/`，仅当任务请求显式传 `demo_tamper=true` 或使用独立演示命令时注入一条行号越界（`line=9999`）的结论；该结论真实经核验器返回 `FAILED/行号越界` 并降级为假设。默认普通任务不注入。

## 4. 任务状态机与 SSE 事件流

- **六态固定**：`queued / running / partial_success / succeeded / failed / cancelled`（`models/enums.py`）。
- **原子状态机**（`db/crud.py`）：以数据库条件 UPDATE 作为唯一仲裁。
  - `try_acquire_execution`：仅 `queued→running` 成功才执行；
  - `finalize_task`：仅当非 `cancelled`（且非 `cancel_requested`）时才写终态，杜绝“取消后被覆盖为成功”；
  - `request_cancel`：`queued` 直接 `cancelled`；`running` 置 `cancel_requested=1` 由流水线阶段间检查后清理并落 `cancelled`；
  - `cleanup_task_artifacts`：取消 / 异常终态都清理半成品（finding/evidence/report/subtask）。
- **事件流水**：`task_events(task_id, seq, type, payload)`；SSE 端点按 `seq` 游标增量推送（支持 `Last-Event-ID` 与 `?after=` 断线续传）。
  - 终态：推送完整 `snapshot` 后发 `done`（携带终态 `status`）；
  - **超时（约 `WORKSWARM_TIMEOUT+60`）**：任务未终态时至少推送一次 `snapshot`（`timed_out=true`），**不发 `done`**；前端收到 `done` 若任务仍未终态不会永久停止，持续轮询兜底直到终态。
- **并发健壮性**：`(task_id, seq)` 唯一索引 + 插入冲突重试（最多 3 次），`init_db` 幂等迁移（先清理历史重复再建唯一索引）。
- **连接池与短会话**：显式连接池（`pool_size=20 / max_overflow=40 / pool_timeout=15 / pre_ping`），SQLite `check_same_thread=False` + `timeout=30`，连接事件开启 `WAL` 与 `busy_timeout`；SSE 长连接不使用请求级会话，每轮用短生命周期会话查询后关闭，避免连接池耗尽（支撑 30 并发与多位评委轮流体验）。

## 5. 知识库

- 知识文档 CRUD（`/api/knowledge/documents`），二进制/乱码内容拒绝，`.docx/.pdf` 文本抽取（python-docx / pypdf）进入检索。
- 关键词召回（标题命中 3 分 / 正文命中 2 分，过滤解析失败文档），作为专项任务的辅助上下文。
- 历史乱码文档在迁移中标记 `failed` 并从检索中过滤。

## 6. 部署形态

- **本地**：后端 `uvicorn`（默认 `:8000`），前端 `Vite`（默认 `:5173`，`/api`、`/health` 代理到后端）。
- **容器**：`docker compose up --build`，前端 nginx 静态托管 + `/api` 反代 + SPA 深链回退 + 关闭 SSE 缓冲。
- 详见 `docs/deployment.md`。

## 7. 与“禁止造假”约束的一致性

- `data_source` 字段如实区分 `degrade`（未接真实平台）与 `live`；默认降级，界面与文档均如实标注，**不把降级数据伪装为 live**。
- bandit 不可用 → `tool_unavailable`，**不编造告警**；误报抑制率在无原始告警时为 `None`。
- 不编造 openJiuwen issue/PR/Hub 链接；生态现状如实见 `ecosystem/ecosystem_report.md`。