"""SQLite 初始化脚本 + 轻量迁移（兼容老数据库）。

使用 SQLAlchemy 2.x，默认数据库文件位于 backend/.data/codelens.db，
可通过环境变量 CODELENS_DB_PATH 覆盖。

迁移策略（无 alembic 依赖的自研轻量迁移）：
  init_db() 先 Base.metadata.create_all 建新表（含 P1 4 张结果表），
  再执行 _migrate_sqlite()：对已存在的老表逐列检查，缺失列则 ALTER TABLE ADD COLUMN；
  并对历史 task_type 脏数据（'TaskType.XXX'）做一次归一化清洗。
  老库（未含 P1 字段）与全新库都可平滑升级。
"""
import os
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, Engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from codelens.config import settings
from codelens.models.orm import Base

# 数据库文件路径：M-04 统一引用配置对象（settings.DB_PATH，已含 CODELENS_DB_PATH 覆盖逻辑）
DB_PATH: str = settings.DB_PATH

_engine: Engine | None = None
_SessionLocal: sessionmaker | None = None


def _engine_kwargs() -> dict:
    """SQLAlchemy 引擎参数（含连接池容量，T1 并发稳定性）。

    默认 QueuePool size=5 / overflow=10 在 30 并发下会被耗尽（ReadTimeout /
    QueuePool limit reached）。此处显式放大连接池并开启 pre_ping，避免长连接失效。
    可用环境变量覆盖：CODELENS_DB_POOL_SIZE / CODELENS_DB_MAX_OVERFLOW / CODELENS_DB_POOL_TIMEOUT。
    """
    return dict(
        echo=False,
        future=True,
        pool_size=int(os.environ.get("CODELENS_DB_POOL_SIZE", "20")),
        max_overflow=int(os.environ.get("CODELENS_DB_MAX_OVERFLOW", "40")),
        pool_timeout=int(os.environ.get("CODELENS_DB_POOL_TIMEOUT", "15")),
        pool_pre_ping=True,
        connect_args={"check_same_thread": False, "timeout": 30},
    )


def _install_connect_pragmas(engine: Engine) -> None:
    """为每个新连接设置 SQLite PRAGMA：WAL（多读单写）+ busy_timeout（写锁等待）+ NORMAL 同步。

    WAL 为数据库级持久设置，这里在每个连接建连时执行一次保证一致；busy_timeout=30s
    让并发写先等待而非立即抛 "database is locked"。
    """
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_conn, connection_record):  # noqa: ANN001 - SQLAlchemy 回调签名
        cur = dbapi_conn.cursor()
        try:
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA busy_timeout=30000")
            cur.execute("PRAGMA synchronous=NORMAL")
        finally:
            cur.close()


def get_engine() -> Engine:
    """获取全局引擎（懒初始化）。

    显式配置连接池（pool_size=20 / max_overflow=40 / pool_timeout=15 / pre_ping），
    connect_args 允许跨线程使用，并通过连接事件开启 WAL 与 busy_timeout，
    以支撑 30 并发任务与多位评委轮流体验（T1）。
    """
    global _engine
    if _engine is None:
        Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(f"sqlite:///{DB_PATH}", **_engine_kwargs())
        _install_connect_pragmas(_engine)
    return _engine


def get_session() -> Generator[Session, None, None]:
    """FastAPI 依赖注入用的会话生成器。"""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=get_engine(), expire_on_commit=False, future=True)
    session = _SessionLocal()
    try:
        yield session
    finally:
        session.close()


def create_session() -> Session:
    """创建独立会话（供后台任务等非依赖注入场景使用）。"""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=get_engine(), expire_on_commit=False, future=True)
    return _SessionLocal()


