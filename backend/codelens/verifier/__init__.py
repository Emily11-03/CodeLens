"""证据核验独立脚本包（任务B，最高优先级）。

完全独立，不依赖大模型、不依赖 openJiuwen、不依赖 SQLAlchemy。
仅依赖 Python 标准库，可被 FastAPI 调用，也可独立命令行执行。
"""
from .evidence_verifier import verify_evidence, verify_evidence_batch, Verdict

__all__ = ["verify_evidence", "verify_evidence_batch", "Verdict"]