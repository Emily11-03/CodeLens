# CodeLens —— 多智能体代码审查工作台

> openJiuwen 智能体创新大赛 · 决赛 Demo · Coding 主赛道
> 核心创新：**证据绑定 + 独立脚本程序化核验**
> 代码仓库：https://github.com/Emily11-03/CodeLens ｜ 在线体验：暂无在线实例（本地部署，见「启动步骤」）

## 项目简介

CodeLens 是面向计算机学生、个人开发者的**项目级代码审查 Agent 工作台**。用户上传完整项目源码，输入自然语言分析目标；采用**自建的多智能体编排适配层**（平台调用统一收口、业务层与平台解耦），当前**默认降级模式**——以真实本地工具（文件解析 + bandit 扫描）与文件内容规则完成**真实分析**（非预设/Mock 结果），完成任务感知、子任务规划、工具调用执行、结果汇总。真实平台对接与生态使用状态见 [`DEMO-meme-CodeLens/ecosystem/ecosystem_report.md`](DEMO-meme-CodeLens/ecosystem/ecosystem_report.md)。

每一条分析结论必须绑定证据对象（文件路径、行号、文本片段指纹 `evidence_id`）；由独立核验脚本校验证据真实性，核验失败的结论不能进入正式报告，降级标记为假设。

**本项目只读，不会自动修改用户任何源码文件。**

## 目录结构

```
CodeLens_demo/
├── backend/                 # FastAPI 后端 + 数据模型 + 证据核验 + WorkSwarm 适配层
│   ├── codelens/
│   │   ├── models/          # ORM 模型与枚举（任务A）
│   │   ├── db/              # SQLite 初始化与 CRUD（任务A）
│   │   ├── verifier/        # 证据核验独立脚本（任务B，最高优先级）
│   │   ├── adapters/        # openJiuwen WorkSwarm 适配层（任务C）
│   │   ├── tools/           # 自定义工具样板（任务D）
│   │   ├── api/             # FastAPI 路由（任务C）
│   │   └── config.py
│   ├── tests/               # 单元测试
│   └── requirements.txt
├── frontend/                # Vue3 Web 前端（任务E）
├── harmony/                 # 鸿蒙 ArkTS 轻量端（任务F，仅查看）
└── docker-compose.yml       # 简易启动样板（任务G）
```

## 环境依赖

- Python 3.10+
- Node.js 18+ / npm
- bandit：静态扫描工具（`requirements.txt` 已列为依赖）。若运行环境未安装，适配层将显式标记 `tool_unavailable` 并**不伪造告警**；此时「误报抑制率」指标为不可计算（`None`）。
- （可选）Docker / docker-compose

## 启动步骤

### 后端

```bash
cd backend
python -m pytest -v          # 54 用例（状态机 / 并发取消 / 事件契约 / 分享令牌 / v5 契约 / P1·P2·P3 回归）
python -m uvicorn codelens.api.main:app --port 8000 --host 127.0.0.1
```

### 前端（Web）

```bash
cd frontend
npm ci && npm run build
npm run dev -- --host 127.0.0.1   # 默认 http://localhost:5173
```

### 容器

```bash
docker compose up --build -d      # 前端 http://localhost:5173（nginx /api 反代 + SPA 深链回退 + SSE 不缓冲）
```

### 鸿蒙端

用 DevEco Studio（API 26）打开 `harmony/` 目录，连接设备/模拟器后运行。仅查看任务列表、报告详情与四类专项结果，不支持上传/发起任务。真机 API 地址可在应用内「API 设置」页（`pages/SettingsPage`）修改并持久化，默认地址见 `ApiConfig.ets`。

## 示例数据

- `examples/sample-project/`：含硬编码密钥、SQL 注入拼接、异常处理过宽/缺失的脱敏小型 Python 示例项目（可直接上传演示）。
- `examples/tampered-evidence/`：篡改证据独立演示（`sample.py` + `evidence.json` + `expected_output.json`），演示“证据被篡改 → 核验器 FAILED → 降级为假设”。

## Demo 复现流程

