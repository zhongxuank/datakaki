from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
CATALOG_DIR = ROOT / "data" / "catalog"
CURATED_DIR = ROOT / "data" / "curated"
ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def load_catalog() -> list[dict]:
    master_path = CATALOG_DIR / "datasets.yaml"
    if master_path.exists():
        with master_path.open(encoding="utf-8") as handle:
            return yaml.safe_load(handle).get("datasets", [])
    return [yaml.safe_load(path.read_text(encoding="utf-8")) for path in sorted(CATALOG_DIR.glob("d_*.yaml"))]


def load_dataset(dataset_id: str) -> pd.DataFrame:
    path = CURATED_DIR / f"{dataset_id}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"Missing curated dataset: {path}")
    return pd.read_parquet(path)


def load_town_centroids() -> dict[str, dict[str, float]]:
    with (ASSETS_DIR / "town_centroids.json").open(encoding="utf-8") as handle:
        return json.load(handle)


def shared_join_keys(selected_ids: list[str], catalog: list[dict]) -> list[str]:
    if len(selected_ids) < 2:
        return []
    key_sets = []
    catalog_map = {entry["dataset_id"]: entry for entry in catalog}
    for dataset_id in selected_ids:
        entry = catalog_map.get(dataset_id, {})
        key_sets.append({item["name"] for item in entry.get("join_keys", [])})
    shared = set.intersection(*key_sets) if key_sets else set()
    return sorted(shared)


def dataset_options(catalog: list[dict]) -> list[dict]:
    return [
        {
            "label": entry.get("title", entry["dataset_id"]),
            "value": entry["dataset_id"],
        }
        for entry in catalog
    ]
