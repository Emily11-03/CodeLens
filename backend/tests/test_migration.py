"""轻量迁移测试（P1-11 / P1-1）：
- 历史脏数据 task_type='TaskType.CODE_REVIEW' 在迁移后应归一为 'code_review'
- 缺失的扩展列（cancel_requested 等）应被自动补齐
"""
from sqlalchemy import text

from codelens.db.init_db import init_db, get_engine, _migrate_sqlite


def test_task_type_dirty_data_normalized(tmp_path):
    db_path = tmp_path / "migrate.db"
    init_db(str(db_path))
    # 直接写入一条历史脏数据
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO projects (id, name, root_path, created_at) "
            "VALUES ('p1', 'proj', '', datetime('now'))"
        ))
        conn.execute(text(
            "INSERT INTO tasks (id, project_id, goal, status, task_type, archived, cancel_requested, created_at) "
            "VALUES ('t1', 'p1', 'g', 'succeeded', 'TaskType.CODE_REVIEW', 0, 0, datetime('now'))"
        ))
    # 再次迁移应清洗脏数据
    _migrate_sqlite()
    with engine.begin() as conn:
        row = conn.execute(text("SELECT task_type FROM tasks WHERE id='t1'")).fetchone()
    assert row[0] == "code_review"


def test_cancel_requested_column_exists(tmp_path):
    db_path = tmp_path / "migrate2.db"
    init_db(str(db_path))
    engine = get_engine()
    with engine.begin() as conn:
        cols = {r[1] for r in conn.execute(text("PRAGMA table_info(tasks)")).fetchall()}
    assert "cancel_requested" in cols