1. 启动后端与前端。
2. Web 首页「新建项目」→ 输入项目名。
3. 「发起审查任务」→ 上传一个含 `app.py` 的小项目，填写分析目标（如"审查硬编码密钥"）。
4. 提交任务 → 跳转任务运行页，观察子任务、工具调用日志、任务状态。
5. 查看九段式报告：每条 Finding 显示关联证据、核验状态。

### 核心演示：篡改行号被拦截

证据核验独立脚本可独立运行：

```bash
cd backend
python -m codelens.verifier.evidence_verifier \
  --file path/to/file.py --line-start 99 --line-end 99 --hash anyhash
# 输出：status=FAILED  reason=行号越界
```

或运行单元测试：

```bash
pytest tests/test_verifier.py -v
# test_tampered_line_out_of_range_failed PASSED
```

## 已知限制与能力边界

- 复赛 Demo 面向固定脱敏测试项目，不追求支持全部编程语言与超大仓库。
- WorkSwarm 适配层默认降级模式（`WORKSWARM_DEGRADE=true`），不真正调用平台，返回与真实结构同构的模拟结果以便跑通闭环；接入真实平台时设置 `WORKSWARM_DEGRADE=false`、`WORKSWARM_BASE_URL`、`WORKSWARM_TOKEN`。降级模式下报告/指标会标注「降级模拟数据」。
- 任务默认异步执行（`CODELENS_TASK_SYNC_MODE=false`）：创建即返回 `queued`，由后台流水线执行。SSE 事件流 `/api/tasks/{id}/events` 基于 `task_events` 事件流水按 `seq` 游标**增量推送**（`stage / task_status / subtask / tool_call / finding`），任务终态推送 `snapshot` 快照 + `done`；降级/终态任务表现为“逐条事件 + 快照”。可设 `CODELENS_TASK_SYNC_MODE=true` 回退为同步执行（便于测试）。
- **取消语义（P1-01，强一致）**：取消以数据库条件更新为唯一仲裁——`queued` 直接置 `cancelled`；`running` 置 `cancel_requested=1`，流水线在阶段间用独立会话检查后清理本次半成品并写入 `cancelled`。取消一旦返回 200，该任务最终必为 `cancelled`，且不再新增任何 Finding/Evidence/Report，不会被后台覆盖为成功态。
- 私有知识库检索（`/api/knowledge/*`）已实现：导入校验（拒绝二进制垃圾/图片）→ 文本抽取（`.docx` 用 python-docx、`.pdf` 用 pypdf）→ 提纲生成 → 关键词召回。
- **能力边界（务必如实区分数据来源）**：以下页面为**前端规则/模板引擎**生成，非大模型推理，界面已统一标注「本地规则引擎生成 · 非模型推理」：提示词优化、SRS 生成、概要&详细设计生成、课件辅助、报告检阅；以下页面走**后端专项任务流水线**（演示默认降级模拟），界面标注「后端专项任务流水线」：代码思维流程笔记、实验文档知识提纲、会议纪要解析、项目风险预测。

## P0 / P1 / P2 验收状态

> 口径：**已实现** = 代码 + 测试 + 验收命令均可复核；**部分实现** = 主链路可用但存在明确缺口（注明）；**未实现** = 仅保留占位。逐项证据（代码位置 + 验收命令）见 [`docs/功能-代码-验收对照表.md`](docs/功能-代码-验收对照表.md)。

