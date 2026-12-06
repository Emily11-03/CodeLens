"""CodeLens 后端包。

模块划分：
- models/   : ORM 数据模型与状态枚举（任务A）
- db/       : SQLite 初始化与基础 CRUD（任务A）
- verifier/ : 证据核验独立脚本，不依赖大模型与 openJiuwen（任务B，最高优先级）
- adapters/ : openJiuwen WorkSwarm 适配层，隔离所有平台调用（任务C）
- tools/    : 供 WorkSwarm 注册的自定义工具样板（任务D）
- api/      : FastAPI 路由与业务编排（任务C）
"""
__version__ = "0.1.0"