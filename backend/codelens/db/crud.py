"""基础 CRUD 封装。

重点：
- create_finding 强制校验 evidence_id 非空，缺失直接抛 ValueError，
  保证“无证据不得落库为正式结论”这一硬性约束。
- P1 扩展：create_task 支持 task_type；新增知识库文档与 4 类专项任务结果 CRUD。
"""
import json
import uuid
from typing import Optional

from sqlalchemy import select, update, func
from sqlalchemy.orm import Session

from codelens.db.clock import utcnow

from codelens.models.orm import (
    Project,
    Task,
    Subtask,
    ToolCall,
    Finding,
    Evidence,
    Report,
    KnowledgeDocument,
    CodeMindNote,
    ExperimentOutline,
    MeetingAnalyzeResult,
    RiskPredictResult,
    TaskEvent,
    Notification,
)
from codelens.models.enums import TaskStatus, FindingSeverity, TaskType


def _uuid() -> str:
    return str(uuid.uuid4())


def normalize_task_type(task_type) -> str:
    """把 task_type 归一为 TaskType 枚举值（小写下划线）。

    兼容传入 TaskType 成员、'code_review' 值、以及历史脏数据 'TaskType.CODE_REVIEW'。
    """
    if isinstance(task_type, TaskType):
        return task_type.value
    s = str(task_type or "").strip()
    if s.startswith("TaskType."):
        s = s[len("TaskType."):].lower()
    try:
        return TaskType(s).value
    except ValueError:
        return s


def create_project(
    session: Session,
    name: str,
    root_path: str,
    description: Optional[str] = None,
    language: Optional[str] = None,
) -> Project:
    """新建项目。"""
    project = Project(id=_uuid(), name=name, root_path=root_path,
                      description=description, language=language)
    session.add(project)
    session.commit()
    session.refresh(project)
    return project


def list_projects(session: Session) -> list[Project]:
    """列出全部项目（按创建时间倒序）。"""
    return session.query(Project).order_by(Project.created_at.desc()).all()


def create_task(
    session: Session,
    project_id: str,
    goal: str,
    task_type: str = TaskType.CODE_REVIEW.value,
) -> Task:
    """新建任务，初始状态 queued。

    task_type 默认普通代码审查（code_review）；P1 专项任务传入对应 TaskType 值。
    写入前统一归一为枚举值（小写下划线），避免 'TaskType.CODE_REVIEW' 脏数据。
    """
    task = Task(id=_uuid(), project_id=project_id, goal=goal,
                status=TaskStatus.QUEUED, task_type=normalize_task_type(task_type))
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


def create_evidence(
    session: Session,
    task_id: str,
    file_path: str,
    line_start: int,
    line_end: int,
    snippet_hash: str,
    snippet_text: Optional[str] = None,
) -> Evidence:
    """新建证据。"""
    ev = Evidence(id=_uuid(), task_id=task_id, file_path=file_path,
                  line_start=line_start, line_end=line_end,
                  snippet_hash=snippet_hash, snippet_text=snippet_text)
    session.add(ev)
    session.commit()
    session.refresh(ev)
    return ev


def create_finding(
    session: Session,
    task_id: str,
    evidence_id: str,
    title: str,
    description: str,
    severity: FindingSeverity = FindingSeverity.MEDIUM,
    is_assumption: bool = False,
) -> Finding:
    """新建问题结论。

    硬性约束：evidence_id 必填且非空，否则抛 ValueError。
    """
    if not evidence_id or not str(evidence_id).strip():
        raise ValueError("evidence_id 必填且非空：无合法证据不得落库为正式结论")
    finding = Finding(id=_uuid(), task_id=task_id, evidence_id=evidence_id,
                      title=title, description=description, severity=severity,
                      is_assumption=is_assumption)
    session.add(finding)
    session.commit()
    session.refresh(finding)
    return finding


def get_task_with_findings(session: Session, task_id: str) -> Optional[Task]:
    """查询任务及其结论与证据（用于报告生成）。"""
    return session.query(Task).filter(Task.id == task_id).first()


# ======================== 知识库文档 CRUD（私有知识库底层支撑） ========================
def create_knowledge_document(
    session: Session,
    title: str,
    content: str,
    outline: Optional[str] = None,
    project_id: Optional[str] = None,
    source_type: str = "manual",
    doc_version: Optional[str] = None,
    doc_type: str = "manual",
    source_project_id: Optional[str] = None,
    status: str = "ready",
    generated_task_id: Optional[str] = None,
    tags: Optional[list[str]] = None,
    tag_colors: Optional[dict] = None,
) -> KnowledgeDocument:
    """新建知识库文档。"""
    doc = KnowledgeDocument(
        id=_uuid(), project_id=project_id or None, title=title.strip(),
        content=content, outline=outline, source_type=source_type,
        doc_version=doc_version, doc_type=doc_type,
        source_project_id=source_project_id, status=status,
        generated_task_id=generated_task_id,
        tags=json.dumps(tags or [], ensure_ascii=False),
        tag_colors=json.dumps(tag_colors or {}, ensure_ascii=False),
    )
    session.add(doc)
    session.commit()
    session.refresh(doc)
    return doc


