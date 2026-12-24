"""MCP 工具接入辅助。

与进程内 @tool 的真实差别：
- @tool：构建时把函数 import 进 Agent 进程。
- MCP：Agent 经 stdio / SSE 连到 MCP Server，调用 tools/list 在运行时发现工具，
  再经协议发起调用。

对应知识点：MCP 解决 N×M 集成爆炸 / 工具动态发现。
可同时拉起多个 Server（docs + weather + self），示范「共享能力、多 Host 配置」。

其中 `self` 是**闭环那一半**：APP 自己被 fastapi-mcp 暴露成 MCP Server
（见 `app/mcp/expose.py`），Agent 再经 SSE 连回自己的 `/mcp`，
把本应用的 shopping-list 能力当工具用。
"""

from __future__ import annotations

import asyncio
import sys
from typing import Any, Iterable, Literal

from langchain_mcp_adapters.client import MultiServerMCPClient

ServerName = Literal["docs", "weather", "self"]

# 用 -m 启动，保证能 import app.*（勿直接跑文件路径）
_SERVER_SPECS: dict[ServerName, dict[str, Any]] = {
    "docs": {
        "transport": "stdio",
        "command": sys.executable,
        "args": ["-m", "app.mcp.server_docs"],
    },
    "weather": {
        "transport": "stdio",
        "command": sys.executable,
        "args": ["-m", "app.mcp.server_weather"],
    },
    # self：APP 自己（/mcp，SSE）—— 需要 APP 已经在跑（uvicorn）。
    # 地址取 settings.self_mcp_url，可用环境变量 SELF_MCP_URL 覆盖。
    "self": {
        "transport": "sse",
        "url": "http://127.0.0.1:8000/mcp",
    },
}


def _self_server_spec() -> dict[str, Any]:
    """APP 自己的 MCP 端点配置（地址取 settings，便于改端口/host）。"""
    from app.core.config import get_settings

    return {
        "transport": "sse",
        "url": get_settings().self_mcp_url,
    }


def _server_config(names: Iterable[ServerName]) -> dict[str, Any]:
    chosen = list(names) or ["docs"]
    missing = [n for n in chosen if n not in _SERVER_SPECS]
    if missing:
        raise ValueError(f"unknown MCP servers: {missing}; known={list(_SERVER_SPECS)}")
    config: dict[str, Any] = {}
    for name in chosen:
        config[name] = _self_server_spec() if name == "self" else dict(_SERVER_SPECS[name])
    return config


async def discover_mcp_tools(
    *servers: ServerName,
) -> list[Any]:
    """连接 MCP server(s) 并列出其工具。

    默认只连 docs。示例：``await discover_mcp_tools("docs", "weather")``。
    `self` 走 SSE 连 APP 自己的 /mcp，需要 APP 已在运行。
    """
    client = MultiServerMCPClient(_server_config(servers))
    return await client.get_tools()


def discover_mcp_tools_sync(*servers: ServerName) -> list[Any]:
    """同步封装，供脚本 / 测试调用。"""
    return asyncio.run(discover_mcp_tools(*servers))


async def discover_self_mcp_tools() -> list[Any]:
    """闭环：发现 APP 自己 /mcp 暴露出来的 shopping-list 工具。

    需要 APP 正在运行（默认 http://127.0.0.1:8000/mcp，见 settings.self_mcp_url）。
    """
    client = MultiServerMCPClient({"self": _self_server_spec()})
    return await client.get_tools()
