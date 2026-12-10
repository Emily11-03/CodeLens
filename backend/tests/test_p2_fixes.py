"""P2 一致性与可信度修复回归测试（v6.0 阶段2）。

覆盖：
- P2-01：删除单条通知后持久化，刷新/轮询不再复活。
"""
import uuid

import pytest
from fastapi.testclient import TestClient

from codelens.api.main import create_app
from codelens.db.init_db import init_db, create_session
from codelens.models.orm import Notification


@pytest.fixture(scope="module", autouse=True)
def _ensure_db():
    init_db()


def test_delete_single_notification_persists():
    """P2-01：删除单条通知后，列表接口不再返回该条。"""
    client = TestClient(create_app())
    s = create_session()
    try:
        nid = str(uuid.uuid4())
        s.add(Notification(id=nid, title="测试通知", level="info", description="desc"))
        s.commit()
    finally:
        s.close()

    before = client.get("/api/notifications").json()["items"]
    assert any(i["id"] == nid for i in before)

    r = client.delete(f"/api/notifications/{nid}")
    assert r.status_code == 200

    after = client.get("/api/notifications").json()["items"]
    assert all(i["id"] != nid for i in after)