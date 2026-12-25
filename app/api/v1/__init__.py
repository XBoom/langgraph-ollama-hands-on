from fastapi import APIRouter

from app.api.v1 import chat, health, shopping_lists

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(chat.router, tags=["chat"])
# shopping-list：业务能力；同时会被 fastapi-mcp 暴露成 MCP 工具（见 app/mcp/expose.py）
api_router.include_router(shopping_lists.router, tags=["shopping"])
