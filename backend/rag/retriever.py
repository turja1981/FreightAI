"""Semantic retrieval from Qdrant SLA policy collection."""
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer

from backend.config import settings

EMBEDDING_MODEL = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def _get_client() -> QdrantClient:
    return QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)


@lru_cache(maxsize=1)
def _get_model() -> SentenceTransformer:
    return SentenceTransformer(EMBEDDING_MODEL)


def retrieve_policy_chunks(query: str, vendor_id: str | None, top_k: int = 5) -> list[str]:
    """Return top-k SLA policy text chunks most relevant to the query."""
    client = _get_client()
    model = _get_model()

    vector = model.encode(query).tolist()

    query_filter = None
    if vendor_id:
        query_filter = Filter(
            must=[FieldCondition(key="vendor_id", match=MatchValue(value=vendor_id))]
        )

    results = client.search(
        collection_name=settings.qdrant_collection,
        query_vector=vector,
        limit=top_k,
        query_filter=query_filter,
        with_payload=True,
    )
    return [hit.payload["text"] for hit in results]
