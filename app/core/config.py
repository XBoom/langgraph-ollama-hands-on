"""应用配置（环境变量 / .env）。"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "langgraph-ollama-hands-on"
    debug: bool = False

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:14b"
    ollama_embed_model: str = "nomic-embed-text"
    ollama_temperature: float = 0.0
    ollama_num_ctx: int = 8192

    recursion_limit: int = 15
    default_thread_id: str = "api"
    trace_path: Path = Field(default_factory=lambda: REPO_ROOT / "traces" / "api.jsonl")
    rag_persist_path: str | None = None  # 环境变量 RAG_PERSIST_PATH 也可
    rag_embeddings: str = "lexical"  # lexical | ollama

    api_prefix: str = "/api/v1"

    # ── 购物清单（shopping-list）数据层 ──────────────────────────────
    # 独立数据目录：库文件不进版本库（见 .gitignore 的 data/*.db）。
    shopping_db_path: Path = Field(
        default_factory=lambda: REPO_ROOT / "data" / "shopping.db"
    )

    # ── MCP 闭环：APP 自己暴露成 MCP Server，Agent 再经 SSE 消费它 ──
    # 暴露开关与挂载路径（装配见 app/mcp/expose.py）。
    mcp_expose_enabled: bool = True
    mcp_mount_path: str = "/mcp"
    # Agent 侧消费地址：APP 自己的 MCP 端点（SSE 传输）。
    self_mcp_url: str = "http://127.0.0.1:8000/mcp"


@lru_cache
def get_settings() -> Settings:
    return Settings()
