#!/usr/bin/env python3
"""Build master catalog index and join compatibility report."""

from __future__ import annotations

import json
import sys
from itertools import combinations
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.config import CATALOG_DIR, DATA_DIR


def main() -> None:
    entries = []
    for path in sorted(CATALOG_DIR.glob("d_*.yaml")):
        with path.open(encoding="utf-8") as handle:
            entry = yaml.safe_load(handle)
        entries.append(entry)

    master = {"datasets": entries}
    out_path = CATALOG_DIR / "datasets.yaml"
    with out_path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(master, handle, sort_keys=False, allow_unicode=True)

    join_report = []
    for left, right in combinations(entries, 2):
        left_keys = {item["name"] for item in left.get("join_keys", [])}
        right_keys = {item["name"] for item in right.get("join_keys", [])}
        shared = sorted(left_keys & right_keys)
        join_report.append(
            {
                "left": left["dataset_id"],
                "right": right["dataset_id"],
                "shared_keys": shared,
                "compatible": bool(shared),
            }
        )

    report_path = DATA_DIR / "join_compatibility.json"
    with report_path.open("w", encoding="utf-8") as handle:
        json.dump(join_report, handle, indent=2)

    print(f"Wrote {out_path} ({len(entries)} datasets)")
    print(f"Wrote {report_path}")


if __name__ == "__main__":
    main()
