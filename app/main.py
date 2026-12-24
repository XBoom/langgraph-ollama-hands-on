"""FastAPI 应用入口。

启动：
    poetry run uvicorn app.main:app --reload --port 8000

本应用同时扮演两个角色（闭环）：
1. **REST 服务**：`/api/v1/...`（health / chat / shopping-lists / shopping-items）
2. **MCP Server**：`/mcp`（SSE）—— 由 fastapi-mcp 把 shopping-list 路由转成工具，
   见 `app/mcp/expose.py`；APP 自己的 Agent 再经 SSE 连回这个端点消费这些工具
   （见 `app/mcp/client.py` 的 `self` server）。
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI

from app.api.v1 import api_router
from app.core.config import Settings, get_settings
from app.data.db import Database


def create_app(settings: Settings | None = None) -> FastAPI:
    """组装 FastAPI 应用。

    `settings` 可注入（测试用临时库路径等）；不传则用全局配置。
    """
    s = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # 建表策略：lifespan 里 create_all（幂等）。
        # 暂不引入 alembic 迁移体系，取舍见 docs/待办.md。
        db: Database = app.state.database
        await db.create_all()
        try:
            yield
        finally:
            await db.dispose()

    app = FastAPI(title=s.app_name, version="0.1.0", lifespan=lifespan)
    app.include_router(api_router, prefix=s.api_prefix)

    # 数据层：每个 app 实例一个 Database（库文件路径来自 settings.shopping_db_path）
    app.state.database = Database.from_path(s.shopping_db_path)

    # 把 APP 自己暴露成 MCP Server（/mcp，SSE）—— 闭环的服务端一半。
    # 必须在路由注册完之后：FastApiMCP 构造时会快照 OpenAPI。
    if s.mcp_expose_enabled:
        from app.mcp.expose import mount_mcp

        mount_mcp(app, mount_path=s.mcp_mount_path)

    return app


app = create_app()
