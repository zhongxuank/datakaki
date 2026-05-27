"""Shared configuration for data.gov.sg API access."""

from __future__ import annotations

import os
from pathlib import Path

import requests
from dotenv import load_dotenv
import time

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CURATED_DIR = DATA_DIR / "curated"
CATALOG_DIR = DATA_DIR / "catalog"

load_dotenv(ROOT / ".env")

METADATA_BASE = "https://api-production.data.gov.sg/v2/public/api"
DATASTORE_BASE = "https://data.gov.sg/api/action/datastore_search"


def api_headers() -> dict[str, str]:
    headers: dict[str, str] = {}
    key = os.getenv("DATAGOVSG_API_KEY")
    if key:
        headers["x-api-key"] = key
    return headers


def get_metadata(dataset_id: str) -> dict:
    url = f"{METADATA_BASE}/datasets/{dataset_id}/metadata"
    response = requests.get(url, headers=api_headers(), timeout=60)
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") != 0:
        raise RuntimeError(payload.get("errorMsg", "metadata fetch failed"))
    return payload["data"]


def fetch_rows(
    dataset_id: str,
    *,
    limit: int = 1000,
    offset: int = 0,
    filters: dict | None = None,
    max_retries: int = 5,
) -> dict:
    params: dict = {"resource_id": dataset_id, "limit": limit, "offset": offset}
    if filters:
        import json

        params["filters"] = json.dumps(filters)

    for attempt in range(max_retries):
        response = requests.get(DATASTORE_BASE, params=params, headers=api_headers(), timeout=120)
        if response.status_code == 429:
            time.sleep(2 ** attempt + 1)
            continue
        response.raise_for_status()
        payload = response.json()
        if not payload.get("success"):
            raise RuntimeError(str(payload.get("error", "datastore fetch failed")))
        return payload["result"]
    raise RuntimeError("Rate limit exceeded after retries")
