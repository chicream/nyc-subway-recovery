"""Download resumable monthly station aggregates for 2019 and 2024.

Each API request covers one calendar month and returns station × service-day
totals. Local aggregation then produces average-daily station totals without a
high-dimensional full-year Socrata query.
"""

from __future__ import annotations

import argparse
import calendar
import csv
from pathlib import Path

import pandas as pd

from preprocessing.download_data import DATASETS, fetch_pages, write_csv


def download_month(year: int, month: int, cache_dir: Path, force: bool) -> list[Path]:
    last_day = calendar.monthrange(year, month)[1]
    paths: list[Path] = []
    # Week-sized requests are much more reliable than a full-month grouped
    # request on the historical Socrata datasets.
    for start_day in range(1, last_day + 1, 7):
        end_day = min(start_day + 6, last_day)
        cache_path = cache_dir / str(year) / (
            f"{year}-{month:02d}-{start_day:02d}-{end_day:02d}.csv"
        )
        paths.append(cache_path)
        if cache_path.exists() and not force:
            print(f"Using cached {cache_path}", flush=True)
            continue
        where = (
            'transit_mode="subway" AND '
            f'transit_timestamp between "{year}-{month:02d}-{start_day:02d}T00:00:00" '
            f'and "{year}-{month:02d}-{end_day:02d}T23:59:59"'
        )
        rows = fetch_pages(
            DATASETS[year],
            "station_complex_id,date_extract_d(transit_timestamp) AS day,sum(ridership) AS entries",
            where,
            "station_complex_id,day",
            "station_complex_id,day",
        )
        write_csv(cache_path, rows)
    return paths


def build_year(
    year: int,
    months: tuple[int, ...],
    cache_dir: Path,
    output_dir: Path,
    force: bool,
) -> Path:
    daily_parts: list[pd.DataFrame] = []
    for month in months:
        print(f"Downloading {calendar.month_name[month]} {year}", flush=True)
        paths = download_month(year, month, cache_dir, force)
        for path in paths:
            frame = pd.read_csv(path, dtype={"station_complex_id": str})
            frame["month"] = month
            frame["entries"] = pd.to_numeric(frame["entries"], errors="raise")
            daily_parts.append(frame)

    daily = pd.concat(daily_parts, ignore_index=True)
    monthly = daily.groupby(["station_complex_id", "month"], as_index=False).agg(
        entries=("entries", "sum"),
        observed_dates=("day", "nunique"),
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"monthly_trend_{year}.csv"
    monthly.to_csv(output_path, index=False)
    print(
        f"Wrote {output_path}: {len(monthly):,} rows, "
        f"{monthly.station_complex_id.nunique():,} stations",
        flush=True,
    )
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=[2019, 2024], choices=DATASETS)
    parser.add_argument("--months", nargs="+", type=int, default=list(range(1, 13)), choices=range(1, 13))
    parser.add_argument("--cache-dir", type=Path, default=Path("data/raw/monthly_trends"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    for year in args.years:
        build_year(year, tuple(args.months), args.cache_dir, args.output_dir, args.force)


if __name__ == "__main__":
    main()
