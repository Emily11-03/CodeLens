"""文件解析工具（任务D-1）。

供 WorkSwarm 注册调用。读取项目目录，过滤构建产物、缓存目录，
输出文件清单与文本片段（含行号与片段指纹），供后续证据核验使用。

设计原则：工具只输出原始数据，不做大模型总结，不改写用户文件（只读）。
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


# 过滤目录名（构建产物、缓存、版本控制）
SKIP_DIRS = {
    ".git", ".svn", ".hg", ".idea", ".vscode",
    "node_modules", "__pycache__", ".pytest_cache", ".mypy_cache",
    "dist", "build", "target", "out", ".next", ".nuxt",
    ".gradle", ".mvn", "venv", ".venv", "env",
}

# 解析的文本文件扩展名（其余按二进制跳过）
TEXT_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".kt", ".go",
    ".rs", ".c", ".h", ".cpp", ".hpp", ".cs", ".rb", ".php",
    ".vue", ".svelte", ".html", ".css", ".scss", ".less",
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg",
    ".md", ".txt", ".sh", ".bat", ".sql", ".ets",
}

MAX_TEXT_BYTES = 512 * 1024  # 单文件最大读取 512KB，超出只记录元信息


@dataclass
class FileSnippet:
    """文件片段信息。"""
    file_path: str        # 项目内相对路径（/ 分隔）
    line_start: int
    line_end: int
    snippet_text: str
    snippet_hash: str     # sha256


@dataclass
class FileParserResult:
    """文件解析工具输出（原始数据）。"""
    root: str
    total_files: int = 0
    skipped: int = 0
    files: list[dict] = field(default_factory=list)        # 文件元信息
    snippets: list[FileSnippet] = field(default_factory=list)


class FileParserTool:
    """文件解析工具。

    用法：
        tool = FileParserTool()
        result = tool.run(root="/path/to/project")
    """

    name = "file_parser"

    def run(self, root: str, max_snippet_lines: int = 5) -> FileParserResult:
        """解析项目目录。

        root: 项目根目录绝对路径。
        max_snippet_lines: 每个文件最多采集前 N 行作为片段（便于证据核验演示）。
        """
        root_path = Path(root)
        result = FileParserResult(root=str(root_path))

        if not root_path.is_dir():
            result.skipped = 1
            return result

        for path in self._iter_files(root_path):
            rel = str(path.relative_to(root_path)).replace("\\", "/")
            ext = path.suffix.lower()
            if ext not in TEXT_EXTS:
                result.skipped += 1
                continue
            size = path.stat().st_size
            result.files.append({"path": rel, "size": size, "ext": ext})
            result.total_files += 1
            if size <= MAX_TEXT_BYTES:
                self._collect_snippets(path, rel, result, max_snippet_lines)

        return result

    def _iter_files(self, root: Path):
        """遍历文件，跳过构建产物/缓存目录。"""
        for dirpath, dirnames, filenames in os.walk(root):
            # 原地修改 dirnames 以跳过目录（os.walk 惯用法）
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                yield Path(dirpath) / fn

    def _collect_snippets(
        self, path: Path, rel: str, result: FileParserResult, max_lines: int
    ) -> None:
        """采集文件前若干行作为片段并计算指纹。"""
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                lines = []
                for _ in range(max_lines):
                    line = f.readline()
                    if not line:
                        break
                    lines.append(line)
        except OSError:
            return
        if not lines:
            return
        snippet_text = "".join(lines)
        snippet_hash = hashlib.sha256(snippet_text.encode("utf-8")).hexdigest()
        result.snippets.append(FileSnippet(
            file_path=rel, line_start=1, line_end=len(lines),
            snippet_text=snippet_text, snippet_hash=snippet_hash,
        ))

    # 供 WorkSwarm 注册的调用入口（接收 JSON 参数，返回 JSON）
    def call(self, args: dict) -> dict:
        """工具调用入口（JSON in / JSON out）。"""
        root = args.get("root", "")
        max_lines = int(args.get("max_snippet_lines", 5))
        r = self.run(root=root, max_snippet_lines=max_lines)
        return {
            "root": r.root,
            "total_files": r.total_files,
            "skipped": r.skipped,
            "files": r.files,
            "snippets": [
                {
                    "file_path": s.file_path,
                    "line_start": s.line_start,
                    "line_end": s.line_end,
                    "snippet_text": s.snippet_text,
                    "snippet_hash": s.snippet_hash,
                }
                for s in r.snippets
            ],
        }