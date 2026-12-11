"""T1 并发稳定性测试。

覆盖：
- 连接池容量已按 T1 要求放大（pool_size>=20 / max_overflow>=40 / pool_timeout<=15 / pre_ping）。
- 多线程并发创建并执行审查任务：无异常（等价于无 500 / 无 QueuePool 超时），
  且全部任务进入预期终态（空项目无源码 → 无核验失败 → succeeded）。

默认并发 15；如需 30 并发压测，可设置环境变量 CODELENS_CONCURRENCY=30。
"""
import os
from concurrent.futures import ThreadPoolExecutor

import pytest

from codelens.db.init_db import init_db, create_session, get_engine
from codelens.db import crud
from codelens.models.orm import Task
from codelens.models.enums import TaskStatus
from codelens.api import routes

TERMINAL = {
    TaskStatus.SUCCEEDED, TaskStatus.PARTIAL_SUCCESS,
    TaskStatus.FAILED, TaskStatus.CANCELLED,
}


@pytest.fixture(scope="module", autouse=True)
def _ensure_db():
    """确保共享测试库已建表（含 task_events）。"""
    init_db()


def test_pool_config_applied():
    """T1：连接池参数须显式放大并开启 pre_ping。"""
    pool = get_engine().pool
    assert pool.size() >= 20, f"pool_size 应 >=20，实际 {pool.size()}"
    assert pool._max_overflow >= 40, f"max_overflow 应 >=40，实际 {pool._max_overflow}"
    assert pool._timeout <= 15, f"pool_timeout 应 <=15，实际 {pool._timeout}"
    assert pool._pre_ping is True, "pre_ping 应开启"


def test_concurrent_task_creation_no_pool_exhaustion(tmp_path):
    """并发创建/执行任务：无异常、无连接池超时、全部进入 succeeded 终态。"""
    n = int(os.environ.get("CODELENS_CONCURRENCY", "15"))

    s = create_session()
    try:
        proj = crud.create_project(s, "并发热点项目", str(tmp_path))
        pid = proj.id
    finally:
        s.close()

    errors: list[str] = []

    def worker(i: int):
        ss = create_session()
        try:
            t = crud.create_task(ss, pid, f"并发审查目标-{i}")
            routes._execute_code_review(ss, ss.get(Task, t.id))
            return t.id
        except Exception as e:  # noqa: BLE001 - 记录后统一断言
            errors.append(f"worker-{i}: {e!r}")
            return None
        finally:
            ss.close()

    with ThreadPoolExecutor(max_workers=n) as ex:
        ids = list(ex.map(worker, range(n)))

    assert not errors, f"{n} 并发执行出现异常: {errors[:5]}"
    assert all(ids), "存在未成功创建/执行的任务"

    s = create_session()
    try:
        statuses = []
        for tid in ids:
            tk = s.get(Task, tid)
            statuses.append(tk.status if tk else None)
        assert all(st in TERMINAL for st in statuses), f"存在非终态任务: {set(statuses)}"
        # 空项目目录无源码 → 无核验失败项 → 全 succeeded
        assert all(st == TaskStatus.SUCCEEDED for st in statuses), f"终态异常: {set(statuses)}"
    finally:
        s.close()