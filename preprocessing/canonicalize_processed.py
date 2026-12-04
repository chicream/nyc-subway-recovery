"""Repair historical period caches to one row per station complex."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from preprocessing.calculate_recovery import collapse_station_complex_rows


def canonicalize(data_dir: Path, years: tuple[int, ...] = (2019, 2024)) -> None:
    for year in years:
        path = data_dir / f"monthly_{year}.csv"
        frame = pd.read_csv(path, dtype={"station_complex_id": str})
        before = len(frame)
        collapsed = collapse_station_complex_rows(frame)
        collapsed.to_csv(path, index=False)
        print(
            f"{path.name}: {before:,} rows -> {len(collapsed):,} unique station complexes"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--years", nargs="+", type=int, default=[2019, 2024])
    args = parser.parse_args()
    canonicalize(args.data_dir, tuple(args.years))
