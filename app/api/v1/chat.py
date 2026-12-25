from fastapi import APIRouter, Depends

from app.api.deps import get_agent_service
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.agent_service import AgentService

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    service: AgentService = Depends(get_agent_service),
) -> ChatResponse:
    """同步对话：内部走 LangGraph ReAct Agent。"""
    return service.chat(body)
