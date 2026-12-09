"""任务A 单元测试：数据模型与 CRUD。

重点用例：缺失 evidence_id 的 Finding 无法落库（硬性约束）。
"""
import os
import tempfile

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from codelens.models.orm import Base, Project, Task, Finding, Evidence
from codelens.models.enums import TaskStatus, FindingSeverity
from codelens.db.crud import (
    create_project,
    create_task,
    create_evidence,
    create_finding,
)


@pytest.fixture()
def session():
    """每个测试用临时库。"""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{path}", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)
    s = SessionLocal()
    yield s
    s.close()
    engine.dispose()  # 释放文件句柄后再删除（Windows 文件锁）
    try:
        os.remove(path)
    except OSError:
        pass


def test_task_status_enum_fixed():
    """任务状态枚举固定六态。"""
    values = {s.value for s in TaskStatus}
    assert values == {
        "queued", "running", "partial_success",
        "succeeded", "failed", "cancelled",
    }


def test_create_project_and_task(session):
    """项目与任务可正常创建，任务初始状态为 queued。"""
    p = create_project(session, name="demo", root_path="/tmp/demo")
    t = create_task(session, project_id=p.id, goal="审查安全风险")
    assert t.status == TaskStatus.QUEUED
    assert t.project_id == p.id


def test_finding_without_evidence_id_rejected(session):
    """硬性约束：缺失 evidence_id 的 Finding 无法落库。"""
    p = create_project(session, name="demo", root_path="/tmp/demo")
    t = create_task(session, project_id=p.id, goal="审查")
    # 不创建证据，直接尝试落库结论
    with pytest.raises(ValueError, match="evidence_id"):
        create_finding(
            session,
            task_id=t.id,
            evidence_id="",   # 空 evidence_id
            title="未绑定证据的结论",
            description="不应落库",
        )


def test_finding_with_valid_evidence_ok(session):
    """有合法 evidence_id 的 Finding 可正常落库。"""
    p = create_project(session, name="demo", root_path="/tmp/demo")
    t = create_task(session, project_id=p.id, goal="审查")
    ev = create_evidence(
        session, task_id=t.id, file_path="src/a.py",
        line_start=1, line_end=1, snippet_hash="x" * 64,
    )
    f = create_finding(
        session, task_id=t.id, evidence_id=ev.id,
        title="硬编码密钥", description="第1行存在硬编码密钥",
        severity=FindingSeverity.HIGH,
    )
    assert f.evidence_id == ev.id
    assert f.is_assumption is False


def test_finding_evidence_id_none_rejected(session):
    """evidence_id 为 None 也应被拒绝。"""
    p = create_project(session, name="demo", root_path="/tmp/demo")
    t = create_task(session, project_id=p.id, goal="审查")
    with pytest.raises(ValueError):
        create_finding(
            session, task_id=t.id, evidence_id=None,
            title="x", description="y",
        )