| 优先级 | 内容 | 状态 |
|--------|------|------|
| P0 | 项目上传、任务创建（Form 契约）、WorkSwarm 适配层、证据核验脚本、任务运行页、九段式报告、篡改拦截演示、鸿蒙工程骨架、容器化 nginx 反代与深链回退 | ✅ 已实现 |
| P1 | 需求一致性四态、知识提纲生成、私有知识库 CRUD/检索/文档抽取、**任务异步化 + 原子取消（P1-01：条件更新仲裁执行权/终态，取消后零残留、不被覆盖为成功）**、**SSE 事件流水 + seq 游标增量（P1-02：subtask 事件同时含 order/order_index，终态返回 snapshot）**、**生成来源单一数据源（P1-03：9 页徽标由 `_source` 驱动，零错配）**、四类专项任务**异步化（P2-02）**、误报抑制率降级同构、证据待核验标识、文档口径同步 | ✅ 已实现 |
| P2 | 鉴权开关与 CORS 收紧 + **启动安全告警**、指标口径统一（同类型比对）、构建分包、**SQLite WAL + busy_timeout**、**历史乱码文档清理与检索过滤**、**nginx 关闭 SSE 缓冲**、**前端镜像改用 lockfile（npm ci）**、**清理悬空 API 封装**、鸿蒙 `compatibleSdkVersion` 统一 `26.0.0` 与严格类型断言加固、**v5：SSE 断线续传、批量 API（任务/标签/删除）、分享访问统计与自定义时效、统一轮询调度、能力文案单一数据源** | ✅ 已实现 |
| 部分实现 | 真实 WorkSwarm 平台路径（当前恒为降级模式，回调落库/结果轮询/重试退避待接平台后验证）；多用户数据隔离与通知归属（🔮未来规划） | ⚠️ 部分实现 |
| 未实现 | 向量知识库深度优化、多用户鉴权与数据隔离、时区感知（aware）列迁移（已用 naive UTC helper 统一并消除弃用告警，未改列类型） | 🔮 未来规划，本次 Demo 暂未实现 |

> 说明（P2-11 / 分享放行）：鉴权开关与 CORS 收紧已实现；鉴权开启后分享只读端点（`/api/share/{token}`）的匿名放行（P2-13）暂缓，见 [`docs/当前状态.md`](docs/当前状态.md) 已知限制。v6 阶段1（P1-01/02/03 安全与完整性）与阶段2（P2-01~P2-08、P2-14 一致性与可信度）已完成。

> 完整验收命令与预期见 [`docs/验收标准.md`](docs/验收标准.md)。

## 新手帮助与信息架构（v3.0）

- **帮助中心** `/help`：快速开始 / 核心概念 / 功能地图 / 常见问题 / 快捷键 / 反馈；顶栏 `?`、侧栏「帮助与反馈」、快捷键 `?` 或 `Ctrl+/` 均可打开。
- **新手引导**：首次进入（选择身份后）自动分步引导 4 步，可跳过；设置页支持「重播新手引导 / 重置全部提示」。
- **知识库单一入口**：旧 `/knowledge` 已重定向至 `/knowledge-base`，消除双页困惑。
- **生成来源单一数据源**：9 个专项页徽标由 `_source` 驱动，明确区分「本地规则引擎 / 后端专项任务流水线（真实 / 降级）」；帮助中心与专项页 `CapabilityIntro` 均标注来源。
- **设计系统**：新增字号 / 间距 / 动效 / 阴影 token，键盘焦点可见（`:focus-visible`）、辅助文字对比度达 WCAG AA、支持暗色主题（设置页切换）与 `prefers-reduced-motion` 降级。


## openJiuwen 适配说明

- 所有对 openJiuwen WorkSwarm 平台的调用全部收归 `codelens/adapters/workswarm_adapter.py`，业务层不直接写平台 API。
- 适配层封装：WorkflowAgent 调用、自定义工具注册、任务下发、状态回调接收、工具调用结果接收。
- 配置化平台地址、token、超时、降级开关，均通过环境变量覆盖（见 `codelens/config.py`）。
- 运行时**绝不调用 CodeArts Agent 接口**；CodeArts Agent 仅用于开发编码辅助。

## 证据核验脚本

`codelens/verifier/evidence_verifier.py` 完全独立，仅依赖 Python 标准库，不引入大模型与 openJiuwen。

校验三步：① 文件路径真实存在；② 行号在有效范围内；③ 读取文本比对 sha256 指纹。

返回 `PASSED` / `FAILED`，FAILED 输出失败原因（路径不存在 / 行号越界 / 指纹不匹配）。

## 开源协议

Apache-2.0，见仓库根 [`LICENSE`](LICENSE)。第三方依赖许可见 [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md)。

## 决赛提交材料

见 [`DEMO-meme-CodeLens/`](DEMO-meme-CodeLens/)：系统架构、核心技术方案、部署文档、生态使用与贡献报告、证据核验 Skill 资产包、答辩 PPT（`presentation/defense.pptx`）与演示脚本（`demo/demo_script.md`）。