"""API 共享常量与纯辅助函数（M-01：从 routes.py 抽出的无状态工具）。

仅包含与请求上下文无关的纯函数 / 常量（文件落盘、文档抽取、目录越界防护、令牌哈希），
供路由层与各 service 复用；不涉及数据库会话与任务状态机，便于独立维护与测试。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi import HTTPException

from codelens.config import settings

# 明确的二进制格式（不可作为审查文本；.docx/.pdf 例外，可抽取正文）
BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp",
    ".zip", ".gz", ".tar", ".rar", ".7z",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".exe", ".dll", ".so", ".dylib", ".class", ".jar", ".war",
    ".mp3", ".mp4", ".wav", ".avi", ".mov",
    ".pyc", ".pyo", ".wasm",
}

# 可作为知识/文档导入的扩展名（文本 + 可抽取的 .docx/.pdf）
DOC_EXTRACTABLE_EXTS = {".docx", ".pdf"}


def _hash_token(token: str) -> str:
    """分享令牌哈希（仅存哈希，不落明文）。"""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _extract_document_text(filename: str, data: bytes) -> str:
    """P1-8：文档文本抽取。.docx 用 python-docx，.pdf 用 pypdf，文本类直接解码。

    二进制图片/压缩包等被明确拒绝并返回原因；解析失败抛 400，禁止静默存文件头。
    """
    ext = Path(filename or "").suffix.lower()
    if ext == ".docx":
        try:
            import io
            import docx  # python-docx
        except ImportError as e:
            raise HTTPException(status_code=400, detail="服务端未安装 python-docx，无法解析 .docx") from e
        try:
            document = docx.Document(io.BytesIO(data))
            paras = [p.text for p in document.paragraphs if p.text and p.text.strip()]
            return "\n".join(paras).strip()
        except Exception as e:  # noqa: BLE001 - 解析库异常统一转为 400
            raise HTTPException(status_code=400, detail=f".docx 解析失败：{e}") from e
    if ext == ".pdf":
        try:
            import io
            import pypdf
        except ImportError as e:
            raise HTTPException(status_code=400, detail="服务端未安装 pypdf，无法解析 .pdf") from e
        try:
            reader = pypdf.PdfReader(io.BytesIO(data))
            return "\n".join((pg.extract_text() or "") for pg in reader.pages).strip()
        except Exception as e:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=f".pdf 解析失败：{e}") from e
    if ext in BINARY_EXTS:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型：{ext}（请上传文本或 .docx/.pdf）")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("gbk", errors="replace")


def _validate_document_upload(filename: str, data: bytes) -> str:
    """P1-8：文档上传统一校验 + 抽取（大小/类型/正文非空）。"""
    if not filename:
        raise HTTPException(status_code=400, detail="缺少文件名")
    if len(data) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="文档超出大小限制")
    text = _extract_document_text(filename, data)
    if not text.strip():
        raise HTTPException(status_code=400, detail="文档正文为空或无法抽取文本")
    return text


def _is_within(child: Path, parent: Path) -> bool:
    """判断 child 是否等于 parent 或位于 parent 之内（用于目录越界防护，P1-02）。"""
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def _store_single_file(project_dir: Path, rel_name: str, data: bytes):
    """P1-01：单文件落盘 / 抽取统一管线，供「单文件上传」与「zip 解压」共用。

    对每个待存文件执行与单文件上传完全一致的白名单校验与文本抽取：
      - 二进制且不可抽取            → ("skipped_binary", None)
      - 超出单文件大小限制          → ("skipped_oversize", None)
      - .docx/.pdf（可抽取）        → 抽取正文落 <stem>.extracted.txt，("extracted", 相对路径)
      - 文本/代码                   → 原样落盘，("saved", 相对路径)

    rel_name 为相对 project_dir 的相对路径，保留目录结构；任何越界（绝对路径 / `..`）一律跳过。
    返回 (status, stored_rel)。
    """
    rel = Path(rel_name)
    if not rel_name or rel.is_absolute() or any(part == ".." for part in rel.parts):
        return ("skipped_binary", None)
    ext = rel.suffix.lower()
    if ext in BINARY_EXTS and ext not in DOC_EXTRACTABLE_EXTS:
        return ("skipped_binary", None)
    if len(data) > settings.MAX_UPLOAD_BYTES:
        return ("skipped_oversize", None)

    safe_parts = [p for p in rel.parts if p not in ("", ".")]
    if not safe_parts:
        return ("skipped_binary", None)
    target_dir = project_dir.joinpath(*safe_parts[:-1])
    if not _is_within(target_dir, project_dir):
        return ("skipped_binary", None)
    target_dir.mkdir(parents=True, exist_ok=True)

    if ext in DOC_EXTRACTABLE_EXTS:
        # P1-01/P1-06：docx/pdf 抽取正文后落为 .extracted.txt，保证审查器可读（zip 与单文件口径一致）
        try:
            text = _extract_document_text(rel_name, data)
        except HTTPException:
            return ("skipped_binary", None)
        if not text.strip():
            return ("skipped_binary", None)
        stem = safe_parts[-1].rsplit(".", 1)[0] or "document"
        dest = target_dir / f"{stem}.extracted.txt"
        dest.write_text(text, encoding="utf-8")
        return ("extracted", str(dest.relative_to(project_dir)).replace("\\", "/"))

    dest = target_dir / safe_parts[-1]
    dest.write_bytes(data)
    return ("saved", str(dest.relative_to(project_dir)).replace("\\", "/"))