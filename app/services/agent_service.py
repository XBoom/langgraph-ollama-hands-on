"""服务层：封装 Agent 调用，供 API / CLI 使用。"""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langchain_ollama import ChatOllama

from app.agents.graph import build_agent, build_default_agent
from app.core.config import Settings, get_settings
from app.schemas.chat import ChatRequest, ChatResponse


class AgentService:
    def __init__(self, settings: Settings | None = None, agent: Any | None = None) -> None:
        self.settings = settings or get_settings()
        self._agent = agent

    @property
    def agent(self) -> Any:
        if self._agent is None:
            self._agent = build_default_agent(trace_path=str(self.settings.trace_path))
        return self._agent

    def chat(self, req: ChatRequest) -> ChatResponse:
        thread_id = req.thread_id or self.settings.default_thread_id
        cfg = {
            "configurable": {"thread_id": thread_id},
            "recursion_limit": self.settings.recursion_limit,
        }
        out = self.agent.invoke({"messages": [HumanMessage(content=req.message)]}, cfg)
        messages = out["messages"]
        tool_names: list[str] = []
        reply = ""
        for m in messages:
            if isinstance(m, AIMessage) and getattr(m, "tool_calls", None):
                tool_names.extend(c.get("name", "") for c in m.tool_calls)
            if isinstance(m, AIMessage) and m.content and not getattr(m, "tool_calls", None):
                reply = str(m.content)
        return ChatResponse(thread_id=thread_id, reply=reply, tool_calls=tool_names)

    def build_with_llm(self, llm: Any, **kwargs: Any) -> Any:
        """测试注入 FakeLLM。"""
        return build_agent(llm=llm, **kwargs)


def make_chat_llm(settings: Settings | None = None) -> ChatOllama:
    s = settings or get_settings()
    return ChatOllama(
        model=s.ollama_model,
        temperature=s.ollama_temperature,
        num_ctx=s.ollama_num_ctx,
        base_url=s.ollama_base_url,
    )
