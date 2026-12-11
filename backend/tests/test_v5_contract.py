"""v5.0 新增契约测试：上传抽取、SSE 续传、分享统计、批量接口、排队取消通知。

覆盖方案条目：
- P1-01 SSE 断线续传（after / Last-Event-ID 游标）
- P1-06 docx/pdf 进入项目文件后抽取为可审查文本
- N-3 批量发起任务 / 批量标签 / 批量删除
- N-4 分享自定义有效期与访问统计
- P1-05 排队态取消同样写入服务端通知
"""
import json

import pytest
from fastapi.testclient import TestClient

from codelens.api.main import create_app
from codelens.db.init_db import init_db, create_session
from codelens.db import crud
from codelens.models.orm import Notification
from codelens.models.enums import TaskStatus


@pytest.fixture(scope="module", autouse=True)
def _ensure_db():
    init_db()


def _make_project(client, name="v5 项目"):
    return client.post("/api/projects", data={"name": name}).json()["id"]


def _upload_code(client, pid):
    client.post(
        f"/api/projects/{pid}/files",
        files=[("files", ("app.py", b'import os\npassword = "x"\nprint(1)\n', "text/x-python"))],
    )


def test_upload_docx_extracts_reviewable_text():
    """.docx 上传后应抽取为 .extracted.txt 并进入文件列表（P1-06）。"""
    import docx
    import io

    client = TestClient(create_app())
    pid = _make_project(client, "docx 项目")
    buf = io.BytesIO()
    d = docx.Document()
    d.add_paragraph("需求：禁止硬编码密钥")
    d.save(buf)
    r = client.post(
        f"/api/projects/{pid}/files",
        files=[("files", ("需求.docx", buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))],
    )
    assert r.status_code == 200
    body = r.json()
    assert "需求.docx" in body["extracted_docs"]
    assert "需求.extracted.txt" in body["saved"]

    files = client.get(f"/api/projects/{pid}/files").json()["files"]
    assert "需求.extracted.txt" in files


def test_sse_resume_after_cursor_skips_consumed_events():
    """给定 after 游标后，SSE 只推送游标之后的事件（P1-01）。"""
    client = TestClient(create_app())
    pid = _make_project(client, "SSE 续传项目")
    _upload_code(client, pid)
    tid = client.post("/api/tasks", data={"project_id": pid, "goal": "审查"}).json()["id"]

    s = create_session()
    try:
        events = crud.list_task_events_after(s, tid, 0)
    finally:
        s.close()
    assert len(events) >= 3
    mid = events[1].seq

    received = []
    with client.stream("GET", f"/api/tasks/{tid}/events", params={"after": mid}) as resp:
        assert resp.status_code == 200
        for line in resp.iter_lines():
            if line.startswith("data: "):
                received.append(json.loads(line[len("data: "):]))
    seqs = [e["seq"] for e in received if isinstance(e.get("seq"), int)]
    assert seqs, "应至少收到一条带 seq 的事件"
    assert all(seq > mid for seq in seqs)
    assert received[-1]["type"] == "done"
    assert any(e["type"] == "snapshot" for e in received)


def test_share_custom_expiry_and_access_stats():
    """分享支持自定义有效期，并在只读访问后累计访问次数（N-4）。"""
    client = TestClient(create_app())
    pid = _make_project(client, "分享统计项目")
    _upload_code(client, pid)
    tid = client.post("/api/tasks", data={"project_id": pid, "goal": "审查"}).json()["id"]

    r = client.post(f"/api/tasks/{tid}/share", json={"expires_hours": 1})
    assert r.status_code == 200
    token = r.json()["token"]
    assert r.json()["expires_hours"] == 1

    info = client.get(f"/api/tasks/{tid}/share").json()
    assert info["active"] is True
    assert info["access_count"] == 0

    assert client.get(f"/api/share/{token}").status_code == 200
    info2 = client.get(f"/api/tasks/{tid}/share").json()
    assert info2["access_count"] == 1
    assert info2["last_accessed_at"] is not None
    assert info2["remaining_seconds"] > 0

    bad = client.post(f"/api/tasks/{tid}/share", json={"expires_hours": 9999})
    assert bad.status_code == 400


def test_batch_knowledge_tags_persist_and_delete():
    """批量打标签一次请求持久化；批量删除一次请求完成（N-3）。"""
    client = TestClient(create_app())
    ids = []
    for i in range(2):
        r = client.post("/api/knowledge/documents",
                        data={"title": f"批量文档{i}", "content": "内容"})
        assert r.status_code == 200
        ids.append(r.json()["id"])

    r = client.patch("/api/knowledge/documents/batch",
                     json={"ids": ids, "tags": ["安全", "规范"], "tag_colors": {"安全": "danger"}})
    assert r.status_code == 200
    assert set(r.json()["updated"]) == set(ids)

    for did in ids:
        doc = client.get(f"/api/knowledge/documents/{did}").json()
        assert "安全" in doc["tags"] and "规范" in doc["tags"]
        assert doc["tag_colors"]["安全"] == "danger"

    r2 = client.post("/api/knowledge/documents/batch-delete", json={"ids": ids})
    assert r2.status_code == 200
    assert set(r2.json()["deleted"]) == set(ids)
    assert client.get(f"/api/knowledge/documents/{ids[0]}").status_code == 404


def test_batch_create_and_delete_tasks():
    """批量发起任务返回明细；批量删除一次请求完成（N-3）。"""
    client = TestClient(create_app())
    p1 = _make_project(client, "批量项目A")
    p2 = _make_project(client, "批量项目B")

    r = client.post("/api/tasks/batch",
                    data={"project_ids": f"{p1},{p2}", "goal": "批量审查"})
    assert r.status_code == 200
    created = r.json()["created"]
    assert len(created) == 2
    assert r.json()["failed"] == []

    ids = [c["task_id"] for c in created]
    r2 = client.post("/api/tasks/batch-delete", json={"ids": ids})
    assert r2.status_code == 200
    assert set(r2.json()["deleted"]) == set(ids)
    assert client.get(f"/api/tasks/{ids[0]}").status_code == 404


def test_queued_cancel_writes_notification():
    """排队态取消属于终态，应写入服务端通知（P1-05）。"""
    s = create_session()
    try:
        p = crud.create_project(s, "通知项目", ".")
        t = crud.create_task(s, p.id, "排队取消")
        assert crud.request_cancel(s, t.id) == "queued_cancelled"
        cnt = s.query(Notification).filter(Notification.task_id == t.id).count()
        assert cnt == 1
        assert s.get(type(t), t.id).status == TaskStatus.CANCELLED
    finally:
        s.close()