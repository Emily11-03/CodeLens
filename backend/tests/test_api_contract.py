"""API 契约测试（P1-11 / P0-1）：
- POST /tasks 的 JSON vs Form 契约（JSON→422，Form→200）
- 专项任务、报告、指标、diff、取消、归档、知识库 CRUD 的核心状态码
把关键契约固化为可执行文档，防止回归。
"""
import io

import pytest
from fastapi.testclient import TestClient

from codelens.api.main import create_app
from codelens.config import settings


@pytest.fixture(scope="module")
def client():
    app = create_app()
    return TestClient(app)


@pytest.fixture()
def project_id(client):
    resp = client.post("/api/projects", data={"name": "契约测试项目", "description": "desc", "language": "python"})
    assert resp.status_code == 200
    return resp.json()["id"]


def _upload_py(client, project_id):
    files = [("files", ("app.py", b'import os\npassword = "secret"\nprint(1)\n', "text/x-python"))]
    r = client.post(f"/api/projects/{project_id}/files", files=files)
    assert r.status_code == 200


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_task_json_returns_422(client, project_id):
    """JSON 请求体应被拒绝（后端声明为 Form 参数）。"""
    r = client.post("/api/tasks", json={"project_id": project_id, "goal": "x"})
    assert r.status_code == 422


def test_create_task_form_returns_200(client, project_id):
    """multipart/form-data 应返回 200，且 task_type 为枚举值 code_review（P1-1）。"""
    r = client.post("/api/tasks", data={"project_id": project_id, "goal": "审查硬编码密钥"})
    assert r.status_code == 200
    body = r.json()
    assert body["task_type"] == "code_review"
    assert "id" in body


def test_task_detail_and_report(client, project_id):
    _upload_py(client, project_id)
    task_id = client.post("/api/tasks", data={"project_id": project_id, "goal": "审查"}).json()["id"]
    assert client.get(f"/api/tasks/{task_id}").status_code == 200
    assert client.get(f"/api/tasks/{task_id}/report").status_code == 200


def test_task_not_found(client):
    assert client.get("/api/tasks/not-exist").status_code == 404
    assert client.post("/api/tasks/not-exist/cancel").status_code == 404


def test_metrics_structure(client, project_id):
    _upload_py(client, project_id)
    task_id = client.post("/api/tasks", data={"project_id": project_id, "goal": "审查"}).json()["id"]
    r = client.get(f"/api/tasks/{task_id}/metrics")
    assert r.status_code == 200
    m = r.json()
    for k in ("evidence_locatable_rate", "reproducibility_rate",
              "false_positive_suppression", "raw_alerts", "data_source"):
        assert k in m
    # T2：bandit 未安装时 raw_alerts=0（显式 tool_unavailable，不伪造告警），
    # 误报抑制率不可计算（None）；若环境装有 bandit 且产生告警则为 0~1 有效值。
    if m["raw_alerts"] > 0:
        assert 0.0 <= m["false_positive_suppression"] <= 1.0
    else:
        assert m["false_positive_suppression"] is None
    assert m["data_source"] == "degrade"


def test_archive_task(client, project_id):
    task_id = client.post("/api/tasks", data={"project_id": project_id, "goal": "归档测试"}).json()["id"]
    r = client.post(f"/api/tasks/{task_id}/archive", json={"archived": True})
    assert r.status_code == 200
    assert r.json()["archived"] is True


def test_cancel_terminal_task_returns_400(client, project_id):
    task_id = client.post("/api/tasks", data={"project_id": project_id, "goal": "取消测试"}).json()["id"]
    # 同步模式下任务已终态，取消应返回 400
    assert client.post(f"/api/tasks/{task_id}/cancel").status_code == 400


def test_special_task_mind_note(client, project_id):
    r = client.post("/api/tasks/mind-note", data={"project_id": project_id, "goal": "生成笔记"})
    assert r.status_code == 200
    task_id = r.json()["id"]
    assert r.json()["task_type"] == "code_mind_note"
    assert client.get(f"/api/knowledge/mind-note/{task_id}").status_code == 200


def test_special_task_risk_predict(client, project_id):
    r = client.post("/api/tasks/risk-predict", data={"project_id": project_id, "goal": "风险预测"})
    assert r.status_code == 200
    assert r.json()["task_type"] == "risk_predict"


def test_knowledge_crud(client):
    r = client.post("/api/knowledge/documents", data={"title": "规范文档", "content": "这是一段内部规范文本内容"})
    assert r.status_code == 200
    doc_id = r.json()["id"]
    assert client.get("/api/knowledge/documents").status_code == 200
    assert client.get(f"/api/knowledge/documents/{doc_id}").status_code == 200
    assert client.get("/api/knowledge/search", params={"q": "规范"}).status_code == 200
    assert client.delete(f"/api/knowledge/documents/{doc_id}").status_code == 200
    assert client.get(f"/api/knowledge/documents/{doc_id}").status_code == 404


def test_knowledge_reject_binary_content(client):
    """P1-8：二进制文件头（PK\\x03\\x04）内容应被拒绝。"""
    r = client.post("/api/knowledge/documents", data={"title": "坏文档", "content": "PK\x03\x04garbage"})
    assert r.status_code == 400


def test_docx_extraction_and_binary_reject(client, project_id):
    """P1-8：.docx 抽取正文成功；.png 被拒绝。"""
    import docx
    buf = io.BytesIO()
    d = docx.Document()
    d.add_paragraph("实验目的：验证文档抽取管线")
    d.save(buf)
    r = client.post(
        "/api/tasks/exp-outline",
        data={"project_id": project_id, "goal": "提纲"},
        files=[("file", ("lab.docx", buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))],
    )
    assert r.status_code == 200
    r2 = client.post(
        "/api/tasks/meeting-parse",
        data={"project_id": project_id},
        files=[("file", ("x.png", b"\x89PNG\r\n\x1a\n", "image/png"))],
    )
    assert r2.status_code == 400


def test_diff_returns_none_when_no_history(client, project_id):
    task_id = client.post("/api/tasks", data={"project_id": project_id, "goal": "首个任务"}).json()["id"]
    r = client.get(f"/api/tasks/{task_id}/diff")
    assert r.status_code == 200
    # 同类型仅此一个任务，无历史可比对
    assert r.json().get("diff", "missing") is None