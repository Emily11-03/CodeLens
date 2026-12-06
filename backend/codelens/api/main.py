"""FastAPI 应用入口（任务C）。

启动：uvicorn codelens.api.main:app --reload
"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from codelens.config import settings
from codelens.db.init_db import init_db, create_session
from codelens.api.routes import router, purge_expired_shares

logger = logging.getLogger(__name__)


def _warn_insecure_defaults() -> None:
    """启动安全告警（P2-03）：免鉴权 / 任意 CORS 仅适用于演示，生产须收紧。"""
    if not settings.AUTH_ENABLED:
        logger.warning(
            "[安全] AUTH_ENABLED=false：当前为免鉴权演示模式，写操作无 token 校验；"
            "生产请开启 CODELENS_AUTH_ENABLED。"
        )
    if settings.ALLOWED_ORIGINS.strip() == "*":
        logger.warning(
            "[安全] CORS allow_origins='*'：允许任意来源；"
            "生产请通过 CODELENS_ALLOWED_ORIGINS 配置白名单。"
        )


def create_app() -> FastAPI:
    """创建 FastAPI 应用。"""
    app = FastAPI(title=settings.APP_NAME, version="0.1.0")

    # CORS（P2-2）：默认开发期放行；生产可通过 CODELENS_ALLOWED_ORIGINS 收紧为白名单
    origins = ["*"] if settings.ALLOWED_ORIGINS.strip() == "*" else [
        o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 初始化数据库
    init_db()
    # N-01：启动时清理过期 / 长期已撤销的分享令牌，降低数据留存（清理失败不影响启动）
    try:
        _s = create_session()
        try:
            purge_expired_shares(_s)
        finally:
            _s.close()
    except Exception:  # noqa: BLE001
        logger.warning("[分享] 过期令牌清理失败", exc_info=True)
    _warn_insecure_defaults()

    # 挂载路由
    app.include_router(router, prefix=settings.API_PREFIX)

    @app.get("/health")
    def health() -> dict:
        """健康检查。"""
        return {"status": "ok", "app": settings.APP_NAME}

    return app


app = create_app()