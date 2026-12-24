#!/usr/bin/env python3
"""CodeLens 代码审查独立分析器（只读；纯标准库，可选 bandit）。

来源：CodeLens 后端 `adapters/workswarm_adapter.py` 降级模式下的本地分析逻辑
（文件解析 + 文件内容规则 + 可选 bandit 静态扫描 + goal 相关性排序/过滤 + 证据核验）。
本脚本只读取项目文件，不修改任何源码，不联网。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

SKIP_DIRS = {
    ".git", ".svn", ".hg", ".idea", ".vscode",
    "node_modules", "__pycache__", ".pytest_cache", ".mypy_cache",
    "dist", "build", "target", "out", ".next", ".nuxt",
    ".gradle", ".mvn", "venv", ".venv", "env",
}
TEXT_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".kt", ".go",
    ".rs", ".c", ".h", ".cpp", ".hpp", ".cs", ".rb", ".php",
    ".vue", ".svelte", ".html", ".css", ".scss", ".less",
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg",
    ".md", ".txt", ".sh", ".bat", ".sql", ".ets",
}
MAX_TEXT_BYTES = 512 * 1024

_GOAL_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "硬编码": ["硬编码", "密钥", "secret", "password", "passwd", "凭证", "credential",
              "token", "api key", "apikey", "access key", "敏感信息", "加密"],
    "SQL注入": ["sql", "注入", "injection", "查询拼接", "execute", "拼接查询", "参数化"],
    "异常处理": ["异常", "exception", "except", "try", "错误处理", "报错", "吞没"],
    "导入": ["导入", "import", "依赖", "imports", "模块引用"],
    "安全": ["安全", "security", "漏洞", "vulnerability", "风险", "隐患"],
}
_HARDCODE_RE = re.compile(
    r"(?i)\b(password|passwd|pwd|secret|token|api[_-]?key|apikey|access[_-]?key|"
    r"secret[_-]?key|access[_-]?token)\b\s*[:=]\s*['\"][^'\"]{3,}['\"]"
)
_IMPORT_RE = re.compile(r"^\s*(import\s+[\w.]|from\s+[\w.]+\s+import\s)")
_BROAD_EXCEPT_RE = re.compile(r"^\s*except\s*(:\s*$|Exception\s*:\s*$)")
_SEVERITY_WEIGHT = {"critical": 5, "high": 4, "medium": 3, "low": 2, "info": 1}


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _within_root(root: Path, candidate: Path) -> bool:
    try:
        root_r = os.path.realpath(str(root))
        cand_r = os.path.realpath(str(candidate))
        return os.path.commonpath([root_r, cand_r]) == root_r
    except (ValueError, OSError):
        return False


def _read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    except OSError:
        return []


def _iter_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            yield Path(dirpath) / fn


def _mk_finding(
    rel: str, line_no: int, line: str, title: str, category: str,
    description: str, severity: str, suggestion: str,
) -> dict[str, Any]:
    return {
        "title": title,
        "description": description,
        "severity": severity,
        "category": category,
        "impact": "",
        "suggestion": suggestion,
        "confidence": "medium",
        "file_path": rel,
        "line_start": line_no,
        "line_end": line_no,
        "snippet_text": line,
        "snippet_hash": _sha256(line),
        "goal_relevant": False,
        "matched_terms": [],
        "evidence_status": "PENDING",
        "evidence_reason": None,
        "is_assumption": False,
    }


def _rule_findings(rel: str, lines: list[str]) -> list[dict[str, Any]]:
    """基于文件行内容做规则检测（硬编码密钥 / SQL 注入 / 异常过宽 / 导入）。"""
    out: list[dict[str, Any]] = []
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        low = line.lower()
        if _HARDCODE_RE.search(line):
            out.append(_mk_finding(
                rel, idx, line, "疑似硬编码敏感信息", "硬编码",
                f"文件 {rel} 第 {idx} 行疑似硬编码密钥/口令常量，存在凭据泄露风险。",
                "high", "将敏感值移至环境变量或密钥管理服务，避免硬编码入库。",
            ))
            continue
        sql_kw = any(k in low for k in ("select ", "insert ", "update ", "delete ", " where "))
        build_by_concat = (
            "+" in line or "%" in line or ".format(" in low
            or (("f\"" in line or "f'" in line) and "{" in line)
        )
        if (sql_kw and build_by_concat) or (
            ("execute(" in low or "executemany(" in low) and build_by_concat
        ):
            out.append(_mk_finding(
                rel, idx, line, "疑似 SQL 注入风险", "SQL注入",
                f"文件 {rel} 第 {idx} 行疑似通过字符串拼接/格式化构造 SQL，存在注入风险。",
                "high", "改用参数化查询（占位符 + 参数绑定），禁止拼接用户输入。",
            ))
            continue
        if _BROAD_EXCEPT_RE.match(line):
            nxt = lines[idx].strip() if idx < len(lines) else ""
            if nxt == "pass" or stripped.endswith("pass"):
                out.append(_mk_finding(
                    rel, idx, line, "异常处理过宽且静默吞没", "异常处理",
                    f"文件 {rel} 第 {idx} 行捕获过宽异常并直接 pass，问题难以定位。",
                    "medium", "捕获具体异常类型并记录日志或向上抛出。",
                ))
            continue
        if _IMPORT_RE.match(line):
            out.append(_mk_finding(
                rel, idx, line, "导入语句记录", "导入",
                f"文件 {rel} 第 {idx} 行存在导入语句，可用于核对依赖与可见性。",
                "info", "确认导入是否必要、是否引入未使用依赖。",
            ))
    return out


def _bandit_findings(root: Path, py_files: list[str]) -> tuple[bool, list[dict[str, Any]], str]:
    """可选真实 bandit 扫描；不可用时返回 tool_unavailable，不伪造告警。"""
    exe = shutil.which("bandit")
    if not exe:
        return False, [], "tool_unavailable"
    try:
        proc = subprocess.run(
            [exe, "-f", "json", "-q", "-r", str(root)],
            capture_output=True, text=True, timeout=120,
        )
    except (subprocess.TimeoutExpired, OSError):
        return False, [], "tool_unavailable"
    try:
        parsed = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return False, [], "tool_unavailable"
    sev_map = {"HIGH": "high", "MEDIUM": "medium", "LOW": "low"}
    out: list[dict[str, Any]] = []
    root_r = os.path.realpath(str(root))
    lines_cache: dict[str, list[str]] = {}
    for r in parsed.get("results", []) or []:
        fn = str(r.get("filename") or "")
        try:
            cand = os.path.realpath(fn if os.path.isabs(fn) else os.path.join(root_r, fn))
            if os.path.commonpath([root_r, cand]) != root_r:
                continue
            rel = Path(cand).relative_to(root_r).as_posix()
        except (ValueError, OSError):
            continue
        line_no = int(r.get("line_number", 0) or 0)
        if rel not in lines_cache:
            lines_cache[rel] = _read_lines(root / rel)
        lines = lines_cache[rel]
        if not (1 <= line_no <= len(lines)):
            continue
        snippet = lines[line_no - 1]
        out.append(_mk_finding(
            rel, line_no, snippet,
            f"静态扫描告警 {r.get('test_id', '')}".strip(),
            "安全", str(r.get("issue_text", "bandit 静态扫描命中的风险")),
            sev_map.get(str(r.get("issue_severity", "")).upper(), "medium"),
            "根据 bandit 告警类型修复对应问题。",
        ))
    return True, out, "ok"


def _match_goal(goal: str) -> tuple[set[str], set[str]]:
    goal_l = (goal or "").lower()
    cats: set[str] = set()
    terms: set[str] = set()
    for cat, kws in _GOAL_CATEGORY_KEYWORDS.items():
        for kw in kws:
            if kw.lower() in goal_l:
                cats.add(cat)
                terms.add(kw)
    return cats, terms


def _requirement_mappings(goal: str, findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    maps: list[dict[str, Any]] = []
    raw_items = re.split(r"[、,，;；]|以及|和|及", goal or "")
    points: list[str] = []
    for it in raw_items:
        p = re.sub(
            r"^(只审查|仅审查|只看|审查|检查|查看|看看|帮我|请|看一下)+", "", it.strip()
        ).strip()
        if p:
            points.append(p)
    for p in points[:5]:
        hit = next(
            (f for f in findings
             if p.lower() in f"{f['title']}{f['description']}{f['category']}".lower()),
            None,
        )
        if hit:
            maps.append({
                "requirement": p, "status": "found",
                "evidence_file": hit["file_path"], "evidence_line": str(hit["line_start"]),
                "note": "本次分析命中相关结论",
            })
        else:
            maps.append({
                "requirement": p, "status": "not_found",
                "evidence_file": "", "evidence_line": "",
                "note": "本次分析范围内未命中对应实现",
            })
    maps.append({
        "requirement": "（审查目标未明确的需求项）", "status": "unknown",
        "evidence_file": "", "evidence_line": "",
        "note": "材料不足，无法判断",
    })
    return maps


def _verify_finding(root: Path, f: dict[str, Any]) -> tuple[str, Optional[str]]:
    """对单条结论绑定证据做程序化核验（路径沙箱 / 行号范围 / 片段 sha256）。"""
    rel = str(f.get("file_path") or "")
    if not rel or os.path.isabs(rel) or ".." in Path(rel).parts:
        return "FAILED", "路径越界（超出项目根目录）"
    path = root / rel
    if not _within_root(root, path):
        return "FAILED", "路径越界（超出项目根目录）"
    if not path.is_file():
        return "FAILED", "路径不存在"
    lines = _read_lines(path)
    ls, le = int(f.get("line_start", 0)), int(f.get("line_end", 0))
    if ls < 1 or le < ls or le > len(lines):
        return "FAILED", "行号越界"
    snippet = "".join(lines[ls - 1:le])
    if _sha256(snippet) != f.get("snippet_hash"):
        return "FAILED", "指纹不匹配"
    return "PASSED", None


def analyze(root: Path, goal: str, use_bandit: bool, demo_tamper: bool) -> dict[str, Any]:
    all_files: list[str] = []
    py_files: list[str] = []
    for path in _iter_files(root):
        if not path.is_file() or not _within_root(root, path):
            continue
        ext = path.suffix.lower()
        if ext not in TEXT_EXTS:
            continue
        rel = path.relative_to(root).as_posix()
        all_files.append(rel)
        if ext == ".py":
            try:
                if path.stat().st_size <= MAX_TEXT_BYTES:
                    py_files.append(rel)
            except OSError:
                continue
    all_files.sort()
    py_files.sort()

    findings: list[dict[str, Any]] = []
    for rel in py_files:
        findings.extend(_rule_findings(rel, _read_lines(root / rel)))

    bandit_available = False
    bandit_status = "disabled"
    if use_bandit:
        bandit_available, bandit_findings, bandit_status = _bandit_findings(root, py_files)
        findings.extend(bandit_findings)

    matched_cats, matched_terms = _match_goal(goal)
    for f in findings:
        terms: set[str] = set()
        if f["category"] in matched_cats:
            terms.add(f["category"])
        text = f"{f['title']} {f['description']} {f['category']}".lower()
        for kw in matched_terms:
            if kw.lower() in text:
                terms.add(kw)
        f["matched_terms"] = sorted(terms)
        f["goal_relevant"] = bool(terms)

    only_scope = any(k in (goal or "") for k in ("只审查", "仅审查", "只看", "只需要", "仅需"))
    if only_scope and matched_cats:
        findings = [f for f in findings if f["goal_relevant"]]

    if demo_tamper and py_files:
        findings.append(_mk_finding(
            py_files[0], 9999, "", "异常处理缺失（证据篡改演示）",
            "异常处理",
            "该结论的行号被故意篡改为越界值，核验脚本应驳回并降级为假设。",
            "medium", "补充 try/except 并记录日志。",
        ))
        findings[-1]["snippet_hash"] = "tampered_for_demo"

    findings.sort(key=lambda f: (
        not f["goal_relevant"],
        -_SEVERITY_WEIGHT.get(f["severity"], 0),
        f["file_path"], f["line_start"], f["title"],
    ))

    passed = 0
    for i, f in enumerate(findings, start=1):
        status, reason = _verify_finding(root, f)
        f["evidence_status"] = status
        f["evidence_reason"] = reason
        f["is_assumption"] = status != "PASSED"
        if status == "PASSED":
            passed += 1
        f["finding_id"] = f"F-{i:03d}"
    # 以 finding_id 为第一列，便于阅读
    findings = [{"finding_id": f.pop("finding_id"), **f} for f in findings]

    return {
        "summary": {
            "goal": goal,
            "files_scanned": len(all_files),
            "python_files_analyzed": len(py_files),
            "total_findings": len(findings),
            "passed": passed,
            "assumptions": len(findings) - passed,
            "goal_relevant": sum(1 for f in findings if f["goal_relevant"]),
            "applied_categories": sorted(matched_cats),
            "only_scope_filter": bool(only_scope and matched_cats),
            "bandit": {"available": bandit_available, "status": bandit_status},
            "demo_tamper": bool(demo_tamper),
            "data_source": "local-analysis",
        },
        "findings": findings,
        "requirement_mappings": _requirement_mappings(goal, findings),
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="CodeLens 代码审查独立分析器（只读）：规则检测 + 可选 bandit + goal 相关性 + 证据核验"
    )
    parser.add_argument("--root", required=True, help="待审查项目目录")
    parser.add_argument("--goal", default="", help="自然语言审查目标，如：审查硬编码密钥 / 只审查 SQL 注入")
    parser.add_argument("--no-bandit", action="store_true", help="不调用 bandit（结果可跨环境复现）")
    parser.add_argument("--demo-tamper", action="store_true", help="追加一条越界证据结论，演示核验拦截与降级")
    args = parser.parse_args(argv)

    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        json.dump({"error": "项目目录不存在"}, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 2
    result = analyze(root, args.goal, not args.no_bandit, args.demo_tamper)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
