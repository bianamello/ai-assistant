"""Pipeline de recuperação documental com embeddings e LLM."""

from dataclasses import dataclass, field
from typing import Any, Dict, List

from app.prompts.documentation import build_document_answer_prompt
from app.prompts.system import SYSTEM_PROMPT


@dataclass
class RetrievedChunk:
    """Chunk recuperado pelo vector store."""

    text: str
    source: str
    chunk_id: str
    distance: float = 0.0


@dataclass
class DocumentationSearchResult:
    """Resultado final da busca RAG."""

    found: bool
    answer: str
    source_documents: List[str]
    chunks: List[RetrievedChunk] = field(default_factory=list)
    used_llm: bool = False
    raw_results: Dict[str, Any] = field(default_factory=dict)


def retrieve_documentation(
    question: str,
    llm_client,
    vector_store,
    conversation_history: str = "",
    top_k: int = 4,
) -> DocumentationSearchResult:
    """Consulta contexto interno e usa a LLM para responder."""
    query_embedding = llm_client.generate_embedding(question)
    vector_results = vector_store.query_by_embedding(query_embedding, top_k=top_k)

    if not vector_results:
        return DocumentationSearchResult(
            found=False,
            answer=(
                "Não encontrei documentação interna suficiente para responder a essa pergunta. "
                "Rode a ingestão dos documentos ou reformule a pergunta com mais contexto."
            ),
            source_documents=[],
            raw_results={"top_k": top_k},
        )

    chunks = [
        RetrievedChunk(
            text=result.document,
            source=str(result.metadata.get("source", "documento_desconhecido")),
            chunk_id=result.id,
            distance=float(result.distance or 0.0),
        )
        for result in vector_results
    ]
    source_documents = sorted({chunk.source for chunk in chunks})
    context = format_retrieved_context(chunks)

    answer = llm_client.generate_text(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=build_document_answer_prompt(
            question=question,
            context=context,
            conversation_history=conversation_history,
        ),
    )
    return DocumentationSearchResult(
        found=True,
        answer=answer,
        source_documents=source_documents,
        chunks=chunks,
        used_llm=True,
        raw_results={"top_k": top_k},
    )


def format_retrieved_context(chunks: List[RetrievedChunk]) -> str:
    """Formata chunks recuperados para o prompt documental."""
    lines = []
    for index, chunk in enumerate(chunks, start=1):
        lines.append(
            "[{index}] Fonte: {source} | Chunk: {chunk_id}\n{content}".format(
                index=index,
                source=chunk.source,
                chunk_id=chunk.chunk_id,
                content=chunk.text,
            )
        )
    return "\n\n".join(lines)
