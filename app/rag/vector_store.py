"""Wrapper simples para ChromaDB."""

from dataclasses import dataclass, field
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional

from app.utils.files import resolve_project_path


@dataclass
class VectorSearchResult:
    """Resultado recuperado do banco vetorial."""

    id: str
    document: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    distance: Optional[float] = None


class ChromaVectorStore:
    """Camada mínima sobre ChromaDB persistente."""

    def __init__(
        self,
        persist_dir: Optional[Path] = None,
        collection_name: Optional[str] = None,
    ) -> None:
        _ensure_chromadb_sqlite_compatibility()
        try:
            import chromadb
        except ImportError as exc:  # pragma: no cover - depende do ambiente local.
            raise RuntimeError(
                "ChromaDB não está instalado. Rode `pip install -r requirements.txt`."
            ) from exc
        except RuntimeError as exc:
            raise RuntimeError(
                "Não foi possível iniciar o ChromaDB. Rode `pip install -r requirements.txt` "
                "para instalar as dependências compatíveis com SQLite."
            ) from exc

        default_dir = resolve_project_path(os.getenv("CHROMA_PERSIST_DIR", ".chroma"))
        self.persist_dir = Path(persist_dir or default_dir)
        self.collection_name = collection_name or os.getenv(
            "CHROMA_COLLECTION", "internal_docs"
        )
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(self.persist_dir))
        self._collection = self._client.get_or_create_collection(self.collection_name)

    def reset_collection(self) -> None:
        """Remove e recria a collection."""
        try:
            self._client.delete_collection(self.collection_name)
        except Exception:
            pass
        self._collection = self._client.get_or_create_collection(self.collection_name)

    def upsert_documents(
        self,
        ids: List[str],
        documents: List[str],
        embeddings: List[list],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        """Insere ou atualiza documentos com embeddings já calculados."""
        if not ids:
            return
        self._collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def query_by_embedding(self, embedding: list, top_k: int = 4) -> List[VectorSearchResult]:
        """Busca chunks semanticamente próximos ao embedding informado."""
        if self.count() == 0:
            return []

        raw_results = self._collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        ids = raw_results.get("ids", [[]])[0]
        documents = raw_results.get("documents", [[]])[0]
        metadatas = raw_results.get("metadatas", [[]])[0]
        distances = raw_results.get("distances", [[]])[0]

        results = []
        for index, item_id in enumerate(ids):
            results.append(
                VectorSearchResult(
                    id=item_id,
                    document=documents[index],
                    metadata=metadatas[index] or {},
                    distance=distances[index] if index < len(distances) else None,
                )
            )
        return results

    def count(self) -> int:
        """Retorna a quantidade de itens indexados."""
        return int(self._collection.count())


def _ensure_chromadb_sqlite_compatibility() -> None:
    """Usa pysqlite3 quando o sqlite3 do sistema é antigo para o ChromaDB."""
    try:
        import sqlite3
    except ImportError:
        sqlite3 = None

    if sqlite3 is not None and sqlite3.sqlite_version_info >= (3, 35, 0):
        return

    try:
        import pysqlite3
    except ImportError as exc:
        raise RuntimeError(
            "O SQLite do sistema é antigo para o ChromaDB. Instale as dependências com "
            "`pip install -r requirements.txt`, que inclui pysqlite3-binary."
        ) from exc

    sys.modules["sqlite3"] = pysqlite3
