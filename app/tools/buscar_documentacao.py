"""Tool de busca em documentação interna."""

from app.rag.retrieval import DocumentationSearchResult, retrieve_documentation


def buscar_documentacao(
    question: str,
    llm_client,
    vector_store,
    conversation_history: str = "",
    top_k: int = 4,
) -> DocumentationSearchResult:
    """Executa a tool de documentação delegando o pipeline para a camada RAG."""
    return retrieve_documentation(
        question=question,
        llm_client=llm_client,
        vector_store=vector_store,
        conversation_history=conversation_history,
        top_k=top_k,
    )
