"""FastAPI 路由与业务编排（任务C + 文档要求扩展功能）。

接口轮廓：
  /api/projects                      GET/POST
  /api/projects/{id}/files           POST(上传)/GET
  /api/projects/{id}/uploadzip       POST(zip解压)
  /api/tasks                         POST/GET
  /api/tasks/{id}                    GET
  /api/tasks/{id}/events             GET(SSE 事件流)
  /api/tasks/{id}/report             GET
  /api/tasks/{id}/report/export      GET(导出JSON)
  /api/tasks/{id}/metrics            GET(三个指标)
  /api/tasks/{id}/diff               GET(跨版本diff, ?compare_to=)
  /api/knowledge/documents           GET/POST
  /api/knowledge/documents/{id}      DELETE
  /api/knowledge/search              GET
  /api/workswarm/callback            POST

业务核心链路：任务提交→适配层下发→收集结果→证据核验批量校验→
  全通过=succeeded，部分失败=partial_success→生成九段式报告。
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import secrets
import uuid
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Body, Depends, File, Form, Header, HTTPException, Request, UploadFile, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from codelens.config import settings
from codelens.db.clock import utcnow
from codelens.db.init_db import get_session, init_db, create_session
from codelens.db.crud import (
    create_project,
    create_task,
    list_projects,
    # 知识库
    create_knowledge_document,
    get_knowledge_document,
    list_knowledge_documents,
    delete_knowledge_document,
    search_knowledge_documents,
    # P1 专项任务结果
    create_code_mind_note,
    get_code_mind_note_by_task,
    create_experiment_outline,
    get_experiment_outline_by_task,
    create_meeting_result,
    get_meeting_result_by_task,
    create_risk_result,
    get_risk_result_by_task,
    # 统一任务状态机 + 事件流水（P1-01 / N-01 / N-05）
    try_acquire_execution,
    finalize_task,
    request_cancel,
    is_cancel_requested,
    cleanup_task_artifacts,
    append_task_event,
    list_task_events_after,
)
from codelens.models.orm import (
    Project, Task, Subtask, ToolCall, Finding, Evidence, Report, KnowledgeDocument,
    CodeMindNote, ExperimentOutline, MeetingAnalyzeResult, RiskPredictResult,
    ShareToken, Notification, TaskEvent,
)
from codelens.models.enums import TaskStatus, FindingSeverity, TaskType
from codelens.api.serializers import (  # M-3/P2-8：序列化与 SSE 拼装唯一实现
    _json_default, _sse,
    _parse_dt, _safe_json,
    _project_dict, _task_dict, _task_detail_dict, _count_project_files,
    _finding_dict, _finding_diff_item, _evidence_dict, _knowledge_dict, _report_dict,
    _code_mind_note_dict, _experiment_outline_dict, _meeting_result_dict, _risk_result_dict,
)
from codelens.adapters import workswarm_adapter, WorkSwarmResult, FindingDTO, RequirementMappingDTO
from codelens.verifier.evidence_verifier import verify_evidence_batch
# M-01：共享常量/纯辅助迁移至 api/common.py；报告 / 知识库 / 分享逻辑迁移至 services/*
from codelens.api.common import (
    BINARY_EXTS,
    DOC_EXTRACTABLE_EXTS,
    _extract_document_text,
    _validate_document_upload,
    _is_within,
    _store_single_file,
    _hash_token,
)
from codelens.services.report_service import compute_metrics, compute_diff
from codelens.services.share_service import (
    list_shares as svc_list_shares,
    revoke_single_share as svc_revoke_single_share,
    purge_expired_shares,
)
from codelens.services.knowledge_service import search_documents, generate_outline as _generate_outline

logger = logging.getLogger(__name__)


def _verify_token(request: Request, authorization: Optional[str] = Header(None)) -> None:
    """P2-2 / P2-10：可选 Bearer Token 鉴权。AUTH_ENABLED=false 直接放行（答辩免鉴权）。

    分享只读端点（GET /api/share/{token}）按令牌有效性放行：令牌校验在端内完成，
    即使开启鉴权也允许匿名凭链接只读访问；写操作仍受全局鉴权保护。
    """
    if not settings.AUTH_ENABLED:
        return
    if request.method == "GET" and request.url.path.startswith(f"{settings.API_PREFIX}/share/"):
        return
    expected = f"Bearer {settings.API_TOKEN}" if settings.API_TOKEN else None
    if not expected or authorization != expected:
        raise HTTPException(status_code=401, detail="未授权：缺少或错误的访问令牌")


router = APIRouter(dependencies=[Depends(_verify_token)])



# ======================== 项目 ========================
@router.get("/projects")
def get_projects(session: Session = Depends(get_session)) -> list[dict]:
    return [_project_dict(p) for p in list_projects(session)]


@router.post("/projects")
def post_project(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    language: Optional[str] = Form(None),
    session: Session = Depends(get_session),
) -> dict:
    p = create_project(session, name=name, root_path="", description=description, language=language)
    return _project_dict(p)


@router.post("/projects/{project_id}/files")
async def post_project_files(
    project_id: str,
    files: list[UploadFile] = File(...),
    session: Session = Depends(get_session),
) -> dict:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    project_dir = settings.UPLOAD_DIR / project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    saved, skipped_binary, skipped_oversize, extracted_docs = [], [], [], []
    for f in files:
        data = await f.read()
        base = Path(f.filename or "").name  # 单文件按 basename 落盘（与历史行为一致）
        status, stored = _store_single_file(project_dir, base, data)
        if status == "saved":
            saved.append(stored)
        elif status == "extracted":
            saved.append(stored)
            extracted_docs.append(f.filename)
        elif status == "skipped_oversize":
            skipped_oversize.append(f.filename)
        else:
            skipped_binary.append(f.filename)

    project.root_path = str(project_dir)
    session.commit()
    return {"project_id": project_id, "saved": saved,
            "skipped_binary": skipped_binary, "skipped_oversize": skipped_oversize,
            "extracted_docs": extracted_docs}


@router.post("/projects/{project_id}/uploadzip")
async def post_project_zip(
    project_id: str,
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> dict:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    data = await file.read()
    if len(data) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="压缩包超出大小限制")

    project_dir = settings.UPLOAD_DIR / project_id
    project_dir.mkdir(parents=True, exist_ok=True)
    zip_path = project_dir / "upload.zip"
    zip_path.write_bytes(data)

    extracted = 0
    saved, skipped_binary, skipped_oversize, extracted_docs = [], [], [], []
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.namelist():
                if member.endswith("/"):
                    continue  # 目录条目，跳过
                try:
                    content = zf.read(member)
                except Exception:  # noqa: BLE001 - 损坏成员按跳过处理
                    skipped_binary.append(member)
                    continue
                # P1-01：复用单文件上传的白名单校验与文本抽取管线，
                # 包内 .docx/.pdf 会被抽取为 .extracted.txt，避免需求/规范文档被原样落盘、审查依据被静默丢弃。
                status, stored = _store_single_file(project_dir, member, content)
                if status == "saved":
                    saved.append(stored)
                    extracted += 1
                elif status == "extracted":
                    saved.append(stored)
                    extracted_docs.append(member)
                    extracted += 1
                elif status == "skipped_oversize":
                    skipped_oversize.append(member)
                else:
                    skipped_binary.append(member)
    except zipfile.BadZipFile as e:
        raise HTTPException(status_code=400, detail="非法 zip 文件") from e
    finally:
        zip_path.unlink(missing_ok=True)

    project.root_path = str(project_dir)
    session.commit()
    return {"project_id": project_id, "extracted_files": extracted, "saved": saved,
            "extracted_docs": extracted_docs, "skipped_binary": skipped_binary,
            "skipped_oversize": skipped_oversize}


@router.get("/projects/{project_id}/files")
def get_project_files(project_id: str, session: Session = Depends(get_session)) -> dict:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    # P1-02：空项目（root_path 为空）不得回退到进程工作目录，否则会把后端源码/数据库文件名当项目文件泄露出去。
    raw_root = (project.root_path or "").strip()
    if not raw_root:
        return {"project_id": project_id, "files": []}
    root = Path(raw_root).resolve()
    # P1-02：项目根必须落在本项目的上传子目录内，拒绝越界路径（`..` 穿越 / 绝对路径注入）。
    expected_root = settings.UPLOAD_DIR / project_id
    if not _is_within(root, expected_root):
        raise HTTPException(status_code=400, detail="项目根路径非法：不在允许的上传目录内")
    if not root.is_dir():
        return {"project_id": project_id, "files": []}
    files = [str(p.relative_to(root)).replace("\\", "/")
             for p in root.rglob("*") if p.is_file()]
    return {"project_id": project_id, "files": files}


# ======================== 任务 ========================
@router.get("/tasks")
def get_tasks(
    project_id: Optional[str] = None,
    include_archived: bool = False,
    session: Session = Depends(get_session),
) -> list[dict]:
    q = session.query(Task)
    if project_id:
        q = q.filter(Task.project_id == project_id)
    # 默认不返回归档任务；显式 include_archived=true 时全部返回（向后兼容：老调用不收归档）
    if not include_archived:
        q = q.filter(Task.archived == False)  # noqa: E712 - SQLAlchemy 布尔列比较
    return [_task_dict(t) for t in q.order_by(Task.created_at.desc()).all()]


@router.post("/tasks")
def post_task(
    background_tasks: BackgroundTasks,
    project_id: str = Form(...),
    goal: str = Form(...),
    demo_tamper: bool = Form(False),
    session: Session = Depends(get_session),
) -> dict:
    """创建审查任务（P1-3）。

    默认：创建立即返回 queued，由后台任务执行完整闭环（SSE/轮询可观测 queued→running→终态）。
    当 CODELENS_TASK_SYNC_MODE=true 时退化为同步执行（便于测试与回退），直接返回终态任务。
    """
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    task = create_task(session, project_id=project_id, goal=goal)
    if settings.TASK_SYNC_MODE:
        _execute_code_review(session, task, demo_tamper=demo_tamper)
        return _task_dict(session.get(Task, task.id))

    # 异步入队：立即返回 queued，后台线程执行
    background_tasks.add_task(_run_code_review_bg, task.id, demo_tamper)
    return _task_dict(task)


@router.post("/tasks/batch")
def post_tasks_batch(
    background_tasks: BackgroundTasks,
    project_ids: str = Form(...),
    goal: str = Form(...),
    session: Session = Depends(get_session),
) -> dict:
    """批量发起审查（N-3）：一次请求创建多个任务，返回成功/失败明细，供前端展示失败清单。"""
    ids = [x.strip() for x in (project_ids or "").split(",") if x.strip()]
    if not ids:
        raise HTTPException(status_code=400, detail="project_ids 不能为空")
    if not (goal or "").strip():
        raise HTTPException(status_code=400, detail="审查目标不能为空")
    created, failed = [], []
    for pid in ids:
        if not session.get(Project, pid):
            failed.append({"project_id": pid, "reason": "项目不存在"})
            continue
        t = create_task(session, project_id=pid, goal=goal)
        try:
            if settings.TASK_SYNC_MODE:
                _execute_code_review(session, t)
            else:
                background_tasks.add_task(_run_code_review_bg, t.id)
            created.append({"project_id": pid, "task_id": t.id})
        except Exception as e:  # noqa: BLE001 - 单项失败不影响其余项目，返回失败明细
            failed.append({"project_id": pid, "task_id": t.id, "reason": str(e)})
    return {"created": created, "failed": failed}


def _task_cancelled(task_id: str) -> bool:
    """用独立新会话读取取消标记，避免读到陈旧 ORM 对象（P1-01）。"""
    s = create_session()
    try:
        return is_cancel_requested(s, task_id)
    finally:
        s.close()


def _emit_event(task_id: str, etype: str, payload: dict) -> None:
    """在独立会话中追加一条任务事件，供 SSE 增量推送（N-05）。"""
    s = create_session()
    try:
        append_task_event(s, task_id, etype, payload)
    finally:
        s.close()


def _run_code_review_bg(task_id: str, demo_tamper: bool = False) -> None:
    """后台执行代码审查流水线（独立会话），任何异常仅落库为 failed，不抛出到 HTTP。"""
    session = create_session()
    try:
        task = session.get(Task, task_id)
        if not task:
            return
        _execute_code_review(session, task, demo_tamper=demo_tamper)
    except Exception:  # noqa: BLE001 - 后台任务兜底
        logger.exception("后台任务执行失败: %s", task_id)
        try:
            s2 = create_session()
            try:
                finalize_task(s2, task_id, TaskStatus.FAILED, "后台执行异常")
            finally:
                s2.close()
        except Exception:  # noqa: BLE001
            pass
    finally:
        session.close()


def _execute_code_review(session: Session, task: Task, demo_tamper: bool = False) -> None:
    """执行代码审查完整闭环（同步/后台共用）。

    P1-01/N-01：以 try_acquire_execution 原子抢占执行权；阶段间用独立会话检查取消标记；
    终态以 finalize_task 条件写入（WHERE status != cancelled）。取消一旦命中即清理本次半成品，
    并保证不会被后台覆盖为 succeeded/partial_success。
    N-05：每个阶段写 task_events 事件，供 SSE 按 seq 游标增量推送。
    """
    task_id = task.id
    project = session.get(Project, task.project_id)
    project_root = project.root_path

    # 原子抢占执行权：仅 queued→running 成功才执行；已被取消/占用则直接退出（不跑流水线）
    if not try_acquire_execution(session, task_id):
        return
    _emit_event(task_id, "task_status", {"task_id": task_id, "status": TaskStatus.RUNNING.value})
    _emit_event(task_id, "stage", {"stage": "running", "label": "任务开始运行"})

    def _finish_cancelled() -> None:
        cleanup_task_artifacts(session, task_id)
        finalize_task(session, task_id, TaskStatus.CANCELLED)
        _emit_event(task_id, "task_status", {"task_id": task_id, "status": TaskStatus.CANCELLED.value})
        _emit_event(task_id, "stage", {"stage": "cancelled", "label": "任务已取消，已清理半成品"})

    try:
        run_id = workswarm_adapter.dispatch_task(task_id, project_root, task.goal)
        # T2：把 goal 与篡改演示开关传入适配层，由真实本地分析产出结论；
        # dispatch/collect 前已完成前置 commit，不持有长事务连接（T1）。
        result = workswarm_adapter.collect_result(
            run_id, project_root, goal=task.goal, demo_tamper=demo_tamper
        )
        if _task_cancelled(task_id):
            _finish_cancelled()
            return
        _emit_event(task_id, "stage", {"stage": "collected", "label": "平台结果收集完成"})

        _persist_subtasks_and_toolcalls(session, task_id, result)
        # subtask 事件同时携带 order 与 order_index（P1-02 契约统一）
        for st in session.query(Subtask).filter(Subtask.task_id == task_id).all():
            _emit_event(task_id, "subtask", {
                "id": st.id, "title": st.title, "status": st.status,
                "order": st.order_index, "order_index": st.order_index,
            })
        if _task_cancelled(task_id):
            _finish_cancelled()
            return

        evidence_map = _persist_evidences_and_findings(session, task_id, result, project_root)
        for f in session.query(Finding).filter(Finding.task_id == task_id).all():
            _emit_event(task_id, "finding", {
                "id": f.id, "title": f.title, "severity": f.severity,
                "is_assumption": bool(f.is_assumption), "evidence_id": f.evidence_id,
            })
        if _task_cancelled(task_id):
            _finish_cancelled()
            return
        _emit_event(task_id, "stage", {"stage": "evidences_persisted", "label": "证据与结论落库完成"})

        check_items = [
            {"evidence_id": ev_id, "file_path": ev.file_path,
             "line_start": ev.line_start, "line_end": ev.line_end,
             "snippet_hash": ev.snippet_hash}
            for ev_id, ev in evidence_map.items()
        ]
        verdicts = verify_evidence_batch(check_items, project_root=project_root)
        if _task_cancelled(task_id):
            _finish_cancelled()
            return

        passed_count, failed_count = 0, 0
        for v in verdicts:
            ev = session.get(Evidence, v["evidence_id"])
            if not ev:
                continue
            ev.checked = True
            ev.check_passed = (v["status"] == "PASSED")
            ev.check_reason = v["reason"]
            if ev.check_passed:
                passed_count += 1
            else:
                failed_count += 1
                for f in session.query(Finding).filter(Finding.evidence_id == ev.id).all():
                    f.is_assumption = True
        session.commit()
        _emit_event(task_id, "stage", {
            "stage": "verified", "label": f"证据核验完成（通过 {passed_count} / 失败 {failed_count}）",
        })

        # 计算并条件写入终态；cancelled 已命中则 finalize 返回 False → 清理半成品并返回
        if failed_count == 0:
            new_status, err = TaskStatus.SUCCEEDED, None
        elif passed_count > 0:
            new_status, err = TaskStatus.PARTIAL_SUCCESS, None
        else:
            new_status, err = TaskStatus.FAILED, "全部证据核验失败"
        if not finalize_task(session, task_id, new_status, err):
            _finish_cancelled()
            return
        _emit_event(task_id, "task_status", {"task_id": task_id, "status": new_status.value})

        # 报告生成前最后再检查一次取消
        if _task_cancelled(task_id):
            _finish_cancelled()
            return
        _generate_report(session, task_id, result)
        session.commit()
        _emit_event(task_id, "stage", {"stage": "report_ready", "label": "九段式报告生成完成"})
    except Exception as e:
        logger.exception("任务执行失败")
        # T3-3：异常终态也清理本次半成品，避免残留 finding/evidence/report（与取消路径一致）
        cleanup_task_artifacts(session, task_id)
        finalize_task(session, task_id, TaskStatus.FAILED, str(e))
        _emit_event(task_id, "stage", {"stage": "failed", "label": "任务执行失败", "error": str(e)})
        if settings.TASK_SYNC_MODE:
            raise HTTPException(status_code=500, detail=f"任务执行失败: {e}") from e


@router.get("/tasks/{task_id}")
def get_task(task_id: str, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return _task_detail_dict(task)


@router.post("/tasks/{task_id}/cancel")
def cancel_task(task_id: str, session: Session = Depends(get_session)) -> dict:
    """取消任务（仅 queued / running 可取消）。

    P1-01：用原子条件更新实现取消，杜绝“取消后仍被后台覆盖为成功态”的竞态：
    - queued：原子置为 cancelled（UPDATE ... WHERE status='queued'）；
    - running：原子置 cancel_requested=1（UPDATE ... WHERE status='running'），
      后台流水线在阶段间用独立会话读取该标记，随后清理半成品并写 cancelled 终态。
    """
    result = request_cancel(session, task_id)
    if result == "not_found":
        raise HTTPException(status_code=404, detail="任务不存在")
    if result == "not_cancellable":
        raise HTTPException(status_code=400, detail="仅排队中/运行中的任务可取消")
    session.expire_all()
    task = session.get(Task, task_id)
    return _task_dict(task)


@router.post("/tasks/{task_id}/archive")
def archive_task(
    task_id: str,
    archived: bool = Body(True, embed=True),
    session: Session = Depends(get_session),
) -> dict:
    """归档 / 取消归档任务（增量字段 archived，默认列表不展示归档项）。"""
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    task.archived = bool(archived)
    session.commit()
    return _task_dict(task)


@router.get("/tasks/{task_id}/events")
def get_task_events(
    task_id: str,
    request: Request,
    after: int = 0,

) -> StreamingResponse:
    """SSE 事件流（P1-02 / N-05）：基于 task_events 流水按 seq 游标增量推送。

    事件 schema（字段名固定，前端据此解析）：
      stage:       {type, seq, stage, label, ...}
      task_status: {type, seq, task_id, status}
      subtask:     {type, seq, id, title, status, order, order_index}
      tool_call:   {type, seq, ...}
      finding:     {type, seq, id, title, severity, is_assumption, evidence_id}
      snapshot:    {type, ...完整任务详情}（终态后发送一次，前端据此停止轮询）
      done:        {type}（流结束）
    生成器按 0.4s 轮询 task_events 做增量（每次独立会话），任务进入终态且事件读完后
    推送 snapshot + done。同步模式下任务在连接前已终态：先推送全部已写事件，再 snapshot + done。
    subtask 事件同时携带 order 与 order_index（同值），与详情接口字段对齐。
    """
    # T1：SSE 长连接不使用请求级 Session（否则整条流期间占用一个池连接），
    # 仅用短生命周期会话做存在性检查；后续轮询一律 create_session() 每轮关闭。
    _chk = create_session()
    try:
        task = _chk.get(Task, task_id)
    finally:
        _chk.close()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # P1-01：断线续传游标。EventSource 自动重连会带 Last-Event-ID；手动重连时前端改用 ?after=。
    # 两者取较大值作为游标初值，避免重复推送已消费事件。
    last_id = request.headers.get("last-event-id", "")
    try:
        header_cursor = int(last_id) if last_id else 0
    except (TypeError, ValueError):
        header_cursor = 0
    initial_cursor = max(after or 0, header_cursor, 0)

    terminal = {TaskStatus.SUCCEEDED, TaskStatus.PARTIAL_SUCCESS, TaskStatus.FAILED, TaskStatus.CANCELLED}

    def event_gen():
        import time as _time
        cursor = initial_cursor
        start = _time.time()
        last_status = None
        while True:
            s = create_session()
            try:
                t = s.get(Task, task_id)
                if not t:
                    break
                status = t.status
                last_status = status
                events = list_task_events_after(s, task_id, cursor)
            finally:
                s.close()

            for ev in events:
                cursor = ev.seq
                try:
                    payload = json.loads(ev.payload) if ev.payload else {}
                except (json.JSONDecodeError, TypeError):
                    payload = {}
                yield _sse({"type": ev.type, "seq": ev.seq, **payload}, event_id=ev.seq)

            # 终态且事件已读完：发一次完整快照后结束
            if status in terminal and not events:
                s2 = create_session()
                try:
                    t2 = s2.get(Task, task_id)
                    snap = _task_detail_dict(t2) if t2 else {}
                finally:
                    s2.close()
                yield _sse({"type": "snapshot", **snap})
                break

            # 超时（约 WORKSWARM_TIMEOUT+60）：任务仍未终态时至少推送一次当前快照，
            # 但不发 done；前端据此继续轮询兜底直到终态（T3-1）。
            if _time.time() - start > settings.WORKSWARM_TIMEOUT + 60:
                s2 = create_session()
                try:
                    t2 = s2.get(Task, task_id)
                    snap = _task_detail_dict(t2) if t2 else {}
                finally:
                    s2.close()
                yield _sse({"type": "snapshot", **snap, "timed_out": True})
                break
            _time.sleep(0.4)

        # 仅当任务终态才发送 done（携带当前状态），避免前端在未终态时永久停止兜底轮询（T3-1）
        if last_status in terminal:
            yield _sse({"type": "done", "status": getattr(last_status, "value", last_status)})

    return StreamingResponse(event_gen(), media_type="text/event-stream")


# ======================== 报告 ========================
@router.get("/tasks/{task_id}/report")
def get_task_report(task_id: str, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    report = session.query(Report).filter(Report.task_id == task_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="报告尚未生成")
    return _report_dict(report)


@router.get("/tasks/{task_id}/report/export")
def export_task_report(task_id: str, session: Session = Depends(get_session)) -> Response:
    """导出报告为 JSON 文件下载。"""
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    report = session.query(Report).filter(Report.task_id == task_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="报告尚未生成")
    content = json.dumps(_report_dict(report), ensure_ascii=False, indent=2, default=_json_default)
    return Response(
        content=content, media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename=report_{task_id}.json"},
    )


# ======================== 三个指标（PPT第14页） ========================
@router.get("/tasks/{task_id}/metrics")
def get_task_metrics(task_id: str, session: Session = Depends(get_session)) -> dict:
    """三个指标（M-01：计算逻辑见 services/report_service.compute_metrics）。"""
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return compute_metrics(session, task)


# ======================== 跨版本 diff（PPT第5、6页 结论回归） ========================
@router.get("/tasks/{task_id}/diff")
def get_task_diff(
    task_id: str,
    compare_to: str = "",
    session: Session = Depends(get_session),
) -> dict:
    """跨版本 diff（M-01：计算逻辑见 services/report_service.compute_diff）。"""
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return compute_diff(session, task, compare_to)


# ======================== 知识库 ========================
@router.get("/knowledge/documents")
def get_knowledge_documents(
    project_id: Optional[str] = None,
    session: Session = Depends(get_session),
) -> dict:
    """知识文档列表。"""
    q = session.query(KnowledgeDocument)
    if project_id:
        q = q.filter(KnowledgeDocument.project_id == project_id)
    docs = q.order_by(KnowledgeDocument.created_at.desc()).all()
    return {"items": [_knowledge_dict(d) for d in docs]}


@router.post("/knowledge/documents")
def post_knowledge_document(
    title: str = Form(...),
    content: str = Form(...),
    project_id: Optional[str] = Form(None),
    source_type: str = Form("manual"),
    doc_version: Optional[str] = Form(None),
    doc_type: str = Form("manual"),
    source_project_id: Optional[str] = Form(None),
    generated_task_id: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    tag_colors: Optional[str] = Form(None),
    session: Session = Depends(get_session),
) -> dict:
    """导入知识文档（导入校验 → 文本抽取 → 切分 → 建立索引 → 生成提纲）。"""
    if not title.strip() or not content.strip():
        raise HTTPException(status_code=400, detail="标题与内容不能为空")
    # P1-8：拒绝二进制垃圾（如被直接当文本读入的 .docx/.zip 文件头），避免污染检索索引
    if content.lstrip().startswith("PK\x03\x04") or content.lstrip().startswith("%PDF"):
        raise HTTPException(
            status_code=400,
            detail="检测到二进制文件内容（疑似 .docx/.zip/.pdf），请先抽取为纯文本再导入",
        )
    tag_list = [t.strip() for t in (tags or "").split(",") if t.strip()]
    colors_map = {}
    if tag_colors:
        try:
            parsed = json.loads(tag_colors)
            if isinstance(parsed, dict):
                colors_map = parsed
        except (json.JSONDecodeError, TypeError):
            colors_map = {}
    doc = create_knowledge_document(
        session,
        title=title,
        content=content.strip(),
        outline=_generate_outline(content),  # 自动生成知识提纲
        project_id=project_id or None,
        source_type=source_type,
        doc_version=doc_version,
        doc_type=doc_type,
        source_project_id=source_project_id or None,
        status="ready",
        generated_task_id=generated_task_id or None,
        tags=tag_list,
        tag_colors=colors_map,
    )
    return _knowledge_dict(doc)


@router.delete("/knowledge/documents/{doc_id}")
def delete_knowledge_document(doc_id: str, session: Session = Depends(get_session)) -> dict:
    doc = session.get(KnowledgeDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    session.delete(doc)
    session.commit()
    return {"deleted": doc_id}


@router.get("/knowledge/search")
def get_knowledge_search(
    q: str = "",
    project_id: Optional[str] = None,
    session: Session = Depends(get_session),
) -> dict:
    """知识库检索（M-01：检索逻辑见 services/knowledge_service.search_documents）。"""
    return search_documents(session, q, project_id)


# ======================== 知识库单篇详情（P1 扩展） ========================
@router.get("/knowledge/documents/{doc_id}")
def get_knowledge_document_detail(doc_id: str, session: Session = Depends(get_session)) -> dict:
    """获取单篇知识库文档详情。"""
    doc = get_knowledge_document(session, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    return _knowledge_dict(doc)


# ======================== P1 专项任务结果查询 ========================
@router.get("/knowledge/mind-note/{task_id}")
def get_mind_note_result(task_id: str, session: Session = Depends(get_session)) -> dict:
    """获取代码思维流程笔记结果（按任务 ID）。"""
    obj = get_code_mind_note_by_task(session, task_id)
    if not obj:
        raise HTTPException(status_code=404, detail="笔记结果不存在（任务可能未完成）")
    return _code_mind_note_dict(obj)


@router.get("/knowledge/exp-outline/{task_id}")
def get_exp_outline_result(task_id: str, session: Session = Depends(get_session)) -> dict:
    """获取实验文档知识提纲结果（按任务 ID）。"""
    obj = get_experiment_outline_by_task(session, task_id)
    if not obj:
        raise HTTPException(status_code=404, detail="提纲结果不存在（任务可能未完成）")
    return _experiment_outline_dict(obj)


@router.get("/knowledge/meeting/{task_id}")
def get_meeting_result(task_id: str, session: Session = Depends(get_session)) -> dict:
    """获取会议纪要解析结果（按任务 ID）。"""
    obj = get_meeting_result_by_task(session, task_id)
    if not obj:
        raise HTTPException(status_code=404, detail="纪要解析结果不存在（任务可能未完成）")
    return _meeting_result_dict(obj)


@router.get("/knowledge/risk/{task_id}")
def get_risk_result(task_id: str, session: Session = Depends(get_session)) -> dict:
    """获取项目风险预测结果（按任务 ID）。"""
    obj = get_risk_result_by_task(session, task_id)
    if not obj:
        raise HTTPException(status_code=404, detail="风险预测结果不存在（任务可能未完成）")
    return _risk_result_dict(obj)


# ======================== P1 专项任务创建（复用 Task/Subtask/SSE 流水线） ========================
@router.post("/tasks/mind-note")
def post_mind_note_task(
    background_tasks: BackgroundTasks,
    project_id: str = Form(...),
    goal: Optional[str] = Form(None),
    session: Session = Depends(get_session),
) -> dict:
    """创建【代码思维流程笔记】生成任务。"""
    task = _run_special_task(
        background_tasks, session, TaskType.CODE_MIND_NOTE.value, project_id,
        goal or "基于项目代码生成面向学习的代码流程笔记",
    )
    return _task_dict(task)


@router.post("/tasks/risk-predict")
def post_risk_predict_task(
    background_tasks: BackgroundTasks,
    project_id: str = Form(...),
    goal: Optional[str] = Form(None),
    session: Session = Depends(get_session),
) -> dict:
    """创建【项目风险预测】任务。"""
    task = _run_special_task(
        background_tasks, session, TaskType.RISK_PREDICT.value, project_id,
        goal or "结合代码与需求文档做业务层面风险识别",
    )
    return _task_dict(task)


@router.post("/tasks/exp-outline")
async def post_exp_outline_task(
    background_tasks: BackgroundTasks,
    project_id: str = Form(...),
    goal: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    session: Session = Depends(get_session),
) -> dict:
    """创建【实验文档知识提纲】生成任务（可选上传实验文档）。"""
    source_text = None
    source_doc_id = None
    if file and file.filename:
        data = await file.read()
        # P1-8：统一文档抽取（.docx/.pdf 抽取正文；图片等二进制被拒绝）
        source_text = _validate_document_upload(file.filename, data)
        doc = create_knowledge_document(
            session, title=Path(file.filename).name, content=source_text,
            outline=_generate_outline(source_text), project_id=project_id,
            source_type="requirement", doc_type="outline",
            source_project_id=project_id, status="ready",
        )
        source_doc_id = doc.id
    base_goal = goal or "导入实验文档生成知识提纲"
    if source_text:
        base_goal = base_goal + "\n——实验文档摘要：" + source_text[:200]
    task = _run_special_task(
        background_tasks, session, TaskType.EXP_OUTLINE.value, project_id, base_goal,
        source_text=source_text, source_doc_id=source_doc_id,
    )
    return _task_dict(task)


@router.post("/tasks/meeting-parse")
async def post_meeting_parse_task(
    background_tasks: BackgroundTasks,
    project_id: str = Form(...),
    goal: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    session: Session = Depends(get_session),
) -> dict:
    """创建【会议纪要解析】任务（可选上传纪要文件 + 绑定项目）。"""
    source_text = None
    source_doc_id = None
    if file and file.filename:
        data = await file.read()
        # P1-8：统一文档抽取（.docx/.pdf 抽取正文；图片等二进制被拒绝）
        source_text = _validate_document_upload(file.filename, data)
        doc = create_knowledge_document(
            session, title=Path(file.filename).name, content=source_text,
            outline=_generate_outline(source_text), project_id=project_id,
            source_type="requirement", doc_type="meeting",
            source_project_id=project_id, status="ready",
        )
        source_doc_id = doc.id
    base_goal = goal or "解析会议纪要，拆解业务需求条目与风险"
    if source_text:
        base_goal = base_goal + "\n——纪要摘要：" + source_text[:200]
    task = _run_special_task(
        background_tasks, session, TaskType.MEETING_PARSE.value, project_id, base_goal,
        source_text=source_text, source_doc_id=source_doc_id,
    )
    return _task_dict(task)


# ======================== WorkSwarm 回调 ========================
@router.post("/workswarm/callback")
def post_workswarm_callback(payload: dict) -> dict:
    return workswarm_adapter.receive_callback(payload)


# ======================== 内部辅助函数 ========================
# M-3/P2-8：_json_default / _sse 已统一到 codelens/api/serializers.py，此处不再保留副本


def _persist_subtasks_and_toolcalls(session: Session, task_id: str, result: WorkSwarmResult) -> None:
    subtask_map = {}
    for s in result.subtasks:
        st = Subtask(id=s.id or str(uuid.uuid4()), task_id=task_id,
                     title=s.title, description=s.description,
                     status=s.status, order_index=s.order_index)
        session.add(st)
        subtask_map[st.id] = st
    session.flush()
    for tc in result.tool_calls:
        sid = tc.subtask_id if tc.subtask_id in subtask_map else (next(iter(subtask_map)) if subtask_map else None)
        if not sid:
            continue
        call = ToolCall(
            id=tc.id or str(uuid.uuid4()), subtask_id=sid,
            tool_name=tc.tool_name,
            input_args=json.dumps(tc.input_args, ensure_ascii=False),
            output_result=json.dumps(tc.output_result, ensure_ascii=False),
            success=tc.success, error_message=tc.error_message,
            started_at=_parse_dt(tc.started_at), finished_at=_parse_dt(tc.finished_at),
        )
        session.add(call)
    session.commit()


def _stable_hash(file_path: str, line_start: int, line_end: int, snippet_hash: str) -> str:
    """计算稳定指纹（归一化，用于跨版本diff）。

    规则 ID + 归一化片段哈希：file_path + 行号区间 + 片段指纹 → sha256。
    """
    raw = f"{file_path}|{line_start}-{line_end}|{snippet_hash}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _persist_evidences_and_findings(
    session: Session, task_id: str, result: WorkSwarmResult, project_root: str
) -> dict:
    """落库证据与结论，返回 evidence_id -> Evidence 映射。"""
    evidence_map = {}
    for f in result.findings:
        snippet_hash = f.snippet_hash
        if not snippet_hash and f.snippet_text:
            snippet_hash = hashlib.sha256(f.snippet_text.encode("utf-8")).hexdigest()
        if not snippet_hash:
            logger.warning("结论无片段指纹，跳过: %s", f.title)
            continue
        ev = Evidence(
            id=str(uuid.uuid4()), task_id=task_id,
            file_path=f.file_path, line_start=f.line_start, line_end=f.line_end,
            snippet_hash=snippet_hash, snippet_text=f.snippet_text,
        )
        session.add(ev)
        session.flush()
        evidence_map[ev.id] = ev
        try:
            sev = FindingSeverity(f.severity)
        except ValueError:
            sev = FindingSeverity.MEDIUM
        finding = Finding(
            id=str(uuid.uuid4()), task_id=task_id, evidence_id=ev.id,
            title=f.title, description=f.description, severity=sev,
            category=f.category, impact=f.impact, suggestion=f.suggestion,
            confidence=f.confidence,
            stable_hash=_stable_hash(f.file_path, f.line_start, f.line_end, snippet_hash),
            is_assumption=False,
        )
        session.add(finding)
    session.commit()
    return evidence_map


def _generate_report(session: Session, task_id: str, result: WorkSwarmResult) -> None:
    """生成九段式结构化报告（含需求映射段）。"""
    task = session.get(Task, task_id)
    if not task:
        return

    findings_list, evidences_list, pending_list = [], [], []
    # T2：把适配层算出的 goal 相关性回填到报告条目（新增可选字段，向后兼容）
    goal_lookup = {
        (dto.file_path, dto.line_start, dto.title): (dto.goal_relevant, dto.matched_terms)
        for dto in result.findings
    }
    for f in task.findings:
        ev = f.evidence
        ev_dict = _evidence_dict(ev) if ev else None
        rel, terms = goal_lookup.get(
            (ev.file_path if ev else "", ev.line_start if ev else 0, f.title), (False, [])
        )
        finding_item = {
            "id": f.id, "title": f.title, "description": f.description,
            "severity": f.severity, "category": f.category, "impact": f.impact,
            "suggestion": f.suggestion, "confidence": f.confidence,
            "is_assumption": f.is_assumption, "evidence": ev_dict,
            "goal_relevant": rel, "matched_terms": terms,
        }
        findings_list.append(finding_item)
        if ev_dict:
            evidences_list.append(ev_dict)
        if f.is_assumption:
            pending_list.append({"finding_id": f.id, "title": f.title,
                                 "reason": "证据核验失败，已降级为假设，待人工确认"})

    # T2：报告问题清单按 goal 相关性 + 严重级别排序（体现目标驱动的排序效果，
    # 避免受 ORM 无 order_by 的物理返回顺序影响）
    _sev_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    findings_list.sort(key=lambda x: (
        not x.get("goal_relevant", False), _sev_order.get(x.get("severity"), 9)
    ))

    # 需求映射段（四态）
    req_mapping = [
        {"requirement": r.requirement, "status": r.status,
         "evidence_file": r.evidence_file, "evidence_line": r.evidence_line,
         "note": r.note}
        for r in result.requirement_mappings
    ]

    # 总体结论
    if task.status == TaskStatus.FAILED:
        overall = "任务运行失败，未能完成分析。"
    elif not findings_list:
        overall = "未发现问题。"
    else:
        formal = [x for x in findings_list if not x["is_assumption"]]
        assumptions = [x for x in findings_list if x["is_assumption"]]
        overall = (f"共发现 {len(findings_list)} 项问题，"
                   f"其中 {len(formal)} 项已通过证据核验为正式结论，"
                   f"{len(assumptions)} 项因证据核验失败降级为假设。")

    exec_lines = []
    for st in task.subtasks:
        exec_lines.append(f"[子任务 {st.order_index+1}] {st.title} -> {st.status}")
        for tc in st.tool_calls:
            exec_lines.append(f"  [工具] {tc.tool_name} success={tc.success}")
            if tc.error_message:
                exec_lines.append(f"  [错误] {tc.error_message}")

    applied_cats = list((result.raw or {}).get("applied_categories") or [])
    summary_text = f"分析目标：{task.goal}"
    if applied_cats:
        summary_text += f"（已应用目标类别：{'、'.join(applied_cats)}）"

    report = Report(
        id=str(uuid.uuid4()), task_id=task_id,
        summary=summary_text,
        scope=f"项目路径：{task.project.root_path}",
        overall_conclusion=overall,
        findings_json=json.dumps(findings_list, ensure_ascii=False),
        evidences_json=json.dumps(evidences_list, ensure_ascii=False),
        requirement_mapping_json=json.dumps(req_mapping, ensure_ascii=False),
        pending_items_json=json.dumps(pending_list, ensure_ascii=False),
        execution_log="\n".join(exec_lines),
        disclaimer=(
            "本报告由 CodeLens 多智能体代码审查工作台自动生成。"
            "所有结论均绑定证据并经独立脚本核验；核验失败项已降级为假设，"
            "需人工确认后方可作为正式结论。本项目仅做只读审查，未修改任何源码。"
        ),
        meta_json=json.dumps({
            "task_status": task.status,
            "finding_count": len(findings_list),
            "assumption_count": len(pending_list),
            "req_mapping_count": len(req_mapping),
            "applied_goal": task.goal,
            "applied_categories": applied_cats,
        }, ensure_ascii=False),
    )
    session.add(report)


# _generate_outline 已由 codelens.services.knowledge_service.generate_outline 提供（顶部 import as _generate_outline）

# ======================== P1 专项任务编排与序列化辅助 ========================

def _recall_knowledge(session: Session, query: str, project_id: str) -> list[dict]:
    """从私有知识库召回相关文档作为 Agent 辅助上下文；无命中时取最近 3 篇。"""
    docs = search_knowledge_documents(session, query or "", project_id, limit_docs=5)
    if not docs:
        recent = list_knowledge_documents(session, None)[:3]
        docs = [
            {"doc_id": d.id, "title": d.title,
             "snippet": (d.content or "")[:160], "doc_type": d.doc_type}
            for d in recent
        ]
    return docs


def _persist_special_evidence(
    session: Session, task_id: str, project: Project, special: dict
) -> list[dict]:
    """落库专项任务引用证据并执行独立核验，返回回填核验结果的证据列表。

    核验失败（路径不存在/行号越界/指纹不匹配）→ pending=True，标记待人工确认。
    """
    refs = special.get("evidence_refs", []) or []
    ev_objs: list[Evidence] = []
    check_items: list[dict] = []
    for ref in refs:
        snippet_text = ref.get("snippet_text") or ""
        snippet_hash = ref.get("snippet_hash") or ""
        if not snippet_hash and snippet_text:
            snippet_hash = hashlib.sha256(snippet_text.encode("utf-8")).hexdigest()
        ev = Evidence(
            id=str(uuid.uuid4()), task_id=task_id,
            file_path=ref.get("file_path", ""),
            line_start=int(ref.get("line_start", 1)),
            line_end=int(ref.get("line_end", 1)),
            snippet_hash=snippet_hash, snippet_text=snippet_text or None,
        )
        session.add(ev)
        session.flush()
        ev_objs.append(ev)
        check_items.append({
            "evidence_id": ev.id, "file_path": ev.file_path,
            "line_start": ev.line_start, "line_end": ev.line_end,
            "snippet_hash": ev.snippet_hash,
        })

    verdicts = verify_evidence_batch(check_items, project_root=project.root_path) if check_items else []
    vmap = {v["evidence_id"]: v for v in verdicts}

    enriched: list[dict] = []
    for i, ev in enumerate(ev_objs):
        v = vmap.get(ev.id)
        passed = bool(v and v["status"] == "PASSED")
        ev.checked = True
        ev.check_passed = passed
        ev.check_reason = v.get("reason") if v else None
        enriched.append({
            "evidence_id": ev.id, "file_path": ev.file_path,
            "line_start": ev.line_start, "line_end": ev.line_end,
            "snippet_hash": ev.snippet_hash,
            "purpose": (refs[i].get("purpose") if i < len(refs) else ""),
            "check_passed": passed, "pending": not passed,
            "check_reason": ev.check_reason,
        })
    session.commit()
    return enriched


def _link_ref_index(items: list, enriched: list[dict]) -> None:
    """把业务条目里的 ref_index 关联到对应已核验证据的 evidence_id。"""
    for item in items or []:
        if not isinstance(item, dict):
            continue
        idx = item.get("ref_index")
        if idx is not None and 0 <= idx < len(enriched):
            item["evidence_id"] = enriched[idx]["evidence_id"]
            item["pending"] = enriched[idx]["pending"]


def _persist_special_business(
    session: Session, task_id: str, project_id: str, task_type: str,
    special: dict, enriched: list[dict], source_doc_id: Optional[str],
) -> None:
    """按任务类型把业务结果落库到对应结果表，并关联证据。"""
    doc_refs = special.get("knowledge_doc_refs", []) or []
    if task_type == TaskType.CODE_MIND_NOTE.value:
        note = special.get("note", {}) or {}
        create_code_mind_note(
            session, task_id=task_id, project_id=project_id,
            content=note.get("content", ""),
            outline=json.dumps(note.get("outline", []) or [], ensure_ascii=False),
            evidence_refs=enriched, knowledge_doc_refs=doc_refs,
        )
    elif task_type == TaskType.EXP_OUTLINE.value:
        outline = special.get("outline", {}) or {}
        kp = outline.get("knowledge_points", []) or []
        _link_ref_index(kp, enriched)
        create_experiment_outline(
            session, task_id=task_id, project_id=project_id,
            source_file_id=source_doc_id,
            outline_content=outline.get("outline_content", ""),
            knowledge_points=kp, evidence_refs=enriched,
        )
    elif task_type == TaskType.MEETING_PARSE.value:
        meeting = special.get("meeting", {}) or {}
        for key in ("requirements", "todos", "risks"):
            _link_ref_index(meeting.get(key, []), enriched)
        create_meeting_result(
            session, task_id=task_id, project_id=project_id,
            source_file_id=source_doc_id,
            requirements=meeting.get("requirements", []),
            todos=meeting.get("todos", []),
            risks=meeting.get("risks", []),
            evidence_refs=enriched,
        )
    elif task_type == TaskType.RISK_PREDICT.value:
        risk = special.get("risk", {}) or {}
        _link_ref_index(risk.get("risks", []), enriched)
        create_risk_result(
            session, task_id=task_id, project_id=project_id,
            risk_level=risk.get("risk_level", "medium"),
            risks=risk.get("risks", []), evidence_refs=enriched,
        )


def _generate_special_report(
    session: Session, task: Task, task_type: str, special: dict, enriched: list[dict]
) -> None:
    """为专项任务生成精简九段式报告（复用报告页与 SSE）。"""
    label = {
        TaskType.CODE_MIND_NOTE.value: "代码思维流程笔记",
        TaskType.EXP_OUTLINE.value: "实验文档知识提纲",
        TaskType.MEETING_PARSE.value: "会议纪要解析",
        TaskType.RISK_PREDICT.value: "项目风险预测",
    }.get(task_type, "专项任务")
    pending_items = [
        {"finding_id": r["evidence_id"], "title": r.get("purpose") or "引用证据",
         "reason": "证据核验失败，已标记待人工确认"}
        for r in enriched if r.get("pending")
    ]
    passed = sum(1 for r in enriched if r.get("check_passed"))
    overall = (
        f"{label}任务完成。共引用代码证据 {len(enriched)} 条，"
        f"其中 {passed} 条通过独立核验，{len(pending_items)} 条待人工确认。"
    )
    exec_lines: list[str] = []
    for st in task.subtasks:
        exec_lines.append(f"[子任务 {st.order_index + 1}] {st.title} -> {st.status}")
        for tc in st.tool_calls:
            exec_lines.append(f"  [工具] {tc.tool_name} success={tc.success}")
            if tc.error_message:
                exec_lines.append(f"  [错误] {tc.error_message}")

    project = task.project
    report = Report(
        id=str(uuid.uuid4()), task_id=task.id,
        summary=f"分析目标：{task.goal}",
        scope=f"项目路径：{project.root_path if project else ''}",
        overall_conclusion=overall,
        findings_json="[]",
        evidences_json=json.dumps(enriched, ensure_ascii=False),
        requirement_mapping_json="[]",
        pending_items_json=json.dumps(pending_items, ensure_ascii=False),
        execution_log="\n".join(exec_lines),
        disclaimer=(
            "本报告由 CodeLens 多智能体工作台自动生成，专项任务输出同样绑定证据并经独立脚本核验；"
            "核验失败项已标记待确认，需人工复核。本项目仅做只读分析，未修改任何源码。"
        ),
        meta_json=json.dumps({
            "task_type": task_type, "evidence_count": len(enriched),
            "passed": passed, "pending": len(pending_items),
        }, ensure_ascii=False),
    )
    session.add(report)
    session.commit()


def _run_special_task(
    background_tasks: BackgroundTasks,
    session: Session, task_type: str, project_id: str, goal: str,
    source_text: Optional[str] = None, source_doc_id: Optional[str] = None,
) -> Task:
    """P1 专项任务创建入口（P2-02）：默认异步执行，立即返回 queued；同步模式退化为立即执行。"""
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    task = create_task(session, project_id=project_id, goal=goal, task_type=task_type)
    if settings.TASK_SYNC_MODE:
        _execute_special_task(session, task.id, task_type, project_id, goal, source_text, source_doc_id)
        return session.get(Task, task.id)

    background_tasks.add_task(
        _run_special_bg, task.id, task_type, project_id, goal, source_text, source_doc_id
    )
    return task


def _run_special_bg(
    task_id: str, task_type: str, project_id: str, goal: str,
    source_text: Optional[str], source_doc_id: Optional[str],
) -> None:
    """后台执行专项任务（独立会话），异常仅落库为 failed，不抛出到 HTTP。"""
    session = create_session()
    try:
        _execute_special_task(session, task_id, task_type, project_id, goal, source_text, source_doc_id)
    except Exception:  # noqa: BLE001 - 后台任务兜底
        logger.exception("专项任务后台执行失败: %s", task_id)
        try:
            s2 = create_session()
            try:
                finalize_task(s2, task_id, TaskStatus.FAILED, "后台执行异常")
            finally:
                s2.close()
        except Exception:  # noqa: BLE001
            pass
    finally:
        session.close()


def _execute_special_task(
    session: Session, task_id: str, task_type: str, project_id: str, goal: str,
    source_text: Optional[str] = None, source_doc_id: Optional[str] = None,
) -> None:
    """P1 专项任务主编排（复用统一状态机）：
    抢占执行权 → 知识库召回 → 下发/收集 → 落库 → 证据核验 → 报告，并逐阶段写事件。
    """
    project = session.get(Project, project_id)
    if not project:
        return
    project_root = project.root_path

    if not try_acquire_execution(session, task_id):
        return
    _emit_event(task_id, "task_status", {"task_id": task_id, "status": TaskStatus.RUNNING.value})
    _emit_event(task_id, "stage", {"stage": "running", "label": "专项任务开始运行"})

    def _finish_cancelled() -> None:
        cleanup_task_artifacts(session, task_id)
        finalize_task(session, task_id, TaskStatus.CANCELLED)
        _emit_event(task_id, "task_status", {"task_id": task_id, "status": TaskStatus.CANCELLED.value})

    try:
        docs_context = _recall_knowledge(session, goal or "", project_id)
        run_id = workswarm_adapter.dispatch_special_task(
            task_id, task_type, project_root, goal or "", docs_context
        )
        result = workswarm_adapter.collect_special_result(run_id, task_type, project_root, docs_context)
        _emit_event(task_id, "stage", {"stage": "collected", "label": "专项结果收集完成"})
        if _task_cancelled(task_id):
            _finish_cancelled()
            return

        _persist_subtasks_and_toolcalls(session, task_id, result)
        for st in session.query(Subtask).filter(Subtask.task_id == task_id).all():
            _emit_event(task_id, "subtask", {
                "id": st.id, "title": st.title, "status": st.status,
                "order": st.order_index, "order_index": st.order_index,
            })
        enriched = _persist_special_evidence(session, task_id, project, result.special)
        _persist_special_business(
            session, task_id, project_id, task_type, result.special, enriched, source_doc_id
        )
        if _task_cancelled(task_id):
            _finish_cancelled()
            return

        task = session.get(Task, task_id)
        _generate_special_report(session, task, task_type, result.special, enriched)
        pending_cnt = sum(1 for r in enriched if r.get("pending"))
        new_status = TaskStatus.PARTIAL_SUCCESS if pending_cnt > 0 else TaskStatus.SUCCEEDED
        if not finalize_task(session, task_id, new_status):
            _finish_cancelled()
            return
        _emit_event(task_id, "task_status", {"task_id": task_id, "status": new_status.value})
        _emit_event(task_id, "stage", {"stage": "report_ready", "label": "专项任务报告生成完成"})
    except Exception as e:  # noqa: BLE001 - 统一失败落库
        logger.exception("专项任务执行失败")
        # T3-3：异常终态清理本次半成品（finding/evidence/report + 专项结果表）
        cleanup_task_artifacts(session, task_id)
        for _M in (CodeMindNote, ExperimentOutline, MeetingAnalyzeResult, RiskPredictResult):
            session.query(_M).filter(_M.task_id == task_id).delete(synchronize_session=False)
        session.commit()
        finalize_task(session, task_id, TaskStatus.FAILED, str(e))
        _emit_event(task_id, "stage", {"stage": "failed", "label": "专项任务执行失败", "error": str(e)})
        if settings.TASK_SYNC_MODE:
            raise HTTPException(status_code=500, detail=f"专项任务执行失败: {e}") from e


# ======================== P1 结果序列化（M-3：已迁移至 serializers.py） ========================
# ======================== 报告分享（P0-2：服务端令牌 + 过期 / 撤销）========================

@router.post("/tasks/{task_id}/share")
def create_task_share(
    task_id: str,
    payload: Optional[dict] = Body(default=None),
    session: Session = Depends(get_session),
) -> dict:
    """为任务签发报告分享令牌（N-4：有效期默认 72 小时，可自定义 1~720 小时）。"""
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    hours = 72
    if payload and payload.get("expires_hours") is not None:
        try:
            hours = int(payload.get("expires_hours"))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="expires_hours 必须为整数") from None
    if hours < 1 or hours > 720:
        raise HTTPException(status_code=400, detail="expires_hours 取值范围为 1~720")
    token = secrets.token_urlsafe(24)
    expires_at = utcnow() + timedelta(hours=hours)
    st = ShareToken(id=str(uuid.uuid4()), task_id=task_id,
                    token_hash=_hash_token(token), expires_at=expires_at, revoked=False,
                    access_count=0)
    session.add(st)
    session.commit()
    return {"token": token, "expires_at": expires_at.isoformat(), "expires_hours": hours,
            "url": f"/share/report/{task_id}?t={token}"}


@router.get("/tasks/{task_id}/share")
def get_task_share(task_id: str, session: Session = Depends(get_session)) -> dict:
    """查询任务当前有效分享状态（N-4：访问次数 / 最近访问 / 剩余有效期）。"""
    st = (
        session.query(ShareToken)
        .filter(ShareToken.task_id == task_id, ShareToken.revoked == False)  # noqa: E712
        .order_by(ShareToken.created_at.desc())
        .first()
    )
    if not st:
        return {"active": False}
    now = utcnow()
    if st.expires_at < now:
        return {"active": False, "expired": True}
    return {
        "active": True,
        "expires_at": st.expires_at.isoformat(),
        "remaining_seconds": max(int((st.expires_at - now).total_seconds()), 0),
        "access_count": int(st.access_count or 0),
        "last_accessed_at": st.last_accessed_at.isoformat() if st.last_accessed_at else None,
    }


@router.get("/share/{token}")
def get_shared_report(token: str, session: Session = Depends(get_session)) -> dict:
    """按分享令牌读取只读报告（服务端校验：存在 / 未撤销 / 未过期），并累计访问统计。"""
    st = session.query(ShareToken).filter(ShareToken.token_hash == _hash_token(token)).first()
    if not st:
        raise HTTPException(status_code=404, detail="分享链接不存在")
    if st.revoked:
        raise HTTPException(status_code=410, detail="分享链接已被撤销")
    if st.expires_at < utcnow():
        raise HTTPException(status_code=410, detail="分享链接已过期")
    report = session.query(Report).filter(Report.task_id == st.task_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="报告尚未生成")
    # N-4：记录访问次数与最近访问时间，供发起者感知链接是否被查看
    st.access_count = int(st.access_count or 0) + 1
    st.last_accessed_at = utcnow()
    session.commit()
    return {"task_id": st.task_id, "readonly": True, "report": _report_dict(report)}


@router.delete("/tasks/{task_id}/share")
def revoke_task_share(task_id: str, session: Session = Depends(get_session)) -> dict:
    """撤销该任务的所有有效分享令牌。"""
    session.query(ShareToken).filter(
        ShareToken.task_id == task_id, ShareToken.revoked == False  # noqa: E712
    ).update({ShareToken.revoked: True})
    session.commit()
    return {"revoked": True}


@router.get("/tasks/{task_id}/shares")
def list_task_shares(task_id: str, session: Session = Depends(get_session)) -> dict:
    """N-01：列出该任务全部分享链接（逻辑见 services/share_service.list_shares）。"""
    return svc_list_shares(session, task_id)


@router.delete("/tasks/{task_id}/shares/{share_id}")
def revoke_single_share(task_id: str, share_id: str, session: Session = Depends(get_session)) -> dict:
    """N-01：按链接撤销单个分享令牌（逻辑见 services/share_service.revoke_single_share）。"""
    return svc_revoke_single_share(session, task_id, share_id)


# purge_expired_shares 已由 codelens.services.share_service 提供（顶部 import，供 main.py / 测试复用）

# ======================== 通知中心（P1-6：服务端通知）========================
@router.get("/notifications")
def list_notifications(
    level: Optional[str] = None,
    task_id: Optional[str] = None,
    session: Session = Depends(get_session),
) -> dict:
    """返回最近 50 条通知与未读数；支持按级别 / 任务过滤（N-02）。"""
    q = session.query(Notification)
    if level:
        q = q.filter(Notification.level == level)
    if task_id:
        q = q.filter(Notification.task_id == task_id)
    rows = q.order_by(Notification.created_at.desc()).limit(50).all()
    items = [{"id": n.id, "task_id": n.task_id, "level": n.level, "title": n.title,
              "desc": n.description, "read": n.is_read,
              "time": n.created_at.isoformat() if n.created_at else None} for n in rows]
    return {"items": items, "unread": sum(1 for n in rows if not n.is_read)}


@router.post("/notifications/read")
def read_notification(payload: dict = Body(...), session: Session = Depends(get_session)) -> dict:
    nid = payload.get("id")
    if nid:
        session.query(Notification).filter(Notification.id == nid).update({Notification.is_read: True})
        session.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
def read_all_notifications(session: Session = Depends(get_session)) -> dict:
    session.query(Notification).filter(Notification.is_read == False).update({Notification.is_read: True})  # noqa: E712
    session.commit()
    return {"ok": True}


@router.delete("/notifications")
def clear_notifications(session: Session = Depends(get_session)) -> dict:
    session.query(Notification).delete()
    session.commit()
    return {"ok": True}


@router.delete("/notifications/{notification_id}")
def delete_notification(notification_id: str, session: Session = Depends(get_session)) -> dict:
    """P2-01：删除单条通知并持久化，避免前端本地删除后刷新/轮询"复活"。"""
    session.query(Notification).filter(Notification.id == notification_id).delete()
    session.commit()
    return {"ok": True}

# ======================== 生命周期 / 标签 / 全局搜索（P2）========================
def _delete_task_fully(session: Session, task_id: str) -> bool:
    """彻底删除单个任务及全部关联数据（回收站清空 / 批量删除复用）。"""
    t = session.get(Task, task_id)
    if not t:
        return False
    cleanup_task_artifacts(session, task_id)
    for M in (CodeMindNote, ExperimentOutline, MeetingAnalyzeResult, RiskPredictResult):
        session.query(M).filter(M.task_id == task_id).delete()
    session.query(TaskEvent).filter(TaskEvent.task_id == task_id).delete()
    session.query(ShareToken).filter(ShareToken.task_id == task_id).delete()
    session.query(Notification).filter(Notification.task_id == task_id).delete()
    session.delete(t)
    session.commit()
    return True


@router.delete("/tasks/{task_id}")
def delete_task_fully(task_id: str, session: Session = Depends(get_session)) -> dict:
    """彻底删除任务及其全部关联数据（回收站清空，P2-9）。"""
    if not _delete_task_fully(session, task_id):
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"deleted": True}


@router.post("/tasks/batch-delete")
def batch_delete_tasks(payload: dict = Body(...), session: Session = Depends(get_session)) -> dict:
    """批量彻底删除任务（N-3）：返回成功/失败明细。"""
    ids = payload.get("ids") or []
    if not isinstance(ids, list) or not ids:
        raise HTTPException(status_code=400, detail="ids 不能为空")
    deleted, failed = [], []
    for tid in ids:
        if _delete_task_fully(session, str(tid)):
            deleted.append(str(tid))
        else:
            failed.append({"id": str(tid), "reason": "任务不存在"})
    return {"deleted": deleted, "failed": failed}


@router.patch("/knowledge/documents/batch")
def batch_update_knowledge_tags(payload: dict = Body(...), session: Session = Depends(get_session)) -> dict:
    """批量更新知识文档标签（N-3）：一次请求完成，返回成功/失败明细。

    mode=add（默认）为合并追加，mode=set 为覆盖；tag_colors 仅作用于本次涉及的标签。
    """
    ids = payload.get("ids") or []
    tags = [str(t).strip() for t in (payload.get("tags") or []) if str(t).strip()]
    tag_colors = payload.get("tag_colors") or {}
    mode = payload.get("mode") or "add"
    if not isinstance(ids, list) or not ids:
        raise HTTPException(status_code=400, detail="ids 不能为空")
    if mode not in ("add", "set"):
        raise HTTPException(status_code=400, detail="mode 仅支持 add / set")
    updated, failed = [], []
    for did in ids:
        doc = session.get(KnowledgeDocument, str(did))
        if not doc:
            failed.append({"id": str(did), "reason": "文档不存在"})
            continue
        existing = _safe_json(doc.tags) or []
        if not isinstance(existing, list):
            existing = []
        merged = tags if mode == "set" else list(dict.fromkeys([*existing, *tags]))
        colors = _safe_json(doc.tag_colors) or {}
        if not isinstance(colors, dict):
            colors = {}
        for name, color in tag_colors.items():
            if name in merged:
                colors[name] = color
        for name in merged:
            colors.setdefault(name, "primary")
        colors = {k: v for k, v in colors.items() if k in merged}
        doc.tags = json.dumps(merged, ensure_ascii=False)
        doc.tag_colors = json.dumps(colors, ensure_ascii=False)
        updated.append(doc.id)
    session.commit()
    return {"updated": updated, "failed": failed}


@router.post("/knowledge/documents/batch-delete")
def batch_delete_knowledge(payload: dict = Body(...), session: Session = Depends(get_session)) -> dict:
    """批量删除知识文档（N-3）：返回成功/失败明细。"""
    ids = payload.get("ids") or []
    if not isinstance(ids, list) or not ids:
        raise HTTPException(status_code=400, detail="ids 不能为空")
    deleted, failed = [], []
    for did in ids:
        doc = session.get(KnowledgeDocument, str(did))
        if not doc:
            failed.append({"id": str(did), "reason": "文档不存在"})
            continue
        session.delete(doc)
        deleted.append(str(did))
    session.commit()
    return {"deleted": deleted, "failed": failed}


@router.patch("/knowledge/documents/{doc_id}")
def update_knowledge_doc(doc_id: str, payload: dict = Body(...), session: Session = Depends(get_session)) -> dict:
    """更新知识文档标签（P2-14：标签持久化）。"""
    doc = session.get(KnowledgeDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    if "tags" in payload:
        doc.tags = json.dumps(payload.get("tags") or [], ensure_ascii=False)
    if "tag_colors" in payload:
        doc.tag_colors = json.dumps(payload.get("tag_colors") or {}, ensure_ascii=False)
    session.commit()
    return {"id": doc.id, "tags": _safe_json(doc.tags), "tag_colors": _safe_json(doc.tag_colors)}


@router.get("/search")
def global_search(q: str = "", session: Session = Depends(get_session)) -> dict:
    """全局搜索（P2-10）：聚合项目 / 任务 / 知识库文档（含内容检索）。"""
    ql = (q or "").strip().lower()
    if not ql:
        return {"projects": [], "tasks": [], "documents": []}
    projects = [_project_dict(p) for p in session.query(Project).limit(500).all()
                if ql in (p.name or "").lower() or ql in (p.description or "").lower()]
    tasks = [_task_dict(t) for t in session.query(Task).limit(1000).all()
             if ql in (t.goal or "").lower()]
    docs = []
    for d in session.query(KnowledgeDocument).limit(1000).all():
        if ql in (d.title or "").lower() or ql in (d.content or "").lower():
            docs.append({"id": d.id, "title": d.title, "tags": _safe_json(d.tags)})
    return {"projects": projects, "tasks": tasks, "documents": docs}