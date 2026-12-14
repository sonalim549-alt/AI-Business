"""Optional RAG service: PDF/TXT ingestion, chunking, and FAISS vector retrieval."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy.orm import Session

from backend.models import KnowledgeDocument

try:
    import faiss  # type: ignore

    HAS_FAISS = True
except Exception:
    faiss = None
    HAS_FAISS = False

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
RAG_DIR = ROOT_DIR / "ml" / "artifacts" / "rag_index"
CHUNKS_PATH = RAG_DIR / "chunks.json"
VECTORIZER_PATH = RAG_DIR / "vectorizer.joblib"
FAISS_INDEX_PATH = RAG_DIR / "docs.faiss"
EMBEDDINGS_PATH = RAG_DIR / "embeddings.npy"


def _extract_text(filename: str, file_bytes: bytes) -> tuple[str, str]:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages).strip(), "pdf"
    try:
        text = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = file_bytes.decode("latin-1", errors="replace")
    return text.strip(), "txt"


def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    chunks: list[str] = []
    start = 0
    length = len(cleaned)
    while start < length:
        end = min(length, start + chunk_size)
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = max(0, end - overlap)
    return chunks


def _load_chunks() -> list[dict[str, Any]]:
    if not CHUNKS_PATH.exists():
        return []
    with CHUNKS_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _rebuild_vector_index(chunks: list[dict[str, Any]]) -> str:
    RAG_DIR.mkdir(parents=True, exist_ok=True)
    with CHUNKS_PATH.open("w", encoding="utf-8") as fh:
        json.dump(chunks, fh, ensure_ascii=False, indent=2)

    if not chunks:
        for path in (VECTORIZER_PATH, FAISS_INDEX_PATH, EMBEDDINGS_PATH):
            if path.exists():
                path.unlink()
        return "empty"

    texts = [c["text"] for c in chunks]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=2048, stop_words="english")
    matrix = vectorizer.fit_transform(texts).toarray().astype(np.float32)

    # L2-normalize so inner product == cosine similarity
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    matrix = matrix / norms

    joblib.dump(vectorizer, VECTORIZER_PATH)
    np.save(EMBEDDINGS_PATH, matrix)

    if HAS_FAISS:
        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        faiss.write_index(index, str(FAISS_INDEX_PATH))
        return "faiss"
    return "numpy_cosine"


def get_rag_status(db: Session) -> dict[str, Any]:
    docs = db.query(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc()).all()
    chunks = _load_chunks()
    return {
        "backend": "FAISS (IndexFlatIP)" if HAS_FAISS else "NumPy Cosine Fallback",
        "documents_count": len(docs),
        "total_chunks": len(chunks),
        "documents": [
            {
                "id": d.id,
                "filename": d.filename,
                "file_type": d.file_type,
                "chunk_count": d.chunk_count,
                "char_count": d.char_count,
                "preview_text": d.preview_text,
                "created_at": d.created_at.isoformat(),
            }
            for d in docs
        ],
    }


def ingest_document(db: Session, filename: str, file_bytes: bytes) -> dict[str, Any]:
    text, file_type = _extract_text(filename, file_bytes)
    if not text or len(text) < 20:
        raise ValueError("Could not extract readable text (minimum 20 characters required).")

    new_chunk_texts = _chunk_text(text)
    doc = KnowledgeDocument(
        filename=filename,
        file_type=file_type,
        chunk_count=len(new_chunk_texts),
        char_count=len(text),
        preview_text=text[:300],
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    chunks = _load_chunks()
    for idx, ch in enumerate(new_chunk_texts, start=1):
        chunks.append(
            {
                "doc_id": doc.id,
                "filename": doc.filename,
                "chunk_index": idx,
                "text": ch,
            }
        )
    engine = _rebuild_vector_index(chunks)
    return {
        "id": doc.id,
        "filename": doc.filename,
        "file_type": doc.file_type,
        "chunk_count": doc.chunk_count,
        "char_count": doc.char_count,
        "index_engine": engine,
    }


def delete_document(db: Session, doc_id: int) -> dict[str, Any]:
    doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == doc_id).first()
    if not doc:
        raise ValueError(f"Knowledge document #{doc_id} not found.")
    filename = doc.filename
    db.delete(doc)
    db.commit()

    chunks = [c for c in _load_chunks() if c.get("doc_id") != doc_id]
    _rebuild_vector_index(chunks)
    return {"deleted": True, "id": doc_id, "filename": filename}


def retrieve_relevant_chunks(query: str, top_k: int = 4) -> list[dict[str, Any]]:
    chunks = _load_chunks()
    if not chunks or not VECTORIZER_PATH.exists():
        return []

    vectorizer: TfidfVectorizer = joblib.load(VECTORIZER_PATH)
    q_vec = vectorizer.transform([query]).toarray().astype(np.float32)
    q_norm = np.linalg.norm(q_vec, axis=1, keepdims=True)
    if q_norm[0][0] == 0:
        # Return first few chunks as general business context if query has unseen terms
        return [
            {
                "filename": c["filename"],
                "chunk_index": c["chunk_index"],
                "score": 0.1,
                "text": c["text"],
            }
            for c in chunks[: min(top_k, len(chunks))]
        ]
    q_vec = q_vec / q_norm
    k = min(top_k, len(chunks))

    if HAS_FAISS and FAISS_INDEX_PATH.exists():
        index = faiss.read_index(str(FAISS_INDEX_PATH))
        scores, indices = index.search(q_vec, k)
        pairs = list(zip(indices[0].tolist(), scores[0].tolist()))
    elif EMBEDDINGS_PATH.exists():
        matrix = np.load(EMBEDDINGS_PATH)
        sims = (matrix @ q_vec.T).ravel()
        top_idx = np.argsort(-sims)[:k]
        pairs = [(int(i), float(sims[i])) for i in top_idx]
    else:
        return []

    results = []
    for idx, score in pairs:
        if 0 <= idx < len(chunks):
            c = chunks[idx]
            results.append(
                {
                    "filename": c["filename"],
                    "chunk_index": c["chunk_index"],
                    "score": round(float(score), 4),
                    "text": c["text"],
                }
            )
    return results
