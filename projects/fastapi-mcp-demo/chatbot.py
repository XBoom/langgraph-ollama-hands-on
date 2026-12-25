import os
import uuid
from dotenv import load_dotenv
import asyncio
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
# LangChain 1.x 入口：旧的 langgraph.prebuilt.create_react_agent 已弃用，
# 统一改用 from langchain.agents import create_agent（prompt → system_prompt）。
from langchain.agents import create_agent
import gradio as gr

load_dotenv()

if not os.getenv("LLM_API_KEY"):
    raise ValueError("Must provide LLM_API_KEY environment variable")


# 通过 OpenAI 兼容接口调用 LLM；服务商、模型、密钥全部由环境变量配置，
# 换服务商只需改 .env，无需改动代码。默认指向 MiniMax（国内节点）。
llm = ChatOpenAI(
    model=os.getenv("LLM_MODEL", "MiniMax-M3.1-Flash"),
    base_url=os.getenv("LLM_BASE_URL", "https://api.minimax.cn/v1"),
    api_key=os.getenv("LLM_API_KEY"),
)

# 系统提示词：让 Agent 用中文、通过 ShoppingList 工具管理购物清单
SYSTEM_PROMPT = """
你是一个友好的购物清单助手。请通过 ShoppingList 工具帮用户管理购物清单，并用中文回答。
"""

async def chatbot():
    """创建一个带有工具的 LangGraph ReAct Agent。"""
    mcp_client = MultiServerMCPClient(
        {
            "ShoppingList": {
                "url": "http://localhost:8000/mcp",
                "transport": "sse",
            }
        }
    )
    tools = await mcp_client.get_tools()
    prompt = SYSTEM_PROMPT
    
    # 创建 ReAct Agent（LangChain 1.x：system_prompt 取代旧的 prompt 参数）
    agent = create_agent(llm, tools, system_prompt=prompt)
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    

    async def chat_with_agent(message, history):
        """与 LangGraph Agent 交互的聊天函数。"""
        
        # 准备传给 Agent 的输入
        agent_input = {
            "messages": history + [{"role": "user", "content": message}]
        }
        
        # 运行 Agent
        result = await agent.ainvoke(agent_input, config)
        
        agent_response = result["messages"][-1].content
        return agent_response

    """创建并返回 Gradio 聊天界面。"""
    # 创建聊天界面
    chat_interface = gr.ChatInterface(
        fn=chat_with_agent,
        title="🤖 购物清单助手",
        description="和一个能帮你管理购物清单的 AI 助手聊天。",
        examples=[
            "我需要买一个西瓜",
            "我的购物清单里有什么？",
            "帮我加上意大利面和番茄酱",
            "我刚买了西瓜",
            "把番茄酱去掉",
            "我还想再要一份意大利面",
        ],
        # Gradio 6 移除了 type="messages"：ChatInterface 现在只支持 openai 风格消息，
        # fn(message, history) 的 history 仍是 [{"role": ..., "content": ...}, ...]，
        # 与旧版 type="messages" 语义一致，故这里直接删掉该参数。
    )
    chat_interface.launch()

if __name__ == "__main__":
    asyncio.run(chatbot())
