"""任务状态机 / 取消竞态 / SSE 事件契约测试（P1-01 / N-01 / N-05 / P1-02）。

覆盖：
- finalize_task 在“已请求取消”后不得把运行任务覆盖为成功态（取消竞态核心）
- 运行中取消落在落库之前时，最终为 cancelled 且不残留任何 Finding/Evidence/Report
- SSE 事件的 subtask 字段同时包含 order 与 order_index（契约一致）
"""
import json

import pytest
from fastapi.testclient import TestClient

from codelens.api.main import create_app
from codelens.db.init_db import init_db, create_session
from codelens.db import crud
from codelens.models.orm import Task, Finding, Evidence, Report
from codelens.models.enums import TaskStatus


@pytest.fixture(scope="module", autouse=True)
def _ensure_db():
    """确保共享测试库已建表（含 task_events）。"""
    init_db()


def test_finalize_blocks_non_cancel_status_after_cancel_request():
    """运行任务被请求取消后，写入 succeeded 必须失败；写 cancelled 才生效。"""
    s = create_session()
    try:
        p = crud.create_project(s, "状态机项目", ".")
        t = crud.create_task(s, p.id, "goal")
        assert crud.try_acquire_execution(s, t.id) is True  # queued -> running
        assert crud.request_cancel(s, t.id) == "running_marked"  # running -> cancel_requested=1
        # 已被请求取消 → 成功终态写入必须失败，避免被覆盖
        assert crud.finalize_task(s, t.id, TaskStatus.SUCCEEDED) is False
        s.expire_all()
        assert s.get(Task, t.id).status == TaskStatus.RUNNING
        # 取消终态可以写入
        assert crud.finalize_task(s, t.id, TaskStatus.CANCELLED) is True
        s.expire_all()
        assert s.get(Task, t.id).status == TaskStatus.CANCELLED
    finally:
        s.close()


def test_try_acquire_fails_when_not_queued():
    """非 queued 任务无法再次抢占执行权（幂等/防重复执行）。"""
    s = create_session()
    try:
        p = crud.create_project(s, "抢锁项目", ".")
        t = crud.create_task(s, p.id, "goal")
        assert crud.try_acquire_execution(s, t.id) is True
        assert crud.try_acquire_execution(s, t.id) is False  # 已 running，再次抢占失败
    finally:
        s.close()


def test_cancel_before_persist_leaves_no_artifacts(monkeypatch):
    """取消落在结果落库之前：最终 cancelled 且无 Finding/Evidence/Report 残留。"""
    from codelens.api import routes

    s = create_session()
    try:
        p = crud.create_project(s, "取消项目", ".")
        t = crud.create_task(s, p.id, "goal")
        task_id = t.id

        real_collect = routes.workswarm_adapter.collect_result

        def fake_collect(run_id, project_root, *args, **kwargs):
            # 模拟“运行中收到取消请求”：在收集完成、落库之前把任务标记为取消
            s2 = create_session()
            try:
                crud.request_cancel(s2, task_id)
            finally:
                s2.close()
            return real_collect(run_id, project_root)

        monkeypatch.setattr(routes.workswarm_adapter, "collect_result", fake_collect)
        routes._execute_code_review(s, s.get(Task, task_id))

        s.expire_all()
        task = s.get(Task, task_id)
        assert task.status == TaskStatus.CANCELLED
        assert s.query(Finding).filter(Finding.task_id == task_id).count() == 0
        assert s.query(Evidence).filter(Evidence.task_id == task_id).count() == 0
        assert s.query(Report).filter(Report.task_id == task_id).count() == 0
    finally:
        s.close()


def test_task_events_contract():
    """任务事件流水契约（P1-02/N-05）：
    - subtask 事件同时包含 order 与 order_index（同值）
    - 阶段级 stage 事件 ≥ 4（能看到分阶段推进，而非一次性快照）
    """
    client = TestClient(create_app())
    pid = client.post("/api/projects", data={"name": "SSE契约项目"}).json()["id"]
    client.post(
        f"/api/projects/{pid}/files",
        files=[("files", ("app.py", b'import os\npassword = "x"\nprint(1)\n', "text/x-python"))],
    )
    tid = client.post("/api/tasks", data={"project_id": pid, "goal": "审查"}).json()["id"]

    s = create_session()
    try:
        events = crud.list_task_events_after(s, tid, 0)
    finally:
        s.close()

    subtask_events = [json.loads(e.payload) for e in events if e.type == "subtask"]
    assert subtask_events, "应至少写入一条 subtask 事件"
    for p in subtask_events:
        assert "order" in p and "order_index" in p
        assert p["order"] == p["order_index"]

    stage_events = [e for e in events if e.type == "stage"]
    assert len(stage_events) >= 4, f"阶段事件应 ≥4，实际 {len(stage_events)}"

def test_cancel_storm_no_residual_findings(monkeypatch):
    """U-03 取消压测：连续 100 次「创建即取消」，取消后 Finding/Evidence/Report 增量为 0，
    且终态恒为 cancelled，绝不被覆盖为成功态。"""
    from codelens.api import routes

    s = create_session()
    try:
        p = crud.create_project(s, "取消压测项目", ".")
        real_collect = routes.workswarm_adapter.collect_result
        leaks = 0
        runs = 100
        for i in range(runs):
            t = crud.create_task(s, p.id, f"storm-{i}")
            task_id = t.id

            def fake_collect(run_id, project_root, *args, _tid=task_id, **kwargs):
                # 在结果落库之前注入取消请求（模拟运行中取消）
                s2 = create_session()
                try:
                    crud.request_cancel(s2, _tid)
                finally:
                    s2.close()
                return real_collect(run_id, project_root)

            monkeypatch.setattr(routes.workswarm_adapter, "collect_result", fake_collect)
            routes._execute_code_review(s, s.get(Task, task_id))

            s.expire_all()
            tk = s.get(Task, task_id)
            f_cnt = s.query(Finding).filter(Finding.task_id == task_id).count()
            e_cnt = s.query(Evidence).filter(Evidence.task_id == task_id).count()
            r_cnt = s.query(Report).filter(Report.task_id == task_id).count()
            if tk.status != TaskStatus.CANCELLED or (f_cnt + e_cnt + r_cnt) != 0:
                leaks += 1

        assert leaks == 0, f"{runs} 次创建即取消中出现 {leaks} 次残留/非 cancelled"
    finally:
        s.close()