"""端到端冒烟测试：验证 MiniMax(OpenAI 兼容) 能经 MCP 调用购物清单工具。"""
import asyncio
import os

from dotenv import load_dotenv

load_dotenv()

from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
# LangChain 1.x 入口（旧的 langgraph.prebuilt.create_react_agent 已弃用）
from langchain.agents import create_agent

from chatbot import SYSTEM_PROMPT


async def main() -> None:
    client = MultiServerMCPClient(
        {
            "ShoppingList": {
                "url": "http://localhost:8000/mcp",
                "transport": "sse",
            }
        }
    )
    tools = await client.get_tools()
    print(f"[1] MCP 工具列表 ({len(tools)}): {[t.name for t in tools]}")

    llm = ChatOpenAI(
        model=os.getenv("LLM_MODEL", "MiniMax-M3.1-Flash"),
        base_url=os.getenv("LLM_BASE_URL", "https://api.minimax.cn/v1"),
        api_key=os.getenv("LLM_API_KEY"),
        temperature=0.1,
    )
    agent = create_agent(llm, tools, system_prompt=SYSTEM_PROMPT)

    query = "帮我买一个西瓜和两瓶牛奶，放进购物清单"
    print(f"[2] 调用 Agent: {query}")
    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": query}]}
    )

    tool_calls = []
    for message in result["messages"]:
        calls = getattr(message, "tool_calls", None)
        if calls:
            tool_calls.extend(calls)
    print(
        f"[3] 实际工具调用: "
        f"{[(call['name'], call['args']) for call in tool_calls]}"
    )
    print(f"[4] 最终回答: {result['messages'][-1].content}")


if __name__ == "__main__":
    asyncio.run(main())
