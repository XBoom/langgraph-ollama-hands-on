"""把 APP 自己暴露成 MCP Server（fastapi-mcp 0.4.0）。

这一层是「闭环」的**服务端**一半：
    APP 的 REST 路由 → fastapi-mcp 生成工具 → 挂成 MCP Server（/mcp，SSE）
另一半在 `app/mcp/client.py`：APP 自己的 Agent 经 SSE 连回这个 /mcp 消费这些工具。

── fastapi-mcp 0.4.0 的 API 用法（已核对安装包源码）──────────────────
安装包：`.venv/lib/python3.12/site-packages/fastapi_mcp/`
- `server.py:27-124`  `FastApiMCP.__init__(fastapi, name=, description=,
  include_operations=[...], include_tags=[...], exclude_operations=[...], ...)`
  —— 工具白名单用 `include_operations`（工具名 = OpenAPI operationId）。
- `server.py:126-186` `setup_server()`：按 OpenAPI 生成工具；
  **`setup_server()` 在构造时就快照了路由**，所以必须在 `include_router` 之后创建。
- `server.py:312-366` `mount_http(router=None, mount_path="/mcp")`：streamable-http 传输。
- `server.py:368-424` `mount_sse(router=None, mount_path="/sse")`：SSE 传输
  （GET 连接端点 + POST `<mount_path>/messages/`），本仓用它挂到 `/mcp`。
- `server.py:426-482` `mount()` **已废弃**（会发 DeprecationWarning），不要用。
- `server.py:115-119` 默认 `http_client` 用 `httpx.ASGITransport(app=self.fastapi)`：
  工具调用在**进程内**打回本应用的 REST 路由，不发外部请求（测试友好）。
官方文档：https://fastapi-mcp.tadata.com/ （安装包版本 0.4.0）
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi_mcp import FastApiMCP

# 只把 shopping-list 相关路由暴露成 MCP 工具。
# 刻意不暴露 /chat 与 /health：对话接口不是工具，暴露了会被 Agent 误调。
SHOPPING_MCP_OPERATIONS: tuple[str, ...] = (
    "create_shopping_list",
    "get_shopping_lists",
    "get_shopping_list",
    "update_shopping_list",
    "delete_shopping_list",
    "create_shopping_item",
    "get_shopping_items",
    "get_shopping_item",
    "update_shopping_item",
    "delete_shopping_item",
    "toggle_item_completion",
)


def build_mcp_server(app: FastAPI) -> FastApiMCP:
    """按 APP 的 OpenAPI 生成 MCP Server（只含 shopping-list 工具）。

    必须在所有路由注册完成之后调用：`FastApiMCP.__init__` 会立刻
    `setup_server()` 快照 OpenAPI。
    """
    return FastApiMCP(
        app,
        name=f"{app.title} (shopping-list)",
        description="本应用自己的购物清单能力：以 MCP 工具形式暴露。",
        include_operations=list(SHOPPING_MCP_OPERATIONS),
    )


def mount_mcp(app: FastAPI, mount_path: str = "/mcp") -> FastApiMCP:
    """把 APP 挂成 MCP Server（SSE 传输），并把实例放进 `app.state.mcp`。"""
    mcp = build_mcp_server(app)
    mcp.mount_sse(mount_path=mount_path)
    app.state.mcp = mcp
    return mcp
