"""T3 健壮性测试。

覆盖：
- SSE 超时（WORKSWARM_TIMEOUT+60）时若任务未终态，至少推送 snapshot 且不发 done；
- 终态任务 SSE 以 snapshot + done 收尾（done 携带终态 status）；
- task_events (task_id, seq) 唯一约束 + 并发追加重试，不产生重复 seq；
- 流水线异常终态也会清理 artifacts（无 finding/evidence/report 残留）。
"""
import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from codelens.api.main import create_app
from codelens.config import settings
from codelens.db.init_db import init_db, create_session
from codelens.db import crud
from codelens.models.orm import Task, Finding, Evidence, Report
from codelens.models.enums import TaskStatus


@pytest.fixture(scope="module", autouse=True)
def _ensure_db():
    init_db()


def _client():
    return TestClient(create_app())


def test_sse_timeout_pushes_snapshot_without_done(monkeypatch, tmp_path):
    """任务未终态时流超时：推 snapshot 但不发 done（前端需继续兜底轮询）。"""
    monkeypatch.setattr(settings, "WORKSWARM_TIMEOUT", -60)  # 阈值归零 → 立即超时
    client = _client()
    s = create_session()
    try:
        p = crud.create_project(s, "SSE超时项目", str(tmp_path))
        t = crud.create_task(s, p.id, "goal")
        tid = t.id  # 停留在 queued（非终态）
    finally:
        s.close()

    with client.stream("GET", f"/api/tasks/{tid}/events") as r:
        body = "".join(chunk for chunk in r.iter_text())

    assert '"type": "snapshot"' in body
    assert '"timed_out": true' in body
    assert '"type": "done"' not in body


def test_sse_terminal_ends_with_snapshot_and_done(tmp_path):
    """终态任务 SSE 以 snapshot + done 收尾，done 携带终态 status。"""
    client = _client()
    pid = client.post("/api/projects", data={"name": "SSE终态项目"}).json()["id"]
    client.post(
        f"/api/projects/{pid}/files",
        files=[("files", ("app.py", b'import os\nAPI_KEY = "sk-abc123secret"\n', "text/x-python"))],
    )
    tid = client.post("/api/tasks", data={"project_id": pid, "goal": "审查硬编码"}).json()["id"]

    with client.stream("GET", f"/api/tasks/{tid}/events") as r:
        body = "".join(chunk for chunk in r.iter_text())

    assert '"type": "snapshot"' in body
    assert '"type": "done"' in body
    assert '"status": "succeeded"' in body or '"status": "partial_success"' in body


def test_append_task_event_concurrent_unique(tmp_path):
    """并发追加事件：(task_id, seq) 唯一且连续，无重复。"""
    s = create_session()
    try:
        p = crud.create_project(s, "事件并发项目", str(tmp_path))
        t = crud.create_task(s, p.id, "goal")
        tid = t.id
    finally:
        s.close()

    n_workers, per_worker = 6, 5

    def worker(i):
        for j in range(per_worker):
            ss = create_session()
            try:
                crud.append_task_event(ss, tid, "stage", {"i": i, "j": j})
            finally:
                ss.close()

    with ThreadPoolExecutor(max_workers=n_workers) as ex:
        list(ex.map(worker, range(n_workers)))

    s = create_session()
    try:
        events = crud.list_task_events_after(s, tid, 0)
    finally:
        s.close()
    seqs = sorted(e.seq for e in events)
    total = n_workers * per_worker
    assert len(seqs) == total, f"事件总数应为 {total}，实际 {len(seqs)}"
    assert seqs == list(range(1, total + 1)), f"seq 应唯一且连续，实际 {seqs}"


def test_exception_terminal_cleans_artifacts(monkeypatch, tmp_path):
    """流水线异常终态：任务 failed 且无 finding/evidence/report 残留。"""
    from codelens.api import routes

    monkeypatch.setattr(routes.settings, "TASK_SYNC_MODE", False)
    (tmp_path / "app.py").write_text('import os\nAPI_KEY = "sk-abc123secret"\n', encoding="utf-8")

    s = create_session()
    try:
        p = crud.create_project(s, "异常清理项目", str(tmp_path))
        t = crud.create_task(s, p.id, "审查硬编码")
        tid = t.id

        def _boom(*args, **kwargs):
            # 在证据/结论已落库之后抛异常，验证异常分支会清理半成品
            raise RuntimeError("模拟报告阶段异常")

        monkeypatch.setattr(routes, "_generate_report", _boom)
        routes._execute_code_review(s, s.get(Task, tid))

        s.expire_all()
        tk = s.get(Task, tid)
        assert tk.status == TaskStatus.FAILED
        assert s.query(Finding).filter(Finding.task_id == tid).count() == 0
        assert s.query(Evidence).filter(Evidence.task_id == tid).count() == 0
        assert s.query(Report).filter(Report.task_id == tid).count() == 0
    finally:
        s.close()