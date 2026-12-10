"""适配层测试（T2：真实本地分析行为）。

覆盖：
- bandit 不可用时显式 tool_unavailable，不伪造告警；
- 普通任务 Finding 来自真实文件内容规则（硬编码 / SQL 注入 / 异常 / 导入），无固定模板与越界 9999；
- 不同 goal 产生不同排序与过滤；
- demo_tamper=True 才注入越界篡改结论，默认不注入；
- 需求映射四态（found / unknown）；
- 专项任务载荷（保留 P1 行为）。
"""
import shutil

from codelens.adapters.workswarm_adapter import WorkSwarmAdapter
from codelens.models.enums import TaskType


def make_adapter():
    return WorkSwarmAdapter(degrade=True)


def _write_sample(root):
    """写入含硬编码密钥、SQL 注入拼接、过宽异常捕获的示例文件。"""
    (root / "app.py").write_text(
        "import os\n"
        'API_KEY = "sk-live-abc123secret"\n'
        'cur.execute("SELECT * FROM u WHERE id=" + uid)\n'
        "try:\n"
        "    run()\n"
        "except Exception:\n"
        "    pass\n",
        encoding="utf-8",
    )


def test_bandit_tool_reports_unavailable_without_faking(tmp_path):
    """bandit 不可用时须显式 tool_unavailable 且不伪造告警。"""
    _write_sample(tmp_path)
    a = make_adapter()
    result = a.collect_result("run-x", str(tmp_path), goal="审查")
    bandit_calls = [tc for tc in result.tool_calls if tc.tool_name == "bandit_scan"]
    assert len(bandit_calls) == 1
    out = bandit_calls[0].output_result
    assert "parsed" in out and "issues_count" in out
    if not shutil.which("bandit"):
        assert out["tool_unavailable"] is True
        assert out["parsed"]["results"] == []
        assert out["issues_count"] == 0


def test_real_findings_from_file_rules(tmp_path):
    """普通任务 Finding 来自真实文件内容规则，无固定模板 9999。"""
    _write_sample(tmp_path)
    a = make_adapter()
    result = a.collect_result("run-y", str(tmp_path), goal="安全")
    cats = {f.category for f in result.findings}
    assert "硬编码" in cats and "SQL注入" in cats
    # 不得出现固定的 line=9999 篡改结论
    assert all(f.line_start != 9999 for f in result.findings)
    # 证据指纹为真实文件内容，非伪造标记
    for f in result.findings:
        assert f.snippet_hash and f.snippet_hash != "tampered_for_demo"


def test_goal_changes_order_and_filter(tmp_path):
    """不同 goal → 排序/过滤不同（同一份文件）。"""
    _write_sample(tmp_path)
    a = make_adapter()
    r_hard = a.collect_result("r1", str(tmp_path), goal="审查硬编码密钥")
    r_sql = a.collect_result("r2", str(tmp_path), goal="只审查 SQL 注入")
    assert r_hard.findings[0].category == "硬编码"
    assert r_hard.findings[0].goal_relevant is True
    # “只审查 SQL 注入”：只剩 SQL 注入相关项
    assert r_sql.findings
    assert all(f.category == "SQL注入" for f in r_sql.findings)


def test_demo_tamper_injects_out_of_range_finding(tmp_path):
    """demo_tamper=True 才注入越界篡改结论；默认不注入。"""
    _write_sample(tmp_path)
    a = make_adapter()
    normal = a.collect_result("r0", str(tmp_path), goal="安全")
    assert all(f.line_start != 9999 for f in normal.findings)
    tampered = a.collect_result("rt", str(tmp_path), goal="安全", demo_tamper=True)
    assert any(
        f.line_start == 9999 and f.snippet_hash == "tampered_for_demo"
        for f in tampered.findings
    )


def test_requirement_mappings_have_found_and_unknown(tmp_path):
    _write_sample(tmp_path)
    a = make_adapter()
    result = a.collect_result("rm", str(tmp_path), goal="审查硬编码密钥、日志记录")
    statuses = {m.status for m in result.requirement_mappings}
    assert "found" in statuses
    assert "unknown" in statuses


def test_degrade_special_mind_note_payload(tmp_path):
    """需真实项目目录（含源码文件）才会构造证据引用。"""
    (tmp_path / "main.py").write_text('import os\nprint("hi")\n', encoding="utf-8")
    a = make_adapter()
    result = a._degrade_special_result("run-z", TaskType.CODE_MIND_NOTE.value, str(tmp_path), [])
    assert "note" in result.special
    assert isinstance(result.special["note"]["outline"], list)
    assert any(r.get("ref_index") == 0 for r in result.special["evidence_refs"])


def test_degrade_special_risk_payload():
    a = make_adapter()
    result = a._degrade_special_result("run-r", TaskType.RISK_PREDICT.value, "", [])
    assert "risk" in result.special
    assert result.special["risk"]["risks"]