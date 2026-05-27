#!/usr/bin/env python3
"""Fetch dataset metadata and raw rows from data.gov.sg."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.config import CATALOG_DIR, RAW_DIR, fetch_rows, get_metadata


def load_catalog_entry(dataset_id: str) -> dict:
    path = CATALOG_DIR / f"{dataset_id}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Missing catalog file: {path}")
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def fetch_all_rows(dataset_id: str, catalog: dict) -> list[dict]:
    fetch_cfg = catalog.get("fetch", {})
    date_range = fetch_cfg.get("date_range")
    records: list[dict] = []

    if date_range:
        start, end = date_range
        from datetime import datetime, timedelta

        current = datetime.strptime(start, "%Y-%m-%d").date()
        end_date = datetime.strptime(end, "%Y-%m-%d").date()
        while current <= end_date:
            day = current.isoformat()
            offset = 0
            while True:
                result = fetch_rows(dataset_id, limit=1000, offset=offset, filters={"date": day})
                batch = result.get("records", [])
                if not batch:
                    break
                records.extend(batch)
                offset += len(batch)
                if offset >= result.get("total", 0):
                    break
                time.sleep(0.6)
            current += timedelta(days=1)
            time.sleep(0.6)
        return records

    offset = 0
    max_rows = fetch_cfg.get("max_rows")
    while True:
        result = fetch_rows(dataset_id, limit=1000, offset=offset)
        batch = result.get("records", [])
        if not batch:
            break
        records.extend(batch)
        offset += len(batch)
        if max_rows and len(records) >= max_rows:
            records = records[:max_rows]
            break
        if offset >= result.get("total", 0):
            break
        time.sleep(0.6)
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch raw dataset from data.gov.sg")
    parser.add_argument("dataset_id", help="Dataset ID, e.g. d_abc123")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    catalog = load_catalog_entry(args.dataset_id)

    metadata = get_metadata(args.dataset_id)
    meta_path = RAW_DIR / f"{args.dataset_id}_metadata.json"
    with meta_path.open("w", encoding="utf-8") as handle:
        json.dump(metadata, handle, indent=2)

    records = fetch_all_rows(args.dataset_id, catalog)
    rows_path = RAW_DIR / f"{args.dataset_id}_rows.json"
    with rows_path.open("w", encoding="utf-8") as handle:
        json.dump(records, handle)

    print(f"Fetched {len(records)} rows -> {rows_path}", flush=True)


if __name__ == "__main__":
    main()
