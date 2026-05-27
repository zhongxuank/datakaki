from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
INDEX_DIR = ROOT / "ai" / "index"
INDEX_DIR.mkdir(parents=True, exist_ok=True)

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")


def _catalog_documents(catalog: list[dict]) -> list[dict]:
    docs = []
    for entry in catalog:
        parts = [
            entry.get("title", ""),
            entry.get("description", ""),
            " ".join(entry.get("topics", [])),
            " ".join(item["name"] for item in entry.get("join_keys", [])),
        ]
        for column in entry.get("columns", []):
            parts.append(f"{column.get('name')}: {column.get('description', '')}")
        docs.append(
            {
                "dataset_id": entry["dataset_id"],
                "title": entry.get("title", entry["dataset_id"]),
                "text": " ".join(part for part in parts if part),
            }
        )
    return docs


def build_index(catalog: list[dict]) -> None:
    import faiss
    from sentence_transformers import SentenceTransformer

    docs = _catalog_documents(catalog)
    if not docs:
        return
    model = SentenceTransformer(MODEL_NAME)
    embeddings = model.encode([doc["text"] for doc in docs], show_progress_bar=False)
    embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings.astype("float32"))

    faiss.write_index(index, str(INDEX_DIR / "catalog.faiss"))
    with (INDEX_DIR / "catalog_docs.json").open("w", encoding="utf-8") as handle:
        json.dump(docs, handle, indent=2)


def _keyword_search(message: str, catalog: list[dict], top_k: int = 3) -> list[dict]:
    query = message.lower()
    scored = []
    for entry in catalog:
        haystack = " ".join(
            [
                entry.get("title", ""),
                entry.get("description", ""),
                " ".join(entry.get("topics", [])),
            ]
        ).lower()
        score = sum(1 for token in query.split() if token in haystack)
        scored.append((score, entry))
    scored.sort(key=lambda item: item[0], reverse=True)
    results = []
    for score, entry in scored[:top_k]:
        if score == 0 and results:
            break
        results.append(
            {
                "dataset_id": entry["dataset_id"],
                "title": entry.get("title", entry["dataset_id"]),
                "text": entry.get("description", ""),
            }
        )
    return results or [
        {
            "dataset_id": entry["dataset_id"],
            "title": entry.get("title", entry["dataset_id"]),
            "text": entry.get("description", ""),
        }
        for entry in catalog[:top_k]
    ]


def search_catalog(query: str, catalog: list[dict], top_k: int = 3) -> list[dict]:
    if os.getenv("USE_KEYWORD_SEARCH", "false").lower() == "true":
        return _keyword_search(query, catalog, top_k=top_k)

    try:
        import faiss
        from sentence_transformers import SentenceTransformer

        docs = _catalog_documents(catalog)
        if not docs:
            return []
        model = SentenceTransformer(MODEL_NAME)
        query_embedding = model.encode([query])
        query_embedding = query_embedding / np.linalg.norm(query_embedding, axis=1, keepdims=True)

        index_path = INDEX_DIR / "catalog.faiss"
        docs_path = INDEX_DIR / "catalog_docs.json"
        if index_path.exists() and docs_path.exists():
            index = faiss.read_index(str(index_path))
            with docs_path.open(encoding="utf-8") as handle:
                indexed_docs = json.load(handle)
        else:
            build_index(catalog)
            index = faiss.read_index(str(index_path))
            with docs_path.open(encoding="utf-8") as handle:
                indexed_docs = json.load(handle)

        distances, indices = index.search(query_embedding.astype("float32"), min(top_k, len(indexed_docs)))
        results = []
        for idx in indices[0]:
            if idx < 0 or idx >= len(indexed_docs):
                continue
            results.append(indexed_docs[idx])
        return results
    except Exception:
        return _keyword_search(query, catalog, top_k=top_k)
