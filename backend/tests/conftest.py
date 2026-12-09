"""pytest 全局配置：为测试隔离临时数据库，并默认同步执行任务便于断言。

在任何 codelens 模块被导入前设置环境变量，确保 init_db/config 读取到测试配置。
"""
import os
import tempfile
from pathlib import Path

_TMP_DIR = tempfile.mkdtemp(prefix="codelens_test_")
os.environ.setdefault("CODELENS_DB_PATH", str(Path(_TMP_DIR) / "test.db"))
os.environ.setdefault("CODELENS_UPLOAD_DIR", str(Path(_TMP_DIR) / "uploads"))
os.environ.setdefault("CODELENS_TASK_SYNC_MODE", "true")
os.environ.setdefault("WORKSWARM_DEGRADE", "true")