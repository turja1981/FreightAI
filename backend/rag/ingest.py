"""
Run once to ingest SLA PDFs into Qdrant.
Usage: python -m backend.rag.ingest [--recreate]
"""
import argparse
import sys
from pathlib import Path
from typing import Iterator

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

try:
    import PyPDF2
except ImportError:
    import pypdf as PyPDF2  # type: ignore

from backend.config import settings

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
VECTOR_DIM = 384


def _extract_text(pdf_path: Path) -> str:
    with open(pdf_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        return "\n".join(page.extract_text() or "" for page in reader.pages)


def _chunk(text: str) -> Iterator[str]:
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        yield text[start:end].strip()
        start += CHUNK_SIZE - CHUNK_OVERLAP


def ingest(recreate: bool = False) -> None:
    client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
    model = SentenceTransformer(EMBEDDING_MODEL)

    if recreate:
        client.recreate_collection(
            settings.qdrant_collection,
            vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
        )
    else:
        existing = [c.name for c in client.get_collections().collections]
        if settings.qdrant_collection not in existing:
            client.create_collection(
                settings.qdrant_collection,
                vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
            )

    sla_dir = Path(settings.data_dir) / "sla_pdfs"
    if not sla_dir.exists():
        print(f"ERROR: {sla_dir} does not exist. Run generate_sla_pdfs.py first.", file=sys.stderr)
        sys.exit(1)

    points: list[PointStruct] = []
    point_id = 0
    for pdf_path in sorted(sla_dir.glob("*.pdf")):
        vendor_id = pdf_path.stem.replace("_sla", "")
        text = _extract_text(pdf_path)
        chunks = list(_chunk(text))
        vectors = model.encode(chunks, show_progress_bar=False).tolist()

        for chunk_text, vector in zip(chunks, vectors):
            points.append(PointStruct(
                id=point_id,
                vector=vector,
                payload={"text": chunk_text, "vendor_id": vendor_id, "source": pdf_path.name},
            ))
            point_id += 1

        print(f"Ingested {len(chunks)} chunks from {pdf_path.name} (vendor: {vendor_id})")

    client.upsert(collection_name=settings.qdrant_collection, points=points)
    print(f"\nTotal chunks ingested: {len(points)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--recreate", action="store_true",
                        help="Drop and recreate the Qdrant collection before ingesting")
    args = parser.parse_args()
    ingest(recreate=args.recreate)