def get_knowledge_document(session: Session, doc_id: str) -> Optional[KnowledgeDocument]:
    """按 ID 获取单篇知识文档。"""
    return session.get(KnowledgeDocument, doc_id)


def list_knowledge_documents(
    session: Session, project_id: Optional[str] = None
) -> list[KnowledgeDocument]:
    """列出知识文档（可按项目过滤，按创建时间倒序）。"""
    q = session.query(KnowledgeDocument)
    if project_id:
        q = q.filter(KnowledgeDocument.project_id == project_id)
    return q.order_by(KnowledgeDocument.created_at.desc()).all()


def delete_knowledge_document(session: Session, doc_id: str) -> bool:
    """删除知识文档，返回是否存在并删除。"""
    doc = session.get(KnowledgeDocument, doc_id)
    if not doc:
        return False
    session.delete(doc)
    session.commit()
    return True


def search_knowledge_documents(
    session: Session, query: str, project_id: Optional[str] = None, limit_docs: int = 5
) -> list[dict]:
    """按关键词召回知识文档，返回作为 Agent 辅助上下文的前若干条。

    简单关键词命中打分（标题命中 3 分、正文命中 2 分），供 P1 任务读取私有知识库作为输入。
    """
    if not query.strip():
        return []
    docs = list_knowledge_documents(session, project_id)
    ql = query.lower()
    scored = []
    for d in docs:
        # P2-01：历史乱码/解析失败文档不参与检索召回
        if getattr(d, "status", "ready") == "failed":
            continue
        score = 0
        if ql in d.title.lower():
            score += 3
        if ql in d.content.lower():
            score += 2
        if score > 0:
            snippet = d.content[:160]
            scored.append({
                "doc_id": d.id, "title": d.title, "score": score,
                "snippet": snippet, "doc_type": d.doc_type,
            })
    scored.sort(key=lambda x: -x["score"])
    return scored[:limit_docs]


# ======================== P1 专项任务结果 CRUD ========================
def create_code_mind_note(
    session: Session,
    task_id: str,
    project_id: str,
    content: str,
    outline: str,
    evidence_refs: list[dict],
    knowledge_doc_refs: list[str],
) -> CodeMindNote:
    """新建代码思维流程笔记结果。"""
    note = CodeMindNote(
        id=_uuid(), task_id=task_id, project_id=project_id,
        content=content, outline=outline,
        evidence_refs=json.dumps(evidence_refs, ensure_ascii=False),
        knowledge_doc_refs=json.dumps(knowledge_doc_refs, ensure_ascii=False),
    )
    session.add(note)
    session.commit()
    session.refresh(note)
    return note


def get_code_mind_note_by_task(session: Session, task_id: str) -> Optional[CodeMindNote]:
    return session.query(CodeMindNote).filter(CodeMindNote.task_id == task_id).first()


def create_experiment_outline(
    session: Session,
    task_id: str,
    project_id: str,
    source_file_id: Optional[str],
    outline_content: str,
    knowledge_points: list,
    evidence_refs: list[dict],
) -> ExperimentOutline:
    """新建实验文档知识提纲结果。"""
    obj = ExperimentOutline(
        id=_uuid(), task_id=task_id, project_id=project_id,
        source_file_id=source_file_id, outline_content=outline_content,
        knowledge_points=json.dumps(knowledge_points, ensure_ascii=False),
        evidence_refs=json.dumps(evidence_refs, ensure_ascii=False),
    )
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj


def get_experiment_outline_by_task(session: Session, task_id: str) -> Optional[ExperimentOutline]:
    return session.query(ExperimentOutline).filter(ExperimentOutline.task_id == task_id).first()


def create_meeting_result(
    session: Session,
    task_id: str,
    project_id: str,
    source_file_id: Optional[str],
    requirements: list,
    todos: list,
    risks: list,
    evidence_refs: list[dict],
) -> MeetingAnalyzeResult:
    """新建会议纪要解析结果。"""
    obj = MeetingAnalyzeResult(
        id=_uuid(), task_id=task_id, project_id=project_id,
        source_file_id=source_file_id,
        requirements=json.dumps(requirements, ensure_ascii=False),
        todos=json.dumps(todos, ensure_ascii=False),
        risks=json.dumps(risks, ensure_ascii=False),
        evidence_refs=json.dumps(evidence_refs, ensure_ascii=False),
    )
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj


