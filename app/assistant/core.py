"""Orquestra o fluxo principal do assistente."""

from pathlib import Path
from typing import Any, List, Optional
import os

from app.assistant.result import AssistantResult
from app.assistant.router import ToolRouter
from app.llm.client import OpenAICompatibleLLMClient
from app.memory.conversation import ConversationMemory
from app.rag.vector_store import ChromaVectorStore
from app.tools.definitions import ToolContext, ToolDefinition
from app.tools.registry import get_available_tools
from app.utils.files import resolve_project_path


class Assistant:
    """Orquestra roteamento e execução de tools."""

    def __init__(
        self,
        llm_client: Optional[Any] = None,
        vector_store: Optional[Any] = None,
        tickets_path: Optional[Path] = None,
        memory: Optional[ConversationMemory] = None,
        default_requester: Optional[str] = None,
        tools: Optional[List[ToolDefinition]] = None,
        tool_router: Optional[ToolRouter] = None,
    ) -> None:
        self.llm_client = llm_client or OpenAICompatibleLLMClient.from_env()
        self._vector_store = vector_store
        self.tickets_path = Path(
            tickets_path or resolve_project_path("data", "mock_tickets.json")
        )
        self.memory = memory or ConversationMemory()
        self.default_requester = default_requester or os.getenv(
            "DEFAULT_REQUESTER", "usuario_cli"
        )
        self.tools = tools or get_available_tools()
        self.tool_router = tool_router or ToolRouter(self.llm_client)

    def handle_question(
        self,
        question: str,
        requester: Optional[str] = None,
        conversation_id: str = "default",
    ) -> AssistantResult:
        """Recebe a pergunta do usuário e executa a tool adequada."""
        cleaned_question = question.strip()
        resolved_conversation_id = conversation_id.strip() or "default"
        if not cleaned_question:
            return AssistantResult(
                answer="Envie uma pergunta para que eu possa ajudar.",
                source="entrada inválida",
                conversation_id=resolved_conversation_id,
            )

        conversation_history = self.memory.format_history(resolved_conversation_id)
        context = ToolContext(
            question=cleaned_question,
            requester=requester or self.default_requester,
            conversation_id=resolved_conversation_id,
            conversation_history=conversation_history,
            llm_client=self.llm_client,
            tickets_path=self.tickets_path,
            get_vector_store=self._get_vector_store,
        )
        tool_choice = self.tool_router.choose_tool(
            question=cleaned_question,
            tools=self.tools,
            conversation_history=conversation_history,
        )
        result = tool_choice.tool.execute(context)
        result.routing_reason = tool_choice.reason
        result.routing_used_llm = tool_choice.used_llm
        result.routing_fallback = tool_choice.fallback

        self.memory.append_turn(
            conversation_id=resolved_conversation_id,
            user=cleaned_question,
            assistant=result.answer,
        )
        return result

    def _get_vector_store(self):
        if self._vector_store is None:
            self._vector_store = ChromaVectorStore()
        return self._vector_store
