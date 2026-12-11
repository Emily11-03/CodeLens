"""P3 生产化与事件闭环修复回归测试（v6.0 阶段3）。

覆盖：
- P2-10：开启鉴权后分享只读端点按令牌放行（有效 200 / 无效 404），写操作仍受保护（无 token 401）。
- N-01：多链接管理（列出 / 按链接撤销）；过期令牌定期清理。
- N-02：通知按级别过滤。
"""
import uuid
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from codelens.api.main import create_app
from codelens.api.routes import purge_expired_shares
from codelens.config import settings
from codelens.db.clock import utcnow
from codelens.db.init_db import init_db, create_session
from codelens.models.orm import Notification, ShareToken


@pytest.fixture(scope="module", autouse=True)
def _ensure_db():
    init_db()


def _project_with_task(client, name="P3 项目"):
    pid = client.post("/api/projects", data={"name": name}).json()["id"]
    client.post(
        f"/api/projects/{pid}/files",
        files=[("files", ("a.py", b"x = 1\n", "text/x-python"))],
    )
    tid = client.post("/api/tasks", data={"project_id": pid, "goal": "审查"}).json()["id"]
    return pid, tid


def test_p2_10_auth_share_exempt_write_protected(monkeypatch):
    """P2-10：鉴权开启后分享只读按令牌放行；写操作仍 401。"""
    client = TestClient(create_app())
    _, tid = _project_with_task(client, "鉴权矩阵项目")
    token = client.post(f"/api/tasks/{tid}/share", json={"expires_hours": 1}).json()["token"]

    monkeypatch.setattr(settings, "AUTH_ENABLED", True)
    monkeypatch.setattr(settings, "API_TOKEN", "secret")

    # 分享只读：有效令牌 200（豁免全局鉴权），无效令牌 404（放行但令牌无效，不是 401）
    assert client.get(f"/api/share/{token}").status_code == 200
    assert client.get("/api/share/invalid-token-xyz").status_code == 404

    # 写操作 / 读通知未带 token → 401
    assert client.post("/api/projects", data={"name": "x"}).status_code == 401
    assert client.get("/api/notifications").status_code == 401

    # 携带正确 token 的写操作 → 200
    ok = client.post("/api/projects", data={"name": "x"}, headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200


def test_n01_multi_link_list_and_revoke_single():
    """N-01：同一任务可保留多个链接，并可按链接单独撤销。"""
    client = TestClient(create_app())
    _, tid = _project_with_task(client, "多链接项目")
    client.post(f"/api/tasks/{tid}/share", json={"expires_hours": 1})
    client.post(f"/api/tasks/{tid}/share", json={"expires_hours": 2})

    ls = client.get(f"/api/tasks/{tid}/shares").json()
    active_ids = [i["id"] for i in ls["items"] if i["active"]]
    assert len(active_ids) >= 2

    r = client.delete(f"/api/tasks/{tid}/shares/{active_ids[0]}")
    assert r.status_code == 200

    ls2 = client.get(f"/api/tasks/{tid}/shares").json()
    by_id = {i["id"]: i for i in ls2["items"]}
    assert by_id[active_ids[0]]["revoked"] is True
    assert by_id[active_ids[1]]["active"] is True


def test_n01_purge_expired_shares():
    """N-01：过期分享令牌在清理时被删除，有效令牌保留。"""
    s = create_session()
    try:
        now = utcnow()
        expired = ShareToken(id=str(uuid.uuid4()), task_id="t-none", token_hash="h-expired",
                             expires_at=now - timedelta(days=1), revoked=False, access_count=0)
        valid = ShareToken(id=str(uuid.uuid4()), task_id="t-none", token_hash="h-valid",
                           expires_at=now + timedelta(days=1), revoked=False, access_count=0)
        s.add_all([expired, valid])
        s.commit()
        eid, vid = expired.id, valid.id
        deleted = purge_expired_shares(s)
        assert deleted >= 1
        s.expire_all()  # bulk delete 用 synchronize_session=False，需让会话重新查询
        assert s.get(ShareToken, eid) is None
        assert s.get(ShareToken, vid) is not None
    finally:
        s.close()


def test_n02_notification_filter_by_level():
    """N-02：通知接口按 level 过滤返回正确子集。"""
    client = TestClient(create_app())
    s = create_session()
    try:
        s.add(Notification(id=str(uuid.uuid4()), title="成功通知", level="success"))
        s.add(Notification(id=str(uuid.uuid4()), title="错误通知", level="error"))
        s.commit()
    finally:
        s.close()

    succ = client.get("/api/notifications", params={"level": "success"}).json()["items"]
    assert len(succ) >= 1
    assert all(i["level"] == "success" for i in succ)

    err = client.get("/api/notifications", params={"level": "error"}).json()["items"]
    assert len(err) >= 1
    assert all(i["level"] == "error" for i in err)