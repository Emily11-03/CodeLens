"""序列化层（M-3：从 routes.py 拆分出的纯序列化/SSE 拼装工具）。

这些函数不含业务编排，仅把 ORM 实体转为可 JSON 序列化的 dict / SSE 文本。
从 routes 抽出后，routes 通过顶部 import 复用，降低单文件复杂度与职责混排。
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from codelens.config import settings
from codelens.models.orm import (
    Project, Task, Finding, Evidence, Report, KnowledgeDocument,
    CodeMindNote, ExperimentOutline, MeetingAnalyzeResult, RiskPredictResult,
)


def _json_default(o):
    """统一 JSON 序列化兜底（P0-1）：datetime→isoformat、Enum→value、其它→str。"""
    if isinstance(o, datetime):
        return o.isoformat()
    if hasattr(o, "value"):
        return getattr(o, "value")
    return str(o)


def _sse(obj: dict, event_id: Optional[int] = None) -> str:
    """拼装一条 SSE 事件；event_id 作为 id 字段用于断线续传游标（N-05）。"""
    prefix = f"id: {event_id}\n" if event_id is not None else ""
    return f"{prefix}data: {json.dumps(obj, ensure_ascii=False, default=_json_default)}\n\n"


def _parse_dt(s) -> Optional[datetime]:
    """把 ISO 字符串转为 datetime，None/空值返回 None。"""
    if not s:
        return None
    if isinstance(s, datetime):
        return s
    try:
        return datetime.fromisoformat(str(s))
    except (ValueError, TypeError):
        return None


def _safe_json(raw):
    """把 JSON 字符串安全解析为对象；非法则原样返回。"""
    if not raw:
        return []
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return raw


def _project_dict(p: Project) -> dict:
    return {"id": p.id, "name": p.name, "description": p.description,
            "language": p.language, "root_path": p.root_path,
            "created_at": p.created_at.isoformat() if p.created_at else None}


def _task_dict(t: Task) -> dict:
    return {"id": t.id, "project_id": t.project_id, "goal": t.goal,
            "status": t.status, "task_type": getattr(t, "task_type", "code_review"),
            "archived": bool(getattr(t, "archived", False)),
            "error_message": t.error_message,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "started_at": t.started_at.isoformat() if t.started_at else None,
            "finished_at": t.finished_at.isoformat() if t.finished_at else None,
            "data_source": "degrade" if settings.WORKSWARM_DEGRADE else "live"}


def _task_detail_dict(t: Task) -> dict:
    d = _task_dict(t)
    d["subtasks"] = [
        {"id": s.id, "title": s.title, "description": s.description,
         "status": s.status, "order_index": s.order_index,
         "tool_calls": [
             {"id": tc.id, "tool_name": tc.tool_name, "success": tc.success,
              "error_message": tc.error_message, "output_result": tc.output_result,
              "started_at": tc.started_at.isoformat() if tc.started_at else None,
              "finished_at": tc.finished_at.isoformat() if tc.finished_at else None}
             for tc in s.tool_calls
         ]}
        for s in t.subtasks
    ]
    d["findings"] = [_finding_dict(f) for f in t.findings]
    # 结论统计汇总（PPT第15页线框要求）
    formal = [f for f in t.findings if not f.is_assumption]
    assumptions = [f for f in t.findings if f.is_assumption]
    d["summary_stats"] = {
        "total_findings": len(t.findings),
        "formal": len(formal),
        "assumptions": len(assumptions),
        "file_count": _count_project_files(t.project),
    }
    return d


def _count_project_files(project: Project) -> int:
    """统计项目文件数。"""
    root = Path(project.root_path) if project.root_path else None
    if not root or not root.is_dir():
        return 0
    return sum(1 for p in root.rglob("*") if p.is_file())


def _finding_dict(f: Finding) -> dict:
    return {"id": f.id, "title": f.title, "description": f.description,
            "severity": f.severity, "category": f.category, "impact": f.impact,
            "suggestion": f.suggestion, "confidence": f.confidence,
            "stable_hash": f.stable_hash, "is_assumption": f.is_assumption,
            "evidence_id": f.evidence_id,
            "evidence": _evidence_dict(f.evidence) if f.evidence else None}


def _finding_diff_item(f: Finding) -> dict:
    return {"id": f.id, "title": f.title, "severity": f.severity,
            "category": f.category, "stable_hash": f.stable_hash,
            "is_assumption": f.is_assumption}


def _evidence_dict(ev: Evidence) -> dict:
    return {"id": ev.id, "file_path": ev.file_path,
            "line_start": ev.line_start, "line_end": ev.line_end,
            "snippet_hash": ev.snippet_hash, "snippet_text": ev.snippet_text,
            "checked": ev.checked, "check_passed": ev.check_passed,
            "check_reason": ev.check_reason}


def _knowledge_dict(d: KnowledgeDocument) -> dict:
    return {"id": d.id, "project_id": d.project_id, "title": d.title,
            "content": d.content, "outline": d.outline,
            "source_type": d.source_type, "doc_version": d.doc_version,
            "doc_type": getattr(d, "doc_type", "manual"),
            "source_project_id": getattr(d, "source_project_id", None),
            "status": getattr(d, "status", "ready"),
            "generated_task_id": getattr(d, "generated_task_id", None),
            "tags": _safe_json(getattr(d, "tags", None)) or [],
            "tag_colors": _safe_json(getattr(d, "tag_colors", None)) or {},
            "created_at": d.created_at.isoformat() if d.created_at else None}


def _report_dict(r: Report) -> dict:
    return {"id": r.id, "task_id": r.task_id,
            "summary": r.summary, "scope": r.scope,
            "overall_conclusion": r.overall_conclusion,
            "findings": json.loads(r.findings_json) if r.findings_json else [],
            "evidences": json.loads(r.evidences_json) if r.evidences_json else [],
            "requirement_mapping": json.loads(r.requirement_mapping_json) if r.requirement_mapping_json else [],
            "pending_items": json.loads(r.pending_items_json) if r.pending_items_json else [],
            "execution_log": r.execution_log, "disclaimer": r.disclaimer,
            "meta": json.loads(r.meta_json) if r.meta_json else {},
            "created_at": r.created_at.isoformat() if r.created_at else None}


def _code_mind_note_dict(o: CodeMindNote) -> dict:
    return {"id": o.id, "task_id": o.task_id, "project_id": o.project_id,
            "content": o.content, "outline": _safe_json(o.outline),
            "evidence_refs": _safe_json(o.evidence_refs),
            "knowledge_doc_refs": _safe_json(o.knowledge_doc_refs),
            "data_source": "degrade" if settings.WORKSWARM_DEGRADE else "live",
            "created_at": o.created_at.isoformat() if o.created_at else None}


def _experiment_outline_dict(o: ExperimentOutline) -> dict:
    return {"id": o.id, "task_id": o.task_id, "project_id": o.project_id,
            "source_file_id": o.source_file_id, "outline_content": o.outline_content,
            "knowledge_points": _safe_json(o.knowledge_points),
            "evidence_refs": _safe_json(o.evidence_refs),
            "data_source": "degrade" if settings.WORKSWARM_DEGRADE else "live",
            "created_at": o.created_at.isoformat() if o.created_at else None}


def _meeting_result_dict(o: MeetingAnalyzeResult) -> dict:
    return {"id": o.id, "task_id": o.task_id, "project_id": o.project_id,
            "source_file_id": o.source_file_id,
            "requirements": _safe_json(o.requirements),
            "todos": _safe_json(o.todos), "risks": _safe_json(o.risks),
            "evidence_refs": _safe_json(o.evidence_refs),
            "data_source": "degrade" if settings.WORKSWARM_DEGRADE else "live",
            "created_at": o.created_at.isoformat() if o.created_at else None}


def _risk_result_dict(o: RiskPredictResult) -> dict:
    return {"id": o.id, "task_id": o.task_id, "project_id": o.project_id,
            "risk_level": o.risk_level, "risks": _safe_json(o.risks),
            "evidence_refs": _safe_json(o.evidence_refs),
            "data_source": "degrade" if settings.WORKSWARM_DEGRADE else "live",
            "created_at": o.created_at.isoformat() if o.created_at else None}