"""全局配置。

所有 openJiuwen WorkSwarm 平台地址、token、降级开关均从此读取，
便于后续修改，不在业务代码中硬编码。
"""
import os
from pathlib import Path


class Settings:
    """应用配置（环境变量覆盖）。"""

    # 后端基础
    APP_NAME: str = "CodeLens"
    API_PREFIX: str = "/api"
    UPLOAD_DIR: Path = Path(
        os.environ.get("CODELENS_UPLOAD_DIR", Path(__file__).resolve().parents[1] / ".data" / "uploads")
    )
    # 数据库文件路径（M-04：集中声明，init_db 引用；测试/部署可用 CODELENS_DB_PATH 覆盖隔离）
    DB_PATH: str = os.environ.get(
        "CODELENS_DB_PATH", str(Path(__file__).resolve().parents[1] / ".data" / "codelens.db")
    )
    MAX_UPLOAD_BYTES: int = int(os.environ.get("CODELENS_MAX_UPLOAD_BYTES", 50 * 1024 * 1024))  # 单包 50MB

    # openJiuwen WorkSwarm 平台（适配层使用，业务层不直接读）
    WORKSWARM_BASE_URL: str = os.environ.get("WORKSWARM_BASE_URL", "http://127.0.0.1:8080")
    WORKSWARM_TOKEN: str = os.environ.get("WORKSWARM_TOKEN", "")
    WORKSWARM_TIMEOUT: int = int(os.environ.get("WORKSWARM_TIMEOUT", "60"))
    # 降级开关：True 时适配层不真正调用平台，返回模拟结构（便于无平台环境跑通闭环）
    WORKSWARM_DEGRADE: bool = os.environ.get("WORKSWARM_DEGRADE", "true").lower() == "true"

    # 证据核验
    VERIFIER_PROJECT_ROOT: str = os.environ.get("CODELENS_PROJECT_ROOT", "")

    # 任务执行模式：True=同步执行（便于测试与回退）；False=异步执行（BackgroundTasks，默认）
    TASK_SYNC_MODE: bool = os.environ.get("CODELENS_TASK_SYNC_MODE", "false").lower() == "true"

    # 鉴权（P2-2）：默认关闭以便答辩免鉴权；生产可通过环境变量开启 token 校验
    AUTH_ENABLED: bool = os.environ.get("CODELENS_AUTH_ENABLED", "false").lower() == "true"
    API_TOKEN: str = os.environ.get("CODELENS_API_TOKEN", "")
    # 允许的跨域来源：默认 "*"（开发）；生产可设置为逗号分隔的白名单
    ALLOWED_ORIGINS: str = os.environ.get("CODELENS_ALLOWED_ORIGINS", "*")


settings = Settings()
# 确保上传目录存在
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)