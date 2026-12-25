"""闭环演示：APP 的 Agent 侧经 SSE 消费 APP 自己暴露的 MCP 工具。

运行（两个终端）：
    # 终端 1：把 APP 跑起来（它同时是 REST 服务和 MCP Server）
    poetry run uvicorn app.main:app --port 8000
    # 终端 2：消费自己的 /mcp
    poetry run python -m app.cli.mcp_shopping_demo

闭环链路：
    Agent 侧 MCP client --SSE--> http://127.0.0.1:8000/mcp
        → fastapi-mcp 的工具（shopping-list）→ ASGITransport 进程内打回
        → APP 自己的 REST 路由 → service → SQLite

本脚本**不调 LLM**、不连外部模型，只证明「工具被发现 + 工具被调用成功」。
"""

from __future__ import annotations

import asyncio
import json

from app.mcp.client import discover_self_mcp_tools


def _text_of(result: object) -> str:
    """MCP 适配器返回的是内容块列表，取其中的 text。"""
    blocks = result if isinstance(result, list) else [result]
    out: list[str] = []
    for block in blocks:
        if isinstance(block, dict) and block.get("type") == "text":
            out.append(str(block.get("text", "")))
        else:
            out.append(str(block))
    return "\n".join(out)


async def main() -> None:
    tools = await discover_self_mcp_tools()
    names = [t.name for t in tools]
    print(f"[1] 经 SSE 发现 APP 自己的 MCP 工具（{len(names)}）：{names}")

    create = next((t for t in tools if t.name == "create_shopping_list"), None)
    if create is None:
        raise SystemExit("没有发现 create_shopping_list 工具；APP 是否已在 /mcp 暴露？")

    created = await create.ainvoke({"name": "Agent 自建清单", "description": "经 MCP SSE 创建"})
    print(f"[2] 调用 create_shopping_list →\n{_text_of(created)}")

    listing = next((t for t in tools if t.name == "get_shopping_lists"), None)
    if listing is not None:
        listed = await listing.ainvoke({})
        print(f"[3] 调用 get_shopping_lists →\n{_text_of(listed)}")
        try:
            print(f"[4] 解析后的清单条数：{len(json.loads(_text_of(listed)))}")
        except json.JSONDecodeError:
            pass


if __name__ == "__main__":
    asyncio.run(main())