def get_meeting_result_by_task(session: Session, task_id: str) -> Optional[MeetingAnalyzeResult]:
    return session.query(MeetingAnalyzeResult).filter(MeetingAnalyzeResult.task_id == task_id).first()


def create_risk_result(
    session: Session,
    task_id: str,
    project_id: str,
    risk_level: str,
    risks: list,
    evidence_refs: list[dict],
) -> RiskPredictResult:
    """新建项目风险预测结果。"""
    obj = RiskPredictResult(
        id=_uuid(), task_id=task_id, project_id=project_id,
        risk_level=risk_level,
        risks=json.dumps(risks, ensure_ascii=False),
        evidence_refs=json.dumps(evidence_refs, ensure_ascii=False),
    )
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj


def get_risk_result_by_task(session: Session, task_id: str) -> Optional[RiskPredictResult]:
    return session.query(RiskPredictResult).filter(RiskPredictResult.task_id == task_id).first()

# ======================== 统一任务状态机（N-01 / P1-01 取消竞态修复） ========================
# 设计思想：以数据库条件更新作为“执行权/终态”的唯一仲裁，禁止依赖 ORM 内存对象状态。
# 所有状态转换都通过带 WHERE status=... 的原子 UPDATE 完成，rowcount 决定是否抢到。


def try_acquire_execution(session: Session, task_id: str) -> bool:
    """原子地抢占执行权：仅当任务仍为 queued 时置 running，返回是否抢占成功。

    后台/同步执行入口必须先调用本函数；rowcount==0 说明任务已被取消或已被其它执行者接管，
    调用方应直接放弃执行（不跑流水线、不落任何 finding/evidence/report）。
    """
    res = session.execute(
        update(Task)
        .where(Task.id == task_id, Task.status == TaskStatus.QUEUED)
        .values(status=TaskStatus.RUNNING, started_at=utcnow())
    )
    session.commit()
    # 让会话中的陈旧对象（如旧 status=queued）失效，后续 get 取到数据库真实值
    session.expire_all()
    return res.rowcount == 1


def finalize_task(
    session: Session, task_id: str, status: TaskStatus, error_message: Optional[str] = None
) -> bool:
    """条件写入终态：仅当当前状态不是 cancelled 时生效，返回是否写入成功。

    这是防止“已取消任务被后台覆盖为 succeeded/partial_success”的关键保护：
    一旦取消落库（status=cancelled），任何终态写入都会因 WHERE status != cancelled 不命中而失败，
    调用方据 rowcount==0 回滚本次已落库的半成品并结束。
    """
    values: dict = {"status": status, "finished_at": utcnow()}
    if error_message is not None:
        values["error_message"] = error_message
    # 写非 cancelled 终态时，额外要求“尚未请求取消”，封死取消与终态写入之间的最后窗口；
    # 写 cancelled 终态时不做该约束（取消本就会把 cancel_requested 置 1）。
    conditions = [Task.id == task_id, Task.status != TaskStatus.CANCELLED]
    if status != TaskStatus.CANCELLED:
        conditions.append(Task.cancel_requested == False)  # noqa: E712 - SQLAlchemy 布尔列比较
    res = session.execute(update(Task).where(*conditions).values(**values))
    session.commit()
    session.expire_all()
    if res.rowcount == 1:
        _record_notification(session, task_id, status)
    return res.rowcount == 1


def request_cancel(session: Session, task_id: str) -> str:
    """请求取消任务，返回结果码。

    - queue_cancelled：queued 任务直接置 cancelled（原子 UPDATE）
    - running_marked ：running 任务置 cancel_requested=1，由流水线在检查点终止
    - not_cancellable：已终态或无运行态可取消
    - not_found      ：任务不存在
    """
    task = session.get(Task, task_id)
    if not task:
        return "not_found"
    if task.status == TaskStatus.QUEUED:
        res = session.execute(
            update(Task)
            .where(Task.id == task_id, Task.status == TaskStatus.QUEUED)
            .values(status=TaskStatus.CANCELLED, cancel_requested=True, finished_at=utcnow())
        )
        session.commit()
        session.expire_all()
        # P1-05：排队态取消同样是终态，须写入服务端通知（与 finalize_task 同一落地口径）
        if res.rowcount == 1:
            _record_notification(session, task_id, TaskStatus.CANCELLED)
        return "queued_cancelled" if res.rowcount == 1 else "not_cancellable"
    if task.status == TaskStatus.RUNNING:
        res = session.execute(
            update(Task)
            .where(Task.id == task_id, Task.status == TaskStatus.RUNNING)
            .values(cancel_requested=True)
        )
        session.commit()
        session.expire_all()
        return "running_marked" if res.rowcount == 1 else "not_cancellable"
    return "not_cancellable"


