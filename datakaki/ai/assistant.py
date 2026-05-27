from __future__ import annotations

import json
import os
from pathlib import Path

import requests

from ai.index_catalog import search_catalog

PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "system.txt"


def _ollama_available() -> bool:
    host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    try:
        response = requests.get(f"{host}/api/tags", timeout=2)
        return response.ok
    except Exception:
        return False


def _ollama_answer(message: str, catalog: list[dict], matches: list[dict]) -> str:
    host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
    system_prompt = PROMPT_PATH.read_text(encoding="utf-8")
    context = json.dumps(
        [{"dataset_id": item["dataset_id"], "title": item["title"], "summary": item["text"][:400]} for item in matches],
        indent=2,
    )
    prompt = (
        f"{system_prompt}\n\nRelevant datasets:\n{context}\n\nUser question: {message}\n\n"
        "Answer in 2-4 sentences and name the datasets to load."
    )
    response = requests.post(
        f"{host}/api/generate",
        json={"model": model, "prompt": prompt, "stream": False},
        timeout=60,
    )
    response.raise_for_status()
    return response.json().get("response", "").strip()


def suggest_datasets(message: str, catalog: list[dict]) -> dict:
    matches = search_catalog(message, catalog, top_k=3)
    titles = [match["title"] for match in matches]
    dataset_ids = [match["dataset_id"] for match in matches]

    if _ollama_available() and os.getenv("ENABLE_AI", "false").lower() == "true":
        answer = _ollama_answer(message, catalog, matches)
        action_note = "Loaded suggested datasets into the visualiser."
    else:
        answer = (
            "Based on semantic search, these datasets look most relevant to your question. "
            "Enable Ollama locally with ENABLE_AI=true for generative answers."
        )
        action_note = "Loaded top semantic matches into the visualiser."

    return {
        "answer": answer,
        "suggested_titles": titles,
        "dataset_ids": dataset_ids,
        "action_note": action_note,
    }
