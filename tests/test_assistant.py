"""Testes para o fluxo principal do assistant."""

import json

from app.assistant.core import Assistant
from app.llm.client import LLMUnavailableError


class FakeLLMClient:
    """Double simples para testes unitários do assistente."""

    is_available = True
    last_error_message = ""
    unavailability_reason = "LLM disponível."

    def __init__(self) -> None:
        self.text_prompts = []
        self.json_prompts = []

    def generate_embedding(self, text: str) -> list:
        return [1.0, 0.0]

    def generate_embeddings(self, texts: list) -> list:
        return [[1.0, 0.0] for _ in texts]

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        self.text_prompts.append(user_prompt)
        if "Dados do ticket" in user_prompt:
            return "Ticket criado com sucesso."
        return "Use pytest e mantenha o pipeline com etapas claras."

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict:
        self.json_prompts.append(user_prompt)
        if "Tools disponíveis:" in user_prompt:
            if "Abra um ticket" in user_prompt:
                return {
                    "tool_name": "abrir_solicitacao_suporte_mock",
                    "reason": "O usuário pediu abertura de ticket.",
                }
            return {
                "tool_name": "buscar_documentacao",
                "reason": "O usuário fez uma pergunta documental.",
            }
        return {
            "subject": "Falha na etapa de testes do pipeline",
            "description": "Pipeline falhando durante testes automatizados.",
        }


class UnavailableLLMClient:
    """Double para simular indisponibilidade da LLM."""

    is_available = False
    last_error_message = "quota insuficiente na API da OpenAI."
    unavailability_reason = "quota insuficiente na API da OpenAI."


class QuotaErrorLLMClient(FakeLLMClient):
    """Double para simular falha real da LLM com detalhe amigável."""

    last_error_message = "quota insuficiente na API da OpenAI."

    def generate_embedding(self, text: str) -> list:
        raise LLMUnavailableError(self.last_error_message)


class FakeVectorResult:
    def __init__(self, document: str, source: str = "doc.md") -> None:
        self.id = "doc.md:0"
        self.document = document
        self.metadata = {"source": source}
        self.distance = 0.1


class FakeVectorStore:
    def __init__(self, results=None) -> None:
        self.results = results if results is not None else [
            FakeVectorResult("Contexto sobre pytest e pipeline.", "guia.md")
        ]

    def query_by_embedding(self, embedding: list, top_k: int = 4) -> list:
        return self.results


def test_assistant_rota_documentacao_usa_rag() -> None:
    llm_client = FakeLLMClient()
    assistant = Assistant(
        llm_client=llm_client,
        vector_store=FakeVectorStore(),
    )

    result = assistant.handle_question("Como organizar testes unitários em Python?")

    assert result.tool_used == "buscar_documentacao"
    assert result.source == "guia.md"
    assert result.source_documents == ["guia.md"]
    assert result.routing_used_llm is True
    assert result.routing_fallback is False
    assert "pytest" in result.answer.lower()


def test_assistant_cria_ticket_com_fallback_sem_llm(tmp_path) -> None:
    tickets_path = tmp_path / "mock_tickets.json"
    tickets_path.write_text("[]\n", encoding="utf-8")

    assistant = Assistant(
        llm_client=UnavailableLLMClient(),
        vector_store=FakeVectorStore(),
        tickets_path=tickets_path,
    )

    result = assistant.handle_question(
        "Abra um ticket porque o deploy falhou em produção.",
        requester="fabiana",
    )

    payload = json.loads(tickets_path.read_text(encoding="utf-8"))
    assert result.tool_used == "abrir_solicitacao_suporte_mock"
    assert result.source == "abrir_solicitacao_suporte_mock"
    assert result.ticket_id == "TCK-0001"
    assert result.routing_used_llm is False
    assert result.routing_fallback is True
    assert payload[0]["requester"] == "fabiana"


def test_assistant_expoe_motivo_real_da_indisponibilidade_da_llm() -> None:
    assistant = Assistant(
        llm_client=QuotaErrorLLMClient(),
        vector_store=FakeVectorStore(),
    )
    result = assistant.handle_question("Como configurar as etapas de um pipeline de CI/CD?")

    assert result.tool_used == "buscar_documentacao"
    assert result.source == "LLM indisponível"
    assert "quota insuficiente na API da OpenAI" in result.answer


def test_assistant_responde_quando_nao_ha_contexto_rag() -> None:
    assistant = Assistant(
        llm_client=FakeLLMClient(),
        vector_store=FakeVectorStore(results=[]),
    )
    result = assistant.handle_question("Como configurar observabilidade distribuída?")

    assert result.tool_used == "buscar_documentacao"
    assert result.source == "buscar_documentacao"
    assert result.used_llm is False
    assert "Não encontrei documentação interna suficiente" in result.answer


def test_assistant_usa_historico_quando_conversation_id_e_reutilizado() -> None:
    llm_client = FakeLLMClient()
    assistant = Assistant(
        llm_client=llm_client,
        vector_store=FakeVectorStore(),
    )

    assistant.handle_question("Como organizar testes?", conversation_id="abc")
    assistant.handle_question("E cobertura?", conversation_id="abc")

    second_prompt = llm_client.text_prompts[-1]
    assert "Como organizar testes?" in second_prompt
    assert "Use pytest" in second_prompt
