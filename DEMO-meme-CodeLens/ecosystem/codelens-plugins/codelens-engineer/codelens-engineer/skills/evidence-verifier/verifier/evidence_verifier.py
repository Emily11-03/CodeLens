"""证据核验独立脚本（任务B，最高优先级）。

设计原则：
1. 完全独立：仅依赖 Python 标准库，不引入 openJiuwen、不引入大模型、不引入 ORM。
2. 可被 FastAPI 调用（verify_evidence / verify_evidence_batch）。
3. 可独立命令行执行：python -m codelens.verifier.evidence_verifier --file ... --line ... --hash ...
4. 返回 Verdict(status=PASSED/FAILED, reason=...)。

校验四步（含路径沙箱）：
  ⓪ 路径沙箱：给定 project_root 时，file_path 必须为相对路径且 realpath 后严格位于
     project_root 之内；绝对路径、../ 逃逸、符号链接越界一律拒绝。
  ① 文件路径真实存在
  ② 行号在文件有效行数范围内（line_start <= line_end <= 总行数，且 >= 1）
  ③ 读取对应位置文本，计算 sha256 指纹并比对

安全约束：
  - 任何 FAILED 结果都不回传 actual_hash，避免对不可信证据来源构成任意文件内容哈希探测通道。
  - actual_hash 仅在 PASSED 时返回（此时调用方已持有相同指纹，无新增信息泄露）。

Demo 核心效果：人为篡改行号越界 → 返回 FAILED(reason="行号越界")。
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys
from dataclasses import dataclass
from typing import Optional


# 失败原因常量（便于测试断言）
REASON_FILE_NOT_FOUND = "路径不存在"
REASON_LINE_OUT_OF_RANGE = "行号越界"
REASON_HASH_MISMATCH = "指纹不匹配"
REASON_INVALID_LINE_RANGE = "行号区间非法（line_start>line_end 或 <1）"
REASON_PATH_OUT_OF_ROOT = "路径越界（超出项目根目录）"


@dataclass
class Verdict:
    """核验结果。"""

    status: str   # "PASSED" / "FAILED"
    reason: Optional[str] = None
    actual_hash: Optional[str] = None  # 仅在 PASSED 时返回；FAILED 恒为 None

    @property
    def passed(self) -> bool:
        return self.status == "PASSED"


def _snippet_sha256(text: str) -> str:
    """计算文本片段的 sha256 指纹（与采集端约定：UTF-8 编码，保留换行）。"""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _read_lines(file_path: str) -> list[str]:
    """读取文件全部行（保留换行符），UTF-8。"""
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        return f.readlines()


def _resolve_within_root(file_path: str, project_root: Optional[str]) -> Optional[str]:
    """解析证据路径并强制根目录沙箱；越界或非法时返回 None。

    安全约束：
      - 给定 project_root 时：file_path 必须是相对路径，且 realpath 后严格位于
        project_root 之内（符号链接不得逃逸）；绝对路径、../ 逃逸一律拒绝。
      - 未给定 project_root 时：仅允许受信任调用方显式传入的路径，禁止 .. 穿越。
    """
    if not file_path or "\x00" in file_path:
        return None
    if project_root:
        if os.path.isabs(file_path):
            return None
        root = os.path.realpath(project_root)
        candidate = os.path.realpath(os.path.join(root, file_path))
        try:
            inside = os.path.commonpath([root, candidate]) == root and candidate != root
        except ValueError:
            # Windows 不同盘符会让 commonpath 抛 ValueError，视为越界
            inside = False
        return candidate if inside else None
    # 无 project_root：禁止 .. 路径段穿越
    if ".." in file_path.replace("\\", "/").split("/"):
        return None
    return os.path.realpath(file_path)


def verify_evidence(
    file_path: str,
    line_start: int,
    line_end: int,
    expected_hash: str,
    project_root: Optional[str] = None,
) -> Verdict:
    """核验单条证据。

    参数：
      file_path: 证据指向的文件路径。若 project_root 给定，则必须是相对路径并受根目录沙箱约束。
      line_start / line_end: 1-based 行号区间，闭区间。
      expected_hash: 采集端计算的片段 sha256 指纹。
      project_root: 项目根目录（可选），用于把相对路径限制在该目录之内。

    返回：Verdict(PASSED/FAILED, reason, actual_hash)；FAILED 时 actual_hash 恒为 None。
    """
    # ⓪ 路径沙箱校验（先于存在性判断，避免探测越界文件是否存在）
    target = _resolve_within_root(file_path, project_root)
    if target is None:
        return Verdict(status="FAILED", reason=REASON_PATH_OUT_OF_ROOT)

    # ① 文件存在性
    if not os.path.isfile(target):
        return Verdict(status="FAILED", reason=REASON_FILE_NOT_FOUND)

    # 行号区间合法性
    if line_start < 1 or line_end < 1 or line_start > line_end:
        return Verdict(status="FAILED", reason=REASON_INVALID_LINE_RANGE)

    # 读取文件
    try:
        lines = _read_lines(target)
    except OSError as e:
        return Verdict(status="FAILED", reason=f"读取文件失败: {e}")

    total = len(lines)
    # ② 行号范围校验
    if line_end > total:
        return Verdict(status="FAILED", reason=REASON_LINE_OUT_OF_RANGE)

    # 取片段并计算指纹
    snippet = "".join(lines[line_start - 1 : line_end])
    actual_hash = _snippet_sha256(snippet)

    # ③ 指纹比对：FAILED 不回传 actual_hash，杜绝任意文件内容哈希探测通道
    if actual_hash != expected_hash:
        return Verdict(status="FAILED", reason=REASON_HASH_MISMATCH)

    return Verdict(status="PASSED", actual_hash=actual_hash)


def verify_evidence_batch(items: list[dict], project_root: Optional[str] = None) -> list[dict]:
    """批量核验。

    items: 每个元素为 dict，含 evidence_id / file_path / line_start / line_end / snippet_hash。
    返回：每个元素追加 status / reason / actual_hash（FAILED 时 actual_hash 为 None）。
    """
    results = []
    for it in items:
        v = verify_evidence(
            file_path=it["file_path"],
            line_start=int(it["line_start"]),
            line_end=int(it["line_end"]),
            expected_hash=it["snippet_hash"],
            project_root=project_root,
        )
        results.append({
            "evidence_id": it.get("evidence_id"),
            "status": v.status,
            "reason": v.reason,
            "actual_hash": v.actual_hash,
        })
    return results


# ---------------- 命令行入口（便于独立演示） ----------------
def _main() -> int:
    parser = argparse.ArgumentParser(description="CodeLens 证据核验独立脚本")
    parser.add_argument("--file", required=True, help="目标文件路径")
    parser.add_argument("--line-start", type=int, required=True, help="起始行号(1-based)")
    parser.add_argument("--line-end", type=int, required=True, help="结束行号(1-based)")
    parser.add_argument("--hash", required=True, help="预期片段 sha256 指纹")
    parser.add_argument("--root", default=None, help="项目根目录（可选，指定后将强制路径沙箱）")
    args = parser.parse_args()

    v = verify_evidence(args.file, args.line_start, args.line_end, args.hash, args.root)
    print(f"status={v.status}")
    if v.reason:
        print(f"reason={v.reason}")
    if v.actual_hash:
        print(f"actual_hash={v.actual_hash}")
    return 0 if v.passed else 1


if __name__ == "__main__":
    sys.exit(_main())
