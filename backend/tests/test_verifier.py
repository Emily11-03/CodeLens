"""任务B 单元测试：证据核验独立脚本。

核心演示用例：人为篡改行号越界 → 脚本返回 FAILED。
"""
import hashlib
import os
import tempfile

from codelens.verifier.evidence_verifier import (
    verify_evidence,
    verify_evidence_batch,
    Verdict,
    REASON_LINE_OUT_OF_RANGE,
    REASON_FILE_NOT_FOUND,
    REASON_HASH_MISMATCH,
    REASON_PATH_OUT_OF_ROOT,
)


def _write_tmp_file(content: str) -> str:
    fd, path = tempfile.mkstemp(suffix=".py", text=True)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_legal_evidence_passed():
    """正常合法证据通过核验。"""
    content = "import os\nSECRET = 'abc'\nprint(SECRET)\n"
    path = _write_tmp_file(content)
    try:
        # 第2行：SECRET = 'abc'\n
        expected = _sha("SECRET = 'abc'\n")
        v = verify_evidence(path, 2, 2, expected)
        assert v.status == "PASSED"
        assert v.passed is True
    finally:
        os.remove(path)


def test_tampered_line_out_of_range_failed():
    """Demo 核心效果：篡改行号越界，脚本返回 FAILED。"""
    content = "import os\nSECRET = 'abc'\nprint(SECRET)\n"  # 3 行
    path = _write_tmp_file(content)
    try:
        # 篡改：把行号改成 99（越界）
        v = verify_evidence(path, 99, 99, "any-hash")
        assert v.status == "FAILED"
        assert v.reason == REASON_LINE_OUT_OF_RANGE
    finally:
        os.remove(path)


def test_file_not_found_failed():
    """文件路径不存在 → FAILED。"""
    v = verify_evidence("/nonexistent/path/x.py", 1, 1, "any")
    assert v.status == "FAILED"
    assert v.reason == REASON_FILE_NOT_FOUND


def test_hash_mismatch_failed():
    """指纹不匹配 → FAILED。"""
    content = "line1\nline2\n"
    path = _write_tmp_file(content)
    try:
        v = verify_evidence(path, 1, 1, "0" * 64)
        assert v.status == "FAILED"
        assert v.reason == REASON_HASH_MISMATCH
        # 安全修复：FAILED 不回传 actual_hash，杜绝任意文件哈希探测通道
        assert v.actual_hash is None
    finally:
        os.remove(path)


def test_multi_line_snippet_passed():
    """多行片段核验通过。"""
    content = "a = 1\nb = 2\nc = 3\n"
    path = _write_tmp_file(content)
    try:
        expected = _sha("a = 1\nb = 2\n")
        v = verify_evidence(path, 1, 2, expected)
        assert v.status == "PASSED"
    finally:
        os.remove(path)


def test_relative_path_with_root():
    """相对路径 + project_root 拼接核验。"""
    root = tempfile.mkdtemp()
    rel = "src/a.py"
    abs_path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    with open(abs_path, "w", encoding="utf-8") as f:
        f.write("x = 1\n")
    try:
        expected = _sha("x = 1\n")
        v = verify_evidence(rel, 1, 1, expected, project_root=root)
        assert v.status == "PASSED"
    finally:
        import shutil
        shutil.rmtree(root)


def test_batch_verify():
    """批量核验：一通过一失败。"""
    content = "ok1\nok2\n"
    path = _write_tmp_file(content)
    try:
        good = _sha("ok1\n")
        items = [
            {"evidence_id": "e1", "file_path": path, "line_start": 1,
             "line_end": 1, "snippet_hash": good},
            {"evidence_id": "e2", "file_path": path, "line_start": 9,
             "line_end": 9, "snippet_hash": "bad"},
        ]
        results = verify_evidence_batch(items)
        assert results[0]["status"] == "PASSED"
        assert results[1]["status"] == "FAILED"
        assert results[1]["reason"] == REASON_LINE_OUT_OF_RANGE
    finally:
        os.remove(path)


# ---------------- 安全回归测试（证据核验沙箱） ----------------

def test_absolute_path_rejected_when_root_given():
    """给定 project_root 时，绝对路径不得绕过根目录沙箱。"""
    root = tempfile.mkdtemp()
    outside = _write_tmp_file("SECRET = 'do-not-read'\n")
    try:
        v = verify_evidence(outside, 1, 1, _sha("SECRET = 'do-not-read'\n"), project_root=root)
        assert v.status == "FAILED"
        assert v.reason == REASON_PATH_OUT_OF_ROOT
        assert v.actual_hash is None
    finally:
        os.remove(outside)
        import shutil
        shutil.rmtree(root)


def test_dotdot_escape_rejected():
    """相对路径中的 ../ 不得逃逸 project_root。"""
    root = tempfile.mkdtemp()
    sub = os.path.join(root, "sub")
    os.makedirs(sub, exist_ok=True)
    outside = _write_tmp_file("SECRET = 'do-not-read'\n")
    try:
        # 构造从 root/sub 逃逸到外部文件的相对路径
        rel = os.path.relpath(outside, sub)
        v = verify_evidence(rel, 1, 1, _sha("SECRET = 'do-not-read'\n"), project_root=sub)
        assert v.status == "FAILED"
        assert v.reason == REASON_PATH_OUT_OF_ROOT
        assert v.actual_hash is None
    finally:
        os.remove(outside)
        import shutil
        shutil.rmtree(root)


def test_symlink_escape_rejected():
    """指向根目录之外的符号链接不得绕过沙箱。"""
    root = tempfile.mkdtemp()
    outside = _write_tmp_file("SECRET = 'do-not-read'\n")
    link = os.path.join(root, "link.py")
    try:
        os.symlink(outside, link)
        v = verify_evidence("link.py", 1, 1, _sha("SECRET = 'do-not-read'\n"), project_root=root)
        assert v.status == "FAILED"
        assert v.reason == REASON_PATH_OUT_OF_ROOT
        assert v.actual_hash is None
    finally:
        os.remove(outside)
        import shutil
        shutil.rmtree(root)


def test_dotdot_rejected_without_root():
    """未给定 project_root 时同样禁止 .. 路径穿越。"""
    v = verify_evidence("../secret.py", 1, 1, "any")
    assert v.status == "FAILED"
    assert v.reason == REASON_PATH_OUT_OF_ROOT