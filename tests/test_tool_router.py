"""Testes para roteamento de tools."""

from app.assistant.router import ToolRouter
from app.tools.definitions import ToolDefinition


class FakeRoutingLLM:
    is_available = True

    def __init__(self, tool_name: str) -> None:
        self.tool_name = tool_name
        self.received_prompt = ""

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict:
        self.received_prompt = user_prompt
        return {
            "tool_name": self.tool_name,
            "reason": "Escolha feita pela LLM.",
        }


class UnavailableRoutingLLM:
    is_available = False
    unavailability_reason = "LLM indisponível."
    last_error_message = "LLM indisponível."


def _tools():
    return [
        ToolDefinition(
            name="buscar_documentacao",
            description="Responde perguntas usando documentação interna.",
            execute=lambda context: None,
            is_default=True,
        ),
        ToolDefinition(
            name="abrir_solicitacao_suporte_mock",
            description="Abre tickets de suporte.",
            execute=lambda context: None,
            fallback_keywords=(
                "abrir ticket",
                "registrar solicitacao",
                "registrar solicitação",
            ),
        ),
    ]


def test_tool_router_usa_llm_para_escolher_documentacao() -> None:
    llm_client = FakeRoutingLLM("buscar_documentacao")
    choice = ToolRouter(llm_client).choose_tool(
        question="Como configurar CI/CD?",
        tools=_tools(),
        conversation_history="Sem histórico.",
    )

    assert choice.tool.name == "buscar_documentacao"
    assert choice.used_llm is True
    assert choice.fallback is False
    assert "buscar_documentacao" in llm_client.received_prompt


def test_tool_router_usa_llm_para_escolher_ticket() -> None:
    choice = ToolRouter(FakeRoutingLLM("abrir_solicitacao_suporte_mock")).choose_tool(
        question="Abra um ticket para investigar o deploy.",
        tools=_tools(),
    )

    assert choice.tool.name == "abrir_solicitacao_suporte_mock"
    assert choice.used_llm is True
    assert choice.fallback is False


def test_tool_router_fallback_por_keyword_quando_llm_indisponivel() -> None:
    choice = ToolRouter(UnavailableRoutingLLM()).choose_tool(
        question="Registrar solicitação para investigar falha no pipeline.",
        tools=_tools(),
    )

    assert choice.tool.name == "abrir_solicitacao_suporte_mock"
    assert choice.used_llm is False
    assert choice.fallback is True


def test_tool_router_fallback_quando_llm_escolhe_tool_inexistente() -> None:
    choice = ToolRouter(FakeRoutingLLM("tool_inexistente")).choose_tool(
        question="Abrir ticket para revisar cobertura.",
        tools=_tools(),
    )

    assert choice.tool.name == "abrir_solicitacao_suporte_mock"
    assert choice.used_llm is False
    assert choice.fallback is True
    assert "tool inexistente" in choice.reason


def test_tool_router_fallback_para_tool_default_sem_keyword() -> None:
    choice = ToolRouter(UnavailableRoutingLLM()).choose_tool(
        question="Como organizar testes unitários?",
        tools=_tools(),
    )

    assert choice.tool.name == "buscar_documentacao"
    assert choice.used_llm is False
    assert choice.fallback is True
