"""API 请求/响应模型（Pydantic）。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    app: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="用户本轮输入")
    thread_id: str | None = Field(None, description="会话 id；默认用配置 default_thread_id")


class ChatResponse(BaseModel):
    thread_id: str
    reply: str
    tool_calls: list[str] = Field(default_factory=list)
