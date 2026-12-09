"""分享令牌服务（M-01）：过期清理 / 多链接列表 / 单链接撤销。

令牌读取与签发仍留在路由层（涉及请求体校验与响应拼接），此处仅承载可复用的数据操作。
"""
from __future__ import annotations

from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from codelens.db.clock import utcnow
from codelens.models.orm import ShareToken, Task


def list_shares(session: Session, task_id: str) -> dict:
    """N-01：列出该任务全部分享链接（多链接管理，含过期 / 撤销状态）。"""
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    rows = (
        session.query(ShareToken)
        .filter(ShareToken.task_id == task_id)
        .order_by(ShareToken.created_at.desc())
        .all()
    )
    now = utcnow()
    items = []
    for st in rows:
        expired = st.expires_at < now
        items.append({
            "id": st.id,
            "created_at": st.created_at.isoformat() if st.created_at else None,
            "expires_at": st.expires_at.isoformat() if st.expires_at else None,
            "remaining_seconds": max(int((st.expires_at - now).total_seconds()), 0) if not expired else 0,
            "access_count": int(st.access_count or 0),
            "last_accessed_at": st.last_accessed_at.isoformat() if st.last_accessed_at else None,
            "revoked": bool(st.revoked),
            "expired": expired,
            "active": (not st.revoked) and (not expired),
        })
    return {"items": items, "active_count": sum(1 for i in items if i["active"])}


def revoke_single_share(session: Session, task_id: str, share_id: str) -> dict:
    """N-01：按链接标识撤销单个分享令牌（避免误撤他人链接）。"""
    st = session.get(ShareToken, share_id)
    if not st or st.task_id != task_id:
        raise HTTPException(status_code=404, detail="分享链接不存在")
    st.revoked = True
    session.commit()
    return {"revoked": True, "id": share_id}


def purge_expired_shares(session: Session, retention_days: int = 7) -> int:
    """N-01：清理过期或已撤销超过保留期的分享令牌，降低数据留存（启动时调用）。

    返回清理条数。
    """
    now = utcnow()
    cutoff = now - timedelta(days=retention_days)
    deleted = session.query(ShareToken).filter(
        ShareToken.expires_at < now
    ).delete(synchronize_session=False)
    deleted += session.query(ShareToken).filter(
        ShareToken.revoked == True,  # noqa: E712
        ShareToken.created_at < cutoff,
    ).delete(synchronize_session=False)
    session.commit()
    return int(deleted or 0)