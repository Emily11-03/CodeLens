"""P1 安全与完整性修复的回归测试（v6.0 阶段1）。

覆盖：
- P1-01：zip 批量上传时，包内 .docx/.pdf 抽取为 .extracted.txt 进入审查文件列表；纯二进制成员被过滤；
          含 `../` 的越界成员不得写到项目目录之外。
- P1-02：空项目文件列表返回空数组；root_path 越界时拒绝访问，避免泄露后端工作目录。
"""
import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from codelens.api.main import create_app
from codelens.db.init_db import init_db, create_session
from codelens.models.orm import Project


@pytest.fixture(scope="module", autouse=True)
def _ensure_db():
    init_db()


def _make_project(client, name="P1 项目"):
    return client.post("/api/projects", data={"name": name}).json()["id"]


def _docx_bytes(text="需求：禁止硬编码密钥"):
    import docx

    buf = io.BytesIO()
    d = docx.Document()
    d.add_paragraph(text)
    d.save(buf)
    return buf.getvalue()


def _make_zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in members:
            zf.writestr(name, content)
    return buf.getvalue()


def test_zip_extracts_docx_into_reviewable_text():
    """P1-01：zip 内含 docx 时抽取为 .extracted.txt；纯二进制成员被过滤。"""
    client = TestClient(create_app())
    pid = _make_project(client, "zip 抽取项目")
    payload = _make_zip([
        ("app.py", b'import os\npassword = "x"\nprint(1)\n'),
        ("docs/需求.docx", _docx_bytes()),
        ("logo.png", b"\x89PNG\r\n\x1a\n\x00\x00fake"),
    ])
    r = client.post(
        f"/api/projects/{pid}/uploadzip",
        files=[("file", ("bundle.zip", payload, "application/zip"))],
    )
    assert r.status_code == 200
    body = r.json()
    # docx 被抽取为可审查正文
    assert "docs/需求.docx" in body["extracted_docs"]
    assert "docs/需求.extracted.txt" in body["saved"]
    assert "app.py" in body["saved"]
    # 图片属二进制，被过滤不落盘
    assert "logo.png" in body["skipped_binary"]

    files = client.get(f"/api/projects/{pid}/files").json()["files"]
    assert "docs/需求.extracted.txt" in files
    assert "app.py" in files
    assert "logo.png" not in files


def test_zip_rejects_zip_slip_member():
    """P1-01：zip 内 `../` 越界成员不会被写到项目目录之外。"""
    client = TestClient(create_app())
    pid = _make_project(client, "zip-slip 项目")
    payload = _make_zip([
        ("ok.txt", b"hello"),
        ("../evil.txt", b"should-not-escape"),
    ])
    r = client.post(
        f"/api/projects/{pid}/uploadzip",
        files=[("file", ("bundle.zip", payload, "application/zip"))],
    )
    assert r.status_code == 200
    body = r.json()
    assert all("evil" not in name for name in body["saved"])
    files = client.get(f"/api/projects/{pid}/files").json()["files"]
    assert all("evil" not in name for name in files)


def test_empty_project_files_returns_empty():
    """P1-02：未上传文件的空项目，文件列表必须为空，不得回退到后端工作目录。"""
    client = TestClient(create_app())
    pid = _make_project(client, "空项目")
    r = client.get(f"/api/projects/{pid}/files")
    assert r.status_code == 200
    assert r.json()["files"] == []


def test_project_files_rejects_out_of_bounds_root():
    """P1-02：root_path 被指向上传目录之外时，文件列表接口拒绝访问并返回明确错误。"""
    client = TestClient(create_app())
    pid = _make_project(client, "越界项目")
    s = create_session()
    try:
        p = s.get(Project, pid)
        p.root_path = str(Path.cwd())
        s.commit()
    finally:
        s.close()
    r = client.get(f"/api/projects/{pid}/files")
    assert r.status_code == 400