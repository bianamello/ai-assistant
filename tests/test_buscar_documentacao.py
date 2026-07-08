"""Testes para a tool de busca semântica de documentação."""

from app.rag.retrieval import DocumentationSearchResult, retrieve_documentation
import app.tools.buscar_documentacao as tool_module


class FakeLLMClient:
    def __init__(self) -> None:
        self.received_prompt = ""

    def generate_embedding(self, text: str) -> list:
        return [1.0, 0.0]

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        self.received_prompt = user_prompt
        return "Resposta baseada no contexto recuperado."


class FakeVectorResult:
    id = "doc.md:0"
    document = "Conteúdo interno sobre testes unitários."
    metadata = {"source": "boas_praticas_testes_unitarios.md"}
    distance = 0.12


class FakeVectorStore:
    def __init__(self, results=None) -> None:
        self.results = results if results is not None else [FakeVectorResult()]

    def query_by_embedding(self, embedding: list, top_k: int = 4) -> list:
        return self.results


def test_busca_documentacao_recupera_contexto_e_chama_llm() -> None:
    llm_client = FakeLLMClient()
    result = tool_module.buscar_documentacao(
        question="Como melhorar testes unitários?",
        llm_client=llm_client,
        vector_store=FakeVectorStore(),
        conversation_history="Sem histórico.",
    )

    assert result.found is True
    assert result.used_llm is True
    assert result.source_documents == ["boas_praticas_testes_unitarios.md"]
    assert "Conteúdo interno sobre testes unitários" in llm_client.received_prompt


def test_rag_retrieval_responde_sem_contexto_quando_vector_store_vazio() -> None:
    result = retrieve_documentation(
        question="Como configurar observabilidade?",
        llm_client=FakeLLMClient(),
        vector_store=FakeVectorStore(results=[]),
    )

    assert result.found is False
    assert result.used_llm is False
    assert result.source_documents == []
    assert "Não encontrei documentação interna suficiente" in result.answer


def test_busca_documentacao_delega_para_pipeline_rag(monkeypatch) -> None:
    expected = DocumentationSearchResult(
        found=True,
        answer="Resposta delegada.",
        source_documents=["guia.md"],
    )
    received = {}

    def fake_retrieve_documentation(
        question,
        llm_client,
        vector_store,
        conversation_history="",
        top_k=4,
    ):
        received["question"] = question
        received["conversation_history"] = conversation_history
        received["top_k"] = top_k
        return expected

    monkeypatch.setattr(
        tool_module,
        "retrieve_documentation",
        fake_retrieve_documentation,
    )

    result = tool_module.buscar_documentacao(
        question="Como configurar CI?",
        llm_client=FakeLLMClient(),
        vector_store=FakeVectorStore(),
        conversation_history="Histórico.",
        top_k=2,
    )

    assert result is expected
    assert received == {
        "question": "Como configurar CI?",
        "conversation_history": "Histórico.",
        "top_k": 2,
    }
