"""统一 UTC 时间工具（P2-9）。

背景：Python 3.12+ 已弃用 ``datetime.utcnow()``。项目既有 ORM 列均为 ``DateTime``（naive），
若直接改用时区感知时间会引入 naive/aware 混合比较异常。因此本模块统一返回 **naive UTC**
（语义与旧 ``utcnow()`` 完全一致），既消除弃用告警，也不改变任何列类型与比较逻辑。
"""
from datetime import datetime, timezone


def utcnow() -> datetime:
    """返回不带 tzinfo 的 UTC 当前时间（与既有 DateTime 列保持同一语义）。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)