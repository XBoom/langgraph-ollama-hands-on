"""MCP 闭环测试：APP 自己被暴露成 MCP Server，工具可被发现与调用。

全部离线：
- 用 `mcp.shared.memory.create_connected_server_and_client_session` 起一个
  **进程内** MCP 客户端会话（不监听端口、不走网络）；
- fastapi-mcp 的工具调用走它自带的 `httpx.ASGITransport(app=self.fastapi)`，
  也就是在进程内打回本应用的 REST 路由（fastapi_mcp/server.py:115-119）。
"""

import asyncio
import json

import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from app.core.config import Settings
from app.main import create_app
from app.mcp.client import _server_config
from app.mcp.expose import SHOPPING_MCP_OPERATIONS


@pytest.fixture
def shopping_app(tmp_path):
    settings = Settings(_env_file=None, shopping_db_path=tmp_path / "shopping.db")
    return create_app(settings)


def test_app_mounts_mcp_sse_endpoints(shopping_app):
    paths = {getattr(r, "path", "") for r in shopping_app.routes}
    assert "/mcp" in paths, "SSE 连接端点没挂上"
    assert "/mcp/messages/" in paths, "SSE 消息端点没挂上"


def test_mcp_tools_are_shopping_only(shopping_app):
    names = {t.name for t in shopping_app.state.mcp.tools}
    assert names == set(SHOPPING_MCP_OPERATIONS)
    # 对话/健康检查不该变成工具
    assert "chat" not in names and "health" not in names


def test_tool_call_creates_shopping_list_over_mcp(shopping_app):
    """闭环核心：经 MCP 调用 create_shopping_list，数据落到 APP 的库里。"""

    async def scenario():
        mcp = shopping_app.state.mcp
        async with create_connected_server_and_client_session(mcp.server) as session:
            listed = await session.list_tools()
            names = [t.name for t in listed.tools]
            assert "create_shopping_list" in names, names
            assert "get_shopping_lists" in names, names

            created = await session.call_tool(
                "create_shopping_list", {"name": "MCP 清单", "description": "经工具创建"}
            )
            payload = json.loads(created.content[0].text)
            assert payload["name"] == "MCP 清单"

            listed_again = await session.call_tool("get_shopping_lists", {})
            rows = json.loads(listed_again.content[0].text)
            assert [r["name"] for r in rows] == ["MCP 清单"]
            return payload

    # lifespan 建表（与 TestClient 同一套机制，这里手动跑一次）
    asyncio.run(shopping_app.state.database.create_all())
    payload = asyncio.run(scenario())

    # REST 侧能看到同一条数据 → 说明 MCP 工具确实打回了本应用的路由
    from fastapi.testclient import TestClient

    with TestClient(shopping_app) as client:
        rows = client.get("/api/v1/shopping-lists/").json()
        assert [r["id"] for r in rows] == [payload["id"]]


def test_self_server_config_is_sse(monkeypatch):
    """Agent 侧消费 APP 自己的 /mcp：SSE 传输 + settings 里的地址。"""
    monkeypatch.setenv("SELF_MCP_URL", "http://127.0.0.1:9999/mcp")
    from app.core import config as config_module

    config_module.get_settings.cache_clear()
    try:
        spec = _server_config(["self"])["self"]
        assert spec["transport"] == "sse"
        assert spec["url"] == "http://127.0.0.1:9999/mcp"
    finally:
        config_module.get_settings.cache_clear()


def test_known_servers_still_configurable():
    """既有 stdio server 配置不受影响。"""
    cfg = _server_config(["docs", "weather"])
    assert cfg["docs"]["transport"] == "stdio"
    assert cfg["weather"]["transport"] == "stdio"
    assert cfg["docs"]["args"][0] == "-m"
