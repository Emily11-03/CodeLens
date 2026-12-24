#!/usr/bin/env python3
"""CodeLens 私有知识库本地存储（只读检索 + 显式增删；纯标准库）。

将规范/文档保存为本地 JSON 知识库，按关键词召回（标题命中 3 分 / 正文命中 2 分），
作为审查或专项任务的辅助证据来源。参考 CodeLens `services/knowledge_service.py` 的检索口径。
不联网、不调用大模型。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

DEFAULT_STORE = "kb.json"


def _load(store: Path) -> dict[str, Any]:
    if not store.exists():
        return {"documents": []}
    try:
        data = json.loads(store.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"documents": []}
    if not isinstance(data, dict) or not isinstance(data.get("documents"), list):
        return {"documents": []}
    return data


def _save(store: Path, data: dict[str, Any]) -> None:
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _next_id(docs: list[dict[str, Any]]) -> str:
    nums = []
    for d in docs:
        m = re.fullmatch(r"doc-(\d+)", str(d.get("doc_id", "")))
        if m:
            nums.append(int(m.group(1)))
    return f"doc-{(max(nums) + 1) if nums else 1}"


def _clean_tags(raw: str) -> list[str]:
    return [t.strip() for t in (raw or "").split(",") if t.strip()]


def cmd_add(store: Path, args: argparse.Namespace) -> int:
    content = args.content
    if args.content_file:
        try:
            content = Path(args.content_file).read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            json.dump({"ok": False, "error": f"读取内容文件失败: {e}"}, sys.stdout, ensure_ascii=False, indent=2)
            print()
            return 2
    content = (content or "").strip()
    title = (args.title or "").strip()
    if not title or not content:
        json.dump({"ok": False, "error": "title 与 content 均不能为空"}, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 2
    if "\x00" in content:
        json.dump({"ok": False, "error": "内容包含二进制字节，拒绝写入知识库"}, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 2
    data = _load(store)
    doc = {
        "doc_id": _next_id(data["documents"]),
        "title": title,
        "content": content,
        "tags": _clean_tags(args.tags),
        "source_type": "local",
        "status": "ready",
    }
    data["documents"].append(doc)
    _save(store, data)
    out = {k: v for k, v in doc.items() if k != "content"}
    out["ok"] = True
    out["content_chars"] = len(content)
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


def cmd_search(store: Path, args: argparse.Namespace) -> int:
    q = (args.q or "").strip()
    if not q:
        json.dump({"results": [], "q": q}, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 0
    data = _load(store)
    ql = q.lower()
    results = []
    for d in data["documents"]:
        if d.get("status", "ready") != "ready":
            continue
        title = str(d.get("title", ""))
        content = str(d.get("content", ""))
        score = 0
        if ql in title.lower():
            score += 3
        snippet = content[:80]
        if ql in content.lower():
            score += 2
            idx = content.lower().find(ql)
            snippet = content[max(0, idx - 30):idx + len(q) + 30]
        if score > 0:
            results.append({
                "doc_id": d.get("doc_id", ""), "title": title, "score": score,
                "snippet": snippet, "tags": d.get("tags", []),
                "source_type": d.get("source_type", "local"),
            })
    results.sort(key=lambda x: -x["score"])
    json.dump({"results": results, "q": q}, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


def cmd_list(store: Path, args: argparse.Namespace) -> int:
    data = _load(store)
    docs = [
        {"doc_id": d.get("doc_id", ""), "title": d.get("title", ""),
         "tags": d.get("tags", []), "status": d.get("status", "ready"),
         "content_chars": len(str(d.get("content", "")))}
        for d in data["documents"]
    ]
    json.dump({"documents": docs, "total": len(docs)}, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


def cmd_remove(store: Path, args: argparse.Namespace) -> int:
    data = _load(store)
    before = len(data["documents"])
    data["documents"] = [d for d in data["documents"] if d.get("doc_id") != args.doc_id]
    removed = before - len(data["documents"])
    if removed:
        _save(store, data)
    json.dump({"ok": bool(removed), "removed": removed, "doc_id": args.doc_id},
              sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0 if removed else 1


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="CodeLens 私有知识库本地存储")
    parser.add_argument("--store", default=DEFAULT_STORE, help="知识库 JSON 文件路径（默认 kb.json）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="导入一篇文档")
    p_add.add_argument("--title", required=True)
    p_add.add_argument("--content", default="")
    p_add.add_argument("--content-file", default="")
    p_add.add_argument("--tags", default="", help="逗号分隔标签，如：安全,规范")
    p_add.set_defaults(func=cmd_add)

    p_search = sub.add_parser("search", help="关键词检索（标题 3 分 / 正文 2 分）")
    p_search.add_argument("--q", required=True)
    p_search.set_defaults(func=cmd_search)

    p_list = sub.add_parser("list", help="列出全部文档")
    p_list.set_defaults(func=cmd_list)

    p_remove = sub.add_parser("remove", help="按 doc_id 删除文档")
    p_remove.add_argument("--doc-id", required=True)
    p_remove.set_defaults(func=cmd_remove)

    args = parser.parse_args(argv)
    return args.func(Path(args.store), args)


if __name__ == "__main__":
    raise SystemExit(main())
