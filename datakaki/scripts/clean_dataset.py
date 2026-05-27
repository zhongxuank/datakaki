#!/usr/bin/env python3
"""Clean raw datasets into join-ready Parquet files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.config import CATALOG_DIR, CURATED_DIR, RAW_DIR


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_")


def parse_quarter(value: str) -> pd.Timestamp | pd.NaT:
    if not isinstance(value, str):
        return pd.NaT
    match = re.match(r"(\d{4})-Q([1-4])", value.strip())
    if not match:
        return pd.NaT
    year, quarter = int(match.group(1)), int(match.group(2))
    month = (quarter - 1) * 3 + 1
    return pd.Timestamp(year=year, month=month, day=1)


def clean_weather(rows: list[dict], catalog: dict) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    df["reading_value"] = pd.to_numeric(df["reading_value"], errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["location_longitude"] = pd.to_numeric(df["location_longitude"], errors="coerce")
    df["location_latitude"] = pd.to_numeric(df["location_latitude"], errors="coerce")
    df["station_id"] = df["station_id"].astype(str)

    metric = catalog.get("metric", "reading_value")
    agg = catalog.get("aggregation", "daily_station_mean")
    if agg == "daily_station_sum":
        daily = (
            df.groupby(["date", "station_id", "station_name", "location_longitude", "location_latitude"], as_index=False)[
                "reading_value"
            ]
            .sum()
            .rename(columns={"reading_value": metric})
        )
    else:
        daily = (
            df.groupby(["date", "station_id", "station_name", "location_longitude", "location_latitude"], as_index=False)[
                "reading_value"
            ]
            .mean()
            .rename(columns={"reading_value": metric})
        )

    national = (
        daily.groupby("date", as_index=False)[metric]
        .mean()
        .assign(series="national_average")
    )
    national["station_id"] = "NATIONAL"
    national["station_name"] = "Singapore (national average)"
    national["location_longitude"] = 103.8198
    national["location_latitude"] = 1.3521

    out = pd.concat([daily, national], ignore_index=True)
    out["year"] = out["date"].dt.year
    out["month"] = out["date"].dt.month
    out["year_month"] = out["date"].dt.to_period("M").astype(str)
    return out


def clean_hdb(rows: list[dict], catalog: dict) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    df["price"] = pd.to_numeric(df["price"].replace({"na": None, "-": None, "": None}), errors="coerce")
    df["date"] = df["quarter"].apply(parse_quarter)
    df["town_slug"] = df["town"].astype(str).map(slugify)
    df = df.dropna(subset=["price", "date"])
    df["year"] = df["date"].dt.year
    df["year_month"] = df["date"].dt.to_period("M").astype(str)

    flat_filter = catalog.get("flat_type_filter")
    if flat_filter:
        df = df[df["flat_type"].isin(flat_filter)]

    latest = df.groupby(["town", "town_slug"], as_index=False).agg(
        date=("date", "max"),
        price=("price", "last"),
        flat_type=("flat_type", "last"),
        quarter=("quarter", "last"),
    )
    latest["year"] = latest["date"].dt.year
    latest["year_month"] = latest["date"].dt.to_period("M").astype(str)
    return latest


CLEANERS = {
    "weather": clean_weather,
    "hdb_resale": clean_hdb,
}


def clean_dataset(dataset_id: str) -> pd.DataFrame:
    catalog_path = CATALOG_DIR / f"{dataset_id}.yaml"
    with catalog_path.open(encoding="utf-8") as handle:
        catalog = yaml.safe_load(handle)

    rows_path = RAW_DIR / f"{dataset_id}_rows.json"
    with rows_path.open(encoding="utf-8") as handle:
        rows = json.load(handle)

    cleaner = CLEANERS[catalog["cleaner"]]
    df = cleaner(rows, catalog)

    CURATED_DIR.mkdir(parents=True, exist_ok=True)
    parquet_path = CURATED_DIR / f"{dataset_id}.parquet"
    df.to_parquet(parquet_path, index=False)

    schema = {
        "dataset_id": dataset_id,
        "columns": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "row_count": len(df),
        "join_keys": [item["name"] for item in catalog.get("join_keys", [])],
    }
    schema_path = CURATED_DIR / f"{dataset_id}.schema.json"
    with schema_path.open("w", encoding="utf-8") as handle:
        json.dump(schema, handle, indent=2)

    print(f"Cleaned {len(df)} rows -> {parquet_path}")
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean raw dataset into curated Parquet")
    parser.add_argument("dataset_id")
    args = parser.parse_args()
    clean_dataset(args.dataset_id)


if __name__ == "__main__":
    main()
