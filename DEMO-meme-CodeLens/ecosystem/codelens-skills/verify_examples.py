#!/usr/bin/env python3
"""校验 codelens-skills 下全部 Skill：结构规范 + 示例可复现。"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ERRORS: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        ERRORS.append(msg)


def run_json(cmd: list[str], cwd: Path) -> dict:
    r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"exit {r.returncode}: {' '.join(cmd)}\n{r.stderr[:400]}\n{r.stdout[:400]}")
    return json.loads(r.stdout)


def check_metadata() -> None:
    skill_dirs = []
    for group in ("common", "student", "engineer"):
        g = ROOT / group
        if not g.is_dir():
            ERRORS.append(f"missing group dir: {group}")
            continue
        for d in sorted(g.iterdir()):
            if d.is_dir():
                skill_dirs.append(d)
    check(len(skill_dirs) == 12, f"expect 12 skill dirs, got {len(skill_dirs)}")
    for d in skill_dirs:
        name = d.name
        for req in ("SKILL.md", "manifest.json", "README.md", "LICENSE", "schema/input.json", "schema/output.json"):
            check((d / req).is_file(), f"{name}: missing {req}")
        skill_md = (d / "SKILL.md").read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", skill_md, re.S)
        check(bool(m), f"{name}: SKILL.md missing YAML frontmatter")
        if m:
            fm = m.group(1)
            check(f"name: {name}" in fm, f"{name}: frontmatter name mismatch")
            check("description:" in fm, f"{name}: frontmatter missing description")
            check("version:" in fm, f"{name}: frontmatter missing version")
            check("tags:" in fm, f"{name}: frontmatter missing tags")
        manifest = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        check(manifest.get("name") == name, f"{name}: manifest name mismatch")
        check(bool(manifest.get("entrypoint")) and (d / manifest["entrypoint"]).is_file(), f"{name}: invalid entrypoint")
        for key in ("version", "description", "runtime", "license", "inputs", "outputs"):
            check(key in manifest, f"{name}: manifest missing {key}")
        for sc in ("schema/input.json", "schema/output.json"):
            json.loads((d / sc).read_text(encoding="utf-8"))
        icon = ROOT / "icons" / f"{name}.png"
        check(icon.is_file(), f"{name}: missing icon icons/{name}.png")
        if icon.is_file():
            check(icon.stat().st_size <= 5 * 1024 * 1024, f"{name}: icon > 5MB")
            head = icon.read_bytes()[:8]
            check(head == b"\x89PNG\r\n\x1a\n", f"{name}: icon not PNG")


def check_examples() -> None:
    def cmp_json(skill: str, cmd: list[str], expected: str) -> None:
        d = ROOT / skill
        got = run_json(cmd, d)
        want = json.loads((d / expected).read_text(encoding="utf-8"))
        check(got == want, f"{skill}: output != {expected}")

    py = sys.executable
    node = "node"

    cr = "common/codelens-code-review"
    cmp_json(cr, [py, "scripts/code_review.py", "--root", "examples/sample-project", "--goal", "审查硬编码", "--no-bandit"], "examples/expected_goal_hardcode.json")
    cmp_json(cr, [py, "scripts/code_review.py", "--root", "examples/sample-project", "--goal", "只审查 SQL 注入", "--no-bandit"], "examples/expected_goal_sql_only.json")

    cmp_json("common/codelens-prompt-optimize", [node, "scripts/optimize_prompt.mjs", "--file", "examples/input.txt", "--tags", "需求,教育"], "examples/expected_output.json")

    # knowledge base: temp store
    kb = ROOT / "common/codelens-knowledge-base"
    with tempfile.TemporaryDirectory() as td:
        store = Path(td) / "kb.json"
        for title, cf, tags in [
            ("安全编码规范", "examples/docs/security-guide.md", "安全,规范"),
            ("代码审查清单", "examples/docs/review-checklist.md", "审查,证据"),
        ]:
            r = subprocess.run([py, "scripts/kb_store.py", "--store", str(store), "add",
                                "--title", title, "--content-file", cf, "--tags", tags],
                               cwd=str(kb), capture_output=True, text=True, encoding="utf-8")
            check(r.returncode == 0, f"kb add failed: {r.stderr[:200]}")
        got = run_json([py, "scripts/kb_store.py", "--store", str(store), "search", "--q", "硬编码"], kb)
        want = json.loads((kb / "examples/expected_search.json").read_text(encoding="utf-8"))
        check(got == want, "knowledge-base: search output mismatch")

    cmp_json("student/codelens-mind-note", [node, "scripts/render_note.mjs", "--file", "examples/input.json"], "examples/expected_output.json")
    cmp_json("student/codelens-exp-outline", [node, "scripts/build_outline.mjs", "--file", "examples/input.txt", "--name", "实验三_哈希证据指纹校验.md"], "examples/expected_output.json")
    cmp_json("student/codelens-courseware-assist", [node, "scripts/generate_courseware.mjs", "--file", "examples/input.txt"], "examples/expected_output.json")
    cmp_json("student/codelens-report-review", [node, "scripts/review_report.mjs", "--file", "examples/input.txt"], "examples/expected_output.json")
    cmp_json("engineer/codelens-meeting-parse", [node, "scripts/build_artifacts.mjs", "--file", "examples/input.json"], "examples/expected_output.json")
    cmp_json("engineer/codelens-risk-predict", [node, "scripts/expand_risks.mjs", "--file", "examples/input.json"], "examples/expected_output.json")
    cmp_json("engineer/codelens-srs-generate", [node, "scripts/generate_srs.mjs", "--file", "examples/input.txt",
                                                 "--project", "课程实验管理系统", "--tags", "教育,实验",
                                                 "--role", "学生与教师", "--now", "2026-12-23 16:00:00"], "examples/expected_output.json")
    cmp_json("engineer/codelens-design-generate", [node, "scripts/generate_design.mjs", "--file", "examples/input_srs.md",
                                                    "--project", "课程实验管理系统", "--tags", "安全,规范",
                                                    "--env", "Python 3.10 + FastAPI + Vue3", "--now", "2026-12-23 16:00:00"], "examples/expected_output.json")


def main() -> int:
    check_metadata()
    check_examples()
    if ERRORS:
        print(f"FAILED ({len(ERRORS)}):")
        for e in ERRORS:
            print(" -", e)
        return 1
    print("ALL CHECKS PASSED (12 skills metadata + 11 module examples)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
