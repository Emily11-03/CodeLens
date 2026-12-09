"""知识库服务（M-01）：检索与提纲生成纯逻辑，路由仅做校验与响应。"""
from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from codelens.models.orm import KnowledgeDocument


def generate_outline(content: str) -> str:
    """从内容生成知识提纲（按段落首行提取）。"""
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    if not lines:
        return ""
    # 取前 10 个非空行作为提纲
    return "\n".join(lines[:10])


def search_documents(session: Session, q: str, project_id: Optional[str] = None) -> dict:
    """知识库检索（关键词召回 + 来源引用）。检索结果作为辅助证据引用。"""
    if not q.strip():
        return {"results": [], "q": q}
    query = session.query(KnowledgeDocument)
    if project_id:
        query = query.filter(KnowledgeDocument.project_id == project_id)
    docs = query.all()
    results = []
    ql = q.lower()
    for d in docs:
        score = 0
        if ql in d.title.lower():
            score += 3
        if ql in d.content.lower():
            score += 2
            idx = d.content.lower().find(ql)
            snippet = d.content[max(0, idx - 30):idx + len(q) + 30]
        else:
            snippet = d.content[:80]
        if score > 0:
            results.append({
                "doc_id": d.id, "title": d.title, "score": score,
                "snippet": snippet, "source_type": d.source_type,
            })
    results.sort(key=lambda x: -x["score"])
    return {"results": results, "q": q}