def is_cancel_requested(session: Session, task_id: str) -> bool:
    """直接查列读取取消标记（绕过 identity map，避免陈旧对象）。

    调用方应传入独立新会话，以读到其它线程/请求已提交的最新增 cancel 状态。
    """
    row = session.execute(select(Task.cancel_requested).where(Task.id == task_id)).first()
    return bool(row[0]) if row is not None else False


def cleanup_task_artifacts(session: Session, task_id: str) -> None:
    """删除某任务本次已落库的全部半成品（tool_call/report/finding/evidence/subtask）。

    取消命中后调用，保证“取消后不再残留任何 finding/evidence/report”。
    按外键依赖顺序删除：tool_calls → reports → findings → evidences → subtasks。
    """
    sub_ids = [r[0] for r in session.execute(select(Subtask.id).where(Subtask.task_id == task_id)).all()]
    if sub_ids:
        session.query(ToolCall).filter(ToolCall.subtask_id.in_(sub_ids)).delete(synchronize_session=False)
    session.query(Report).filter(Report.task_id == task_id).delete(synchronize_session=False)
    session.query(Finding).filter(Finding.task_id == task_id).delete(synchronize_session=False)
    session.query(Evidence).filter(Evidence.task_id == task_id).delete(synchronize_session=False)
    session.query(Subtask).filter(Subtask.task_id == task_id).delete(synchronize_session=False)
    session.commit()


# ======================== 任务事件流水（N-05 事件游标增量推送） ========================
def append_task_event(session: Session, task_id: str, type: str, payload: Optional[dict] = None) -> TaskEvent:
    """向任务事件流水追加一条事件，seq 在任务内自增（1 起）。

    T3：为 (task_id, seq) 建立唯一索引。并发下若用「SELECT MAX+1 后再 INSERT」会撞车，
    这里改为单条原子 SQL「INSERT ... SELECT COALESCE(MAX(seq),0)+1」，读写在同一条语句内完成
    （SQLite 写锁串行，后到者读到最新 seq），并保留冲突重试（最多 3 次）兜底，保证 seq 唯一且连续。
    """
    from sqlalchemy import text as _text
    from sqlalchemy.exc import IntegrityError

    ev_id = _uuid()
    payload_json = json.dumps(payload or {}, ensure_ascii=False)
    created_at = str(utcnow())
    last_err: Optional[Exception] = None
    for _ in range(3):
        try:
            session.execute(
                _text(
                    "INSERT INTO task_events (id, task_id, seq, type, payload, created_at) "
                    "SELECT :id, :task_id, COALESCE(MAX(seq), 0) + 1, :type, :payload, :created_at "
                    "FROM task_events WHERE task_id = :task_id"
                ),
                {
                    "id": ev_id, "task_id": task_id, "type": type,
                    "payload": payload_json, "created_at": created_at,
                },
            )
            session.commit()
            return session.get(TaskEvent, ev_id)
        except IntegrityError as e:  # 唯一冲突兜底重试
            session.rollback()
            last_err = e
            continue
    if last_err is not None:
        raise last_err
    raise RuntimeError("append_task_event 重试耗尽且无异常记录")


def list_task_events_after(session: Session, task_id: str, after_seq: int = 0) -> list[TaskEvent]:
    """读取 seq > after_seq 的事件（按 seq 升序），用于 SSE 增量续传。"""
    return (
        session.query(TaskEvent)
        .filter(TaskEvent.task_id == task_id, TaskEvent.seq > after_seq)
        .order_by(TaskEvent.seq.asc())
        .all()
    )

# ======================== 通知中心（P1-6）========================
_STATUS_NOTIFY = {
    TaskStatus.SUCCEEDED: ("success", "任务完成"),
    TaskStatus.PARTIAL_SUCCESS: ("warning", "任务部分成功"),
    TaskStatus.FAILED: ("error", "任务失败"),
    TaskStatus.CANCELLED: ("warning", "任务已取消"),
}


def _record_notification(session: Session, task_id: str, status: TaskStatus) -> None:
    """任务终态写入通知中心（服务端存储，跨会话可读）。"""
    level, title = _STATUS_NOTIFY.get(status, ("info", "任务状态更新"))
    task = session.get(Task, task_id)
    goal = (task.goal[:40] if task and task.goal else task_id[:8])
    session.add(Notification(
        id=_uuid(), task_id=task_id, level=level, title=title,
        description=f"{goal}", is_read=False,
    ))
    session.commit()