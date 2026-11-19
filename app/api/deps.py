"""FastAPI 依赖注入。"""

from __future__ import annotations

from functools import lru_cache

from app.core.config import Settings, get_settings
from app.services.agent_service import AgentService


@lru_cache
def get_agent_service() -> AgentService:
    return AgentService(get_settings())


def settings_dep() -> Settings:
    return get_settings()
