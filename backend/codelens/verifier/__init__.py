"""证据核验独立脚本包（任务B，最高优先级）。

完全独立，不依赖大模型、不依赖 openJiuwen、不依赖 SQLAlchemy。
仅依赖 Python 标准库，可被 FastAPI 调用，也可独立命令行执行。

说明：采用惰性导出，避免 `python -m codelens.verifier.evidence_verifier`
执行时因包级预导入产生 runpy RuntimeWarning。
"""
__all__ = ["verify_evidence", "verify_evidence_batch", "Verdict"]


def __getattr__(name):
    if name in __all__:
        from . import evidence_verifier
        return getattr(evidence_verifier, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
