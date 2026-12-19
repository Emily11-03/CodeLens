# CodeLens 部署文档（deployment）

> 团队：meme ｜ 作品：CodeLens ｜ 仓库：https://github.com/Emily11-03/CodeLens
> 在线体验地址：暂未提供在线实例，请按本文**本地部署**运行。

## 1. 环境要求

- Python 3.10+（推荐 3.11/3.12；本机验证 3.14 亦可）
- Node.js 18+ / npm（本机 24.x）
- （可选）`bandit`：静态扫描工具。未安装时适配层显式 `tool_unavailable`，不伪造告警。
- （可选）Docker / docker-compose：容器化启动。

## 2. 本地启动

### 2.1 后端

```bash
cd backend
pip install -r requirements.txt
python -m pytest -q                                   # 测试门禁（须全绿）
python -m uvicorn codelens.api.main:app --port 8000 --host 127.0.0.1
```

启动后：`http://127.0.0.1:8000/health` 返回 `{"status":"ok"}`；OpenAPI 文档 `http://127.0.0.1:8000/openapi.json`。

### 2.2 前端（Web）

```bash
cd frontend
npm ci
npm run build            # 构建（Exit 0）
npm run dev -- --host localhost   # 开发模式，默认 http://localhost:5173
```

> 访问请使用 `localhost`（而非 `127.0.0.1`），以匹配 Vite 的本地绑定；`/api`、`/health` 已代理到后端 `:8000`。

### 2.3 容器

```bash
docker compose up --build -d      # 前端 http://localhost:5173（nginx 反代 /api + SPA 深链回退 + SSE 不缓冲）
docker compose down               # 停止
```

## 3. 环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `CODELENS_DB_PATH` | `backend/.data/codelens.db` | SQLite 数据库路径（**测试/演示请指向隔离临时目录，勿写项目 `.data`**）。 |
| `CODELENS_UPLOAD_DIR` | `backend/.data/uploads` | 项目与文档上传目录。 |
| `CODELENS_MAX_UPLOAD_BYTES` | `52428800`（50MB） | 单包上传上限。 |
| `WORKSWARM_DEGRADE` | `true` | 降级开关；`true` 时适配层以真实本地工具+规则分析跑通闭环，不请求真实平台。 |
| `WORKSWARM_BASE_URL` | `http://127.0.0.1:8080` | 真实 WorkSwarm 平台地址（真实模式使用）。 |
| `WORKSWARM_TOKEN` | 空 | 平台访问 token（真实模式使用）。 |
| `WORKSWARM_TIMEOUT` | `60` | 平台调用超时（秒）；SSE 超时阈值约为其 +60 秒。 |
| `CODELENS_TASK_SYNC_MODE` | `false` | `true` 时任务同步执行（便于测试/回退）；默认异步。 |
| `CODELENS_AUTH_ENABLED` | `false` | 是否开启 Bearer Token 鉴权（答辩默认关闭）。 |
| `CODELENS_API_TOKEN` | 空 | 鉴权开启时的访问令牌。 |
| `CODELENS_ALLOWED_ORIGINS` | `*` | CORS 白名单（逗号分隔），生产建议收紧。 |
| `CODELENS_DB_POOL_SIZE` | `20` | SQLAlchemy 连接池大小（T1 并发）。 |
| `CODELENS_DB_MAX_OVERFLOW` | `40` | 连接池溢出上限。 |
| `CODELENS_DB_POOL_TIMEOUT` | `15` | 取连接超时（秒）。 |

## 4. 示例数据路径

- `examples/sample-project/`：含硬编码密钥、SQL 注入拼接、异常处理过宽/缺失的脱敏小型 Python 示例项目（可直接上传演示）。
- `examples/tampered-evidence/`：篡改证据独立演示（`sample.py` + `evidence.json` + `expected_output.json`），演示“证据被篡改 → 核验器 FAILED → 降级为假设”。

## 5. 演示步骤（本地）

1. 启动后端与前端（见 §2）。
2. 首页“新建项目”→ 输入项目名 → 上传 `examples/sample-project/`（或其中 `vulnerable_app.py`）。
3. 发起审查任务：
   - goal 填“审查硬编码密钥”→ 硬编码结论置顶（`goal_relevant=true`）；
   - 另建一次任务，goal 填“只审查 SQL 注入”→ 仅保留 SQL 注入相关结论。
4. 任务运行页观察子任务、工具调用（`file_parser` / `bandit_scan`）、状态从 `queued → running → 终态`。
5. 查看九段式报告：每条 Finding 显示关联证据、核验状态、`goal` 相关性；`data_source` 标注 `degrade`。
6. 篡改演示：发起任务时带 `demo_tamper=true`（或运行 `examples/tampered-evidence` CLI）→ 该条 `line=9999` 结论核验 `FAILED/行号越界`，降级为假设（`is_assumption=true`）。

## 6. 隔离运行提示

测试或演示时建议：

```bash
export CODELENS_DB_PATH=/tmp/codelens_demo/test.db
export CODELENS_UPLOAD_DIR=/tmp/codelens_demo/uploads
```

**严禁**将真实数据库或上传件提交入库；`.gitignore` 已排除 `.data/`、`uploads/`、`*.db`。