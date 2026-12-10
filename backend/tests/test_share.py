"""P0-2 报告分享令牌测试：签发 / 只读访问 / 撤销(410) / 无效令牌(404)。"""
import pytest
from fastapi.testclient import TestClient

from codelens.api.main import create_app
from codelens.db.init_db import init_db


@pytest.fixture(scope="module", autouse=True)
def _init():
    init_db()


def _make_terminal_task(client):
    pid = client.post("/api/projects", data={"name": "分享项目"}).json()["id"]
    client.post(
        f"/api/projects/{pid}/files",
        files=[("files", ("a.py", b'import os\npassword = "x"\n', "text/x-python"))],
    )
    return client.post("/api/tasks", data={"project_id": pid, "goal": "审查"}).json()["id"]


def test_share_create_access_revoke():
    client = TestClient(create_app())
    tid = _make_terminal_task(client)

    r = client.post(f"/api/tasks/{tid}/share")
    assert r.status_code == 200
    token = r.json()["token"]
    assert token and r.json()["url"].startswith(f"/share/report/{tid}")

    # 只读访问（服务端校验通过）
    g = client.get(f"/api/share/{token}")
    assert g.status_code == 200
    body = g.json()
    assert body["readonly"] is True
    assert body["report"]["summary"] is not None

    # 撤销后访问返回 410
    d = client.delete(f"/api/tasks/{tid}/share")
    assert d.status_code == 200
    g2 = client.get(f"/api/share/{token}")
    assert g2.status_code == 410


def test_share_invalid_token_returns_404():
    client = TestClient(create_app())
    assert client.get("/api/share/not-a-real-token-xyz").status_code == 404