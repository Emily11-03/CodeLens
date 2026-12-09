"""报告计算服务（M-01）：三个指标与跨版本 diff 的计算，路由仅做校验与响应。"""
from __future__ import annotations

import json

from sqlalchemy.orm import Session

from codelens.api.serializers import _finding_diff_item
from codelens.config import settings
from codelens.models.orm import Evidence, Finding, Task


def compute_metrics(session: Session, task: Task) -> dict:
    """计算三个指标：证据可定位率 / 结论可复现率 / 误报抑制率（口径由脚本自动统计）。"""
    task_id = task.id
    evidences = session.query(Evidence).filter(Evidence.task_id == task_id).all()
    findings = session.query(Finding).filter(Finding.task_id == task_id).all()

    # 指标1：证据可定位率 = 通过脚本校验的 evidence 数 / 全部 evidence 数
    total_ev = len(evidences)
    passed_ev = sum(1 for e in evidences if e.check_passed)
    evidence_locatable_rate = (passed_ev / total_ev) if total_ev > 0 else 0.0

    # 指标2：结论可复现率 = 两次运行指纹重合的 finding 数 / 基准（上一次同类型）任务 finding 总数
    # P2-1：仅在【同项目 + 同任务类型】的最近一次任务间比对；分母固定为基准任务，避免跨类型误比。
    prev_task = (
        session.query(Task)
        .filter(
            Task.project_id == task.project_id,
            Task.id != task_id,
            Task.task_type == task.task_type,
        )
        .order_by(Task.created_at.desc())
        .first()
    )
    repro_overlap = None
    repro_base = None
    if prev_task:
        prev_hashes = {
            f.stable_hash for f in
            session.query(Finding).filter(Finding.task_id == prev_task.id).all()
            if f.stable_hash
        }
        curr_hashes = {f.stable_hash for f in findings if f.stable_hash}
        overlap = len(curr_hashes & prev_hashes)
        repro_overlap = overlap
        repro_base = len(prev_hashes)
        reproducibility_rate = (overlap / repro_base) if repro_base else None
    else:
        reproducibility_rate = None  # 无历史任务，无法计算

    # 指标3：误报抑制率 = 1 - (归并后有效发现 / 扫描器原始告警)
    valid_findings = sum(1 for f in findings if not f.is_assumption)
    raw_alerts = 0
    for st in task.subtasks:
        for tc in st.tool_calls:
            if tc.tool_name == "bandit_scan" and tc.output_result:
                try:
                    out = json.loads(tc.output_result)
                    raw_alerts += len(out.get("parsed", {}).get("results", [])) or out.get("issues_count", 0) or 0
                except (json.JSONDecodeError, TypeError):
                    pass
    if raw_alerts > 0:
        false_positive_suppression = max(0.0, 1.0 - valid_findings / raw_alerts)
    else:
        false_positive_suppression = None

    return {
        "task_id": task_id,
        "evidence_locatable_rate": round(evidence_locatable_rate, 4),
        "evidence_total": total_ev,
        "evidence_passed": passed_ev,
        "reproducibility_rate": round(reproducibility_rate, 4) if reproducibility_rate is not None else None,
        "reproducibility_overlap": repro_overlap,
        "reproducibility_base": repro_base,
        "has_previous_run": prev_task is not None,
        "previous_task_id": prev_task.id if prev_task else None,
        "false_positive_suppression": round(false_positive_suppression, 4) if false_positive_suppression is not None else None,
        "valid_findings": valid_findings,
        "raw_alerts": raw_alerts,
        # P1-2：标注数据来源（降级模拟 / 真实平台），供前端/报告如实展示
        "data_source": "degrade" if settings.WORKSWARM_DEGRADE else "live",
    }


def compute_diff(session: Session, task: Task, compare_to: str = "") -> dict:
    """跨版本 diff：识别已消失 / 仍存在 / 新增的 finding（基于稳定指纹 stable_hash 比对）。"""
    task_id = task.id
    # 若未指定比对目标，取同项目 + 同任务类型的最近一次其他任务（P2-1：避免跨类型误比）
    if not compare_to:
        prev = (
            session.query(Task)
            .filter(
                Task.project_id == task.project_id,
                Task.id != task_id,
                Task.task_type == task.task_type,
            )
            .order_by(Task.created_at.desc())
            .first()
        )
        if not prev:
            return {"task_id": task_id, "diff": None, "note": "无同类型历史任务可比对"}
        compare_to = prev.id

    curr_findings = session.query(Finding).filter(Finding.task_id == task_id).all()
    prev_findings = session.query(Finding).filter(Finding.task_id == compare_to).all()

    curr_map = {f.stable_hash: f for f in curr_findings if f.stable_hash}
    prev_map = {f.stable_hash: f for f in prev_findings if f.stable_hash}

    curr_set = set(curr_map.keys())
    prev_set = set(prev_map.keys())

    persisted = curr_set & prev_set   # 仍存在
    disappeared = prev_set - curr_set  # 已消失
    added = curr_set - prev_set        # 新增

    return {
        "task_id": task_id,
        "compare_to": compare_to,
        "summary": {
            "persisted": len(persisted),
            "disappeared": len(disappeared),
            "added": len(added),
        },
        "persisted": [_finding_diff_item(curr_map[h]) for h in persisted],
        "disappeared": [_finding_diff_item(prev_map[h]) for h in disappeared],
        "added": [_finding_diff_item(curr_map[h]) for h in added],
    }