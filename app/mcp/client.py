"""MCP 工具接入辅助。

与进程内 @tool 的真实差别：
- @tool：构建时把函数 import 进 Agent 进程。
- MCP：Agent 经 stdio 连到独立 server 进程，调用 tools/list 在运行时发现工具，
  再经协议发起调用。

对应知识点：MCP 解决 N×M 集成爆炸 / 工具动态发现。
可同时拉起多个 Server（docs + weather），示范「共享能力、多 Host 配置」。
"""

from __future__ import annotations

import asyncio
import sys
from typing import Any, Iterable, Literal

from langchain_mcp_adapters.client import MultiServerMCPClient

ServerName = Literal["docs", "weather"]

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
}


def _server_config(names: Iterable[ServerName]) -> dict[str, Any]:
    chosen = list(names) or ["docs"]
    missing = [n for n in chosen if n not in _SERVER_SPECS]
    if missing:
        raise ValueError(f"unknown MCP servers: {missing}; known={list(_SERVER_SPECS)}")
    return {n: _SERVER_SPECS[n] for n in chosen}


async def discover_mcp_tools(
    *servers: ServerName,
) -> list[Any]:
    """经 stdio 连接本地 FastMCP server(s)，并列出其工具。

    默认只连 docs。示例：``await discover_mcp_tools("docs", "weather")``。
    """
    client = MultiServerMCPClient(_server_config(servers))
    return await client.get_tools()


def discover_mcp_tools_sync(*servers: ServerName) -> list[Any]:
    """同步封装，供脚本 / 测试调用。"""
    return asyncio.run(discover_mcp_tools(*servers))
