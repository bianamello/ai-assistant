"""Ingestão dos documentos locais para o banco vetorial."""

import argparse
import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - depende do ambiente local.
    def load_dotenv(*args, **kwargs) -> None:
        return None

from app.llm.client import LLMError, OpenAICompatibleLLMClient
from app.rag.vector_store import ChromaVectorStore
from app.utils.files import resolve_project_path


@dataclass
class DocumentChunk:
    """Chunk textual pronto para indexação."""

    id: str
    text: str
    source: str
    chunk_index: int


@dataclass
class IngestionSummary:
    """Resumo da ingestão executada."""

    documents_count: int
    chunks_count: int


def chunk_markdown_file(path: Path, max_chars: int = 900) -> List[DocumentChunk]:
    """Divide um arquivo Markdown em chunks por parágrafos."""
    content = Path(path).read_text(encoding="utf-8")
    paragraphs = [item.strip() for item in content.split("\n\n") if item.strip()]
    chunks = []
    current = ""

    for paragraph in paragraphs:
        normalized_paragraph = " ".join(paragraph.split())
        if not current:
            current = normalized_paragraph
            continue
        if len(current) + len(normalized_paragraph) + 2 <= max_chars:
            current = "{current}\n\n{paragraph}".format(
                current=current,
                paragraph=normalized_paragraph,
            )
        else:
            chunks.append(current)
            current = normalized_paragraph

    if current:
        chunks.append(current)

    result = []
    for index, text in enumerate(chunks):
        chunk_id = _build_chunk_id(path.name, index, text)
        result.append(
            DocumentChunk(
                id=chunk_id,
                text=text,
                source=path.name,
                chunk_index=index,
            )
        )
    return result


def ingest_documents(
    docs_dir: Path,
    vector_store,
    llm_client,
    reset: bool = False,
) -> IngestionSummary:
    """Lê Markdown, gera embeddings e grava no vector store."""
    docs_path = Path(docs_dir)
    document_paths = sorted(docs_path.glob("*.md"))
    if reset:
        vector_store.reset_collection()

    chunks = []
    for document_path in document_paths:
        chunks.extend(chunk_markdown_file(document_path))

    embeddings = llm_client.generate_embeddings([chunk.text for chunk in chunks])
    vector_store.upsert_documents(
        ids=[chunk.id for chunk in chunks],
        documents=[chunk.text for chunk in chunks],
        embeddings=embeddings,
        metadatas=[
            {
                "source": chunk.source,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in chunks
        ],
    )
    return IngestionSummary(
        documents_count=len(document_paths),
        chunks_count=len(chunks),
    )


def build_parser() -> argparse.ArgumentParser:
    """Cria o parser da CLI de ingestão."""
    parser = argparse.ArgumentParser(description="Ingere documentos Markdown no ChromaDB.")
    parser.add_argument(
        "--docs-dir",
        default=str(resolve_project_path("docs")),
        help="Diretório com arquivos Markdown.",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Remove a collection atual antes de ingerir novamente.",
    )
    return parser


def main() -> None:
    """Executa a ingestão via CLI."""
    load_dotenv(resolve_project_path(".env"))
    args = build_parser().parse_args()
    llm_client = OpenAICompatibleLLMClient.from_env()
    try:
        vector_store = ChromaVectorStore()
        summary = ingest_documents(
            docs_dir=Path(args.docs_dir),
            vector_store=vector_store,
            llm_client=llm_client,
            reset=args.reset,
        )
    except LLMError as exc:
        print(
            "Não foi possível gerar embeddings para a ingestão. Motivo: {detail}".format(
                detail=str(exc)
            )
        )
        sys.exit(1)
    except RuntimeError as exc:
        print("Não foi possível inicializar a ingestão. Motivo: {detail}".format(detail=exc))
        sys.exit(1)

    print(
        "Ingestão concluída: {documents} documentos, {chunks} chunks.".format(
            documents=summary.documents_count,
            chunks=summary.chunks_count,
        )
    )


def _build_chunk_id(source: str, chunk_index: int, text: str) -> str:
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
    safe_source = source.replace("/", "_").replace(" ", "_")
    return "{source}:{index}:{digest}".format(
        source=safe_source,
        index=chunk_index,
        digest=digest,
    )


if __name__ == "__main__":
    main()
