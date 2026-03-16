import chromadb
from chromadb.config import Settings
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class SearchResults:
    documents: List[str]
    metadata: List[Dict[str, Any]]
    distances: List[float]
    error: Optional[str] = None

    @classmethod
    def from_chroma(cls, chroma_results: Dict) -> "SearchResults":
        docs = chroma_results.get("documents", [[]])[0]
        metas = chroma_results.get("metadatas", [[]])[0]
        dists = chroma_results.get("distances", [[]])[0]
        return cls(documents=docs, metadata=metas, distances=dists)

    @classmethod
    def empty(cls, error_msg: str = "") -> "SearchResults":
        return cls(documents=[], metadata=[], distances=[], error=error_msg)

    def is_empty(self) -> bool:
        return len(self.documents) == 0


class VectorStore:
    COLLECTION_NAME = "document_chunks"

    def __init__(self, chroma_path: str, embedding_model: str, max_results: int = 5):
        self.max_results = max_results
        self.client = chromadb.PersistentClient(
            path=chroma_path,
            settings=Settings(anonymized_telemetry=False),
        )
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
        self.embedding_fn = SentenceTransformerEmbeddingFunction(model_name=embedding_model)
        self.collection = self._get_or_create_collection()

    def _get_or_create_collection(self):
        return self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            embedding_function=self.embedding_fn,
        )

    def add_chunks(self, chunks: List[str], doc_id: str):
        self.clear()
        if not chunks:
            return
        self.collection.add(
            documents=chunks,
            metadatas=[{"doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))],
            ids=[f"{doc_id}_chunk_{i}" for i in range(len(chunks))],
        )

    def search(self, query: str, limit: Optional[int] = None) -> SearchResults:
        n = limit or self.max_results
        count = self.get_chunk_count()
        if count == 0:
            return SearchResults.empty("No document loaded.")
        n = min(n, count)
        try:
            results = self.collection.query(query_texts=[query], n_results=n)
            return SearchResults.from_chroma(results)
        except Exception as e:
            return SearchResults.empty(str(e))

    def clear(self):
        try:
            self.client.delete_collection(self.COLLECTION_NAME)
        except Exception:
            pass
        self.collection = self._get_or_create_collection()

    def get_chunk_count(self) -> int:
        try:
            return self.collection.count()
        except Exception:
            return 0

    def has_document(self) -> bool:
        return self.get_chunk_count() > 0