# 需要确保存在的扩展列：{表名: [(列名, 列定义SQL), ...]}
_MIGRATION_COLUMNS: dict[str, list[tuple[str, str]]] = {
    "tasks": [
        ("task_type", "VARCHAR(32) DEFAULT 'code_review' NOT NULL"),
        ("archived", "BOOLEAN DEFAULT 0 NOT NULL"),
        ("cancel_requested", "BOOLEAN DEFAULT 0 NOT NULL"),
    ],
    "share_tokens": [
        ("access_count", "INTEGER DEFAULT 0 NOT NULL"),
        ("last_accessed_at", "DATETIME"),
    ],
    "knowledge_documents": [
        ("doc_type", "VARCHAR(32) DEFAULT 'manual' NOT NULL"),
        ("source_project_id", "VARCHAR(36)"),
        ("status", "VARCHAR(32) DEFAULT 'ready' NOT NULL"),
        ("generated_task_id", "VARCHAR(36)"),
        ("tags", "TEXT"),
        ("tag_colors", "TEXT"),
    ],
}


def _existing_columns(conn, table: str) -> set[str]:
    """读取表已存在的列名集合（PRAGMA table_info）。"""
    rows = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
    # PRAGMA table_info 列顺序：cid, name, type, ... → name 在索引 1
    return {row[1] for row in rows}


def _table_exists(conn, table: str) -> bool:
    row = conn.execute(
        text("SELECT name FROM sqlite_master WHERE type='table' AND name=:n"),
        {"n": table},
    ).fetchone()
    return row is not None


def _migrate_sqlite() -> None:
    """对已存在表补齐缺失列，并对历史脏数据做归一化。"""
    engine = get_engine()
    with engine.begin() as conn:
        for table, columns in _MIGRATION_COLUMNS.items():
            if not _table_exists(conn, table):
                continue
            existing = _existing_columns(conn, table)
            for col_name, col_def in columns:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))
        # 历史脏数据：task_type 曾被写成 'TaskType.CODE_REVIEW' 之类的枚举字符串，归一为枚举值
        if _table_exists(conn, "tasks"):
            conn.execute(text(
                "UPDATE tasks SET task_type = LOWER(REPLACE(task_type, 'TaskType.', '')) "
                "WHERE task_type LIKE 'TaskType.%'"
            ))
        # P2-01：历史文档乱码修复——content 以文件头 PK（docx/zip）或 %PDF 开头的记录标为 failed，
        # 并从知识检索中过滤，避免检索命中乱码片段。
        if _table_exists(conn, "knowledge_documents"):
            conn.execute(text(
                "UPDATE knowledge_documents SET status = 'failed' "
                "WHERE status != 'failed' AND (substr(content, 1, 2) = 'PK' OR substr(content, 1, 4) = '%PDF')"
            ))


def init_db(db_path: str | None = None) -> None:
    """创建全部表并执行轻量迁移。db_path 用于测试时指定临时库。"""
    global _engine, _SessionLocal
    if db_path:
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(f"sqlite:///{db_path}", **_engine_kwargs())
        _install_connect_pragmas(_engine)
        _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False, future=True)
    Base.metadata.create_all(get_engine())
    _migrate_sqlite()
    _ensure_task_event_unique_index()
    _enable_wal()


def _ensure_task_event_unique_index() -> None:
    """T3：为 task_events(task_id, seq) 建立唯一索引，并在建索引前清理历史重复。

    幂等：老库若已有重复 (task_id, seq) 先按最小 rowid 保留一条，再建唯一索引；
    新库 create_all 后无重复，直接建索引。
    """
    engine = get_engine()
    with engine.begin() as conn:
        if not _table_exists(conn, "task_events"):
            return
        conn.execute(text(
            "DELETE FROM task_events WHERE rowid NOT IN "
            "(SELECT MIN(rowid) FROM task_events GROUP BY task_id, seq)"
        ))
        conn.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_task_events_task_seq "
            "ON task_events(task_id, seq)"
        ))


def _enable_wal() -> None:
    """启用 SQLite WAL 日志模式与 busy_timeout，缓解并发任务写入锁冲突（R-02）。

    连接事件已对每个连接设置 PRAGMA；此处再显式执行一次确保数据库级 WAL 已落盘（幂等）。
    """
    with get_engine().connect() as conn:
        conn.exec_driver_sql("PRAGMA journal_mode=WAL")
        conn.exec_driver_sql("PRAGMA busy_timeout=30000")