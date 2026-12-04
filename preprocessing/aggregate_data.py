"""Validate downloaded aggregates and report cross-year station coverage."""

from __future__ import annotations

import argparse
from pathlib import Path
import pandas as pd


def validate(data_dir: Path) -> None:
    base_required = {"station_complex_id", "entries", "observed_dates"}
    station_sets = {}
    for year in (2019, 2024):
        for grain in ("hourly", "monthly"):
            path = data_dir / f"{grain}_{year}.csv"
            frame = pd.read_csv(path, dtype={"station_complex_id": str})
            required = base_required | ({"station_complex", "borough", "latitude", "longitude"} if grain == "monthly" else {"dow", "hour"})
            missing = required - set(frame.columns)
            if missing:
                raise ValueError(f"{path}: missing columns {sorted(missing)}")
            if (pd.to_numeric(frame["observed_dates"]) <= 0).any():
                raise ValueError(f"{path}: non-positive observed_dates")
            if grain == "monthly" and frame.station_complex_id.duplicated().any():
                duplicates = sorted(frame.loc[frame.station_complex_id.duplicated(), "station_complex_id"].unique())
                raise ValueError(
                    f"{path}: station_complex_id must be unique; duplicate IDs {duplicates[:20]}. "
                    "Run preprocessing/canonicalize_processed.py."
                )
            if grain == "hourly" and frame.duplicated(["station_complex_id", "dow", "hour"]).any():
                raise ValueError(f"{path}: duplicate station/weekday/hour rows")
            print(f"{path.name}: {len(frame):,} rows, {frame.station_complex_id.nunique():,} stations")
            if grain == "monthly":
                station_sets[year] = set(frame.station_complex_id)
    common = station_sets[2019] & station_sets[2024]
    print(f"Matched station IDs: {len(common):,}")
    for year in (2019, 2024):
        unmatched = sorted(station_sets[year] - common)
        print(f"Only in {year}: {len(unmatched):,} {unmatched[:20]}")

    for year in (2019, 2024):
        trend_path = data_dir / f"monthly_trend_{year}.csv"
        if not trend_path.exists():
            continue
        trend = pd.read_csv(trend_path, dtype={"station_complex_id": str})
        required = {"station_complex_id", "month", "entries", "observed_dates"}
        missing = required - set(trend.columns)
        if missing:
            raise ValueError(f"{trend_path}: missing columns {sorted(missing)}")
        if trend.duplicated(["station_complex_id", "month"]).any():
            raise ValueError(f"{trend_path}: duplicate station/month rows")
        months = set(pd.to_numeric(trend.month, errors="coerce").dropna().astype(int))
        if months != set(range(1, 13)):
            raise ValueError(f"{trend_path}: expected months 1-12, found {sorted(months)}")
        if (pd.to_numeric(trend.observed_dates, errors="coerce") <= 0).any():
            raise ValueError(f"{trend_path}: non-positive observed_dates")
        print(
            f"{trend_path.name}: {len(trend):,} rows, "
            f"{trend.station_complex_id.nunique():,} stations, 12 months"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed"))
    validate(parser.parse_args().data_dir)
