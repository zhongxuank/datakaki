#!/usr/bin/env python3
"""Run fetch + clean for all catalog datasets."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.config import CATALOG_DIR
from scripts.build_catalog import main as build_catalog


def run(cmd: list[str]) -> None:
    print("$", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main() -> None:
    dataset_ids = sorted(path.stem for path in CATALOG_DIR.glob("d_*.yaml"))
    root = Path(__file__).resolve().parents[1]
    py = sys.executable

    for dataset_id in dataset_ids:
        run([py, str(root / "scripts/fetch_dataset.py"), dataset_id])
        run([py, str(root / "scripts/clean_dataset.py"), dataset_id])

    build_catalog()


if __name__ == "__main__":
    main()
