"""Testes para ingestão de documentos."""

from app.rag.ingestion import chunk_markdown_file, ingest_documents


class FakeLLMClient:
    def generate_embeddings(self, texts: list) -> list:
        return [[float(index), 0.0] for index, _ in enumerate(texts)]


class FakeVectorStore:
    def __init__(self) -> None:
        self.reset_called = False
        self.payload = None

    def reset_collection(self) -> None:
        self.reset_called = True

    def upsert_documents(self, ids, documents, embeddings, metadatas) -> None:
        self.payload = {
            "ids": ids,
            "documents": documents,
            "embeddings": embeddings,
            "metadatas": metadatas,
        }


def test_chunk_markdown_file_cria_chunks(tmp_path) -> None:
    doc_path = tmp_path / "guia.md"
    doc_path.write_text("# Guia\n\nParágrafo um.\n\nParágrafo dois.", encoding="utf-8")

    chunks = chunk_markdown_file(doc_path, max_chars=20)

    assert len(chunks) >= 2
    assert chunks[0].source == "guia.md"


def test_ingest_documents_grava_chunks_no_vector_store(tmp_path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "guia.md").write_text("# Guia\n\nConteúdo interno.", encoding="utf-8")
    vector_store = FakeVectorStore()

    summary = ingest_documents(
        docs_dir=docs_dir,
        vector_store=vector_store,
        llm_client=FakeLLMClient(),
        reset=True,
    )

    assert summary.documents_count == 1
    assert summary.chunks_count >= 1
    assert vector_store.reset_called is True
    assert vector_store.payload["metadatas"][0]["source"] == "guia.md"
