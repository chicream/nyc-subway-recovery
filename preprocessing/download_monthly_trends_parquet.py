"""Build 2019/2024 monthly station trends from TransitLab's MTA mirror.

TransitLab republishes the official NY Open Data values as typed monthly
Parquet files. This transport avoids repeated Socrata aggregation timeouts;
the project's data authority remains the MTA/NY Open Data datasets documented
in the README.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import duckdb
import pandas as pd


URL = (
    "https://data.transitlab.nyc/v1/subway_hourly_ridership/"
    "year={year}/month={month:02d}/{year}-{month:02d}.parquet"
)


def download_file(year: int, month: int, cache_dir: Path, force: bool) -> Path:
    path = cache_dir / str(year) / f"{year}-{month:02d}.parquet"
    if path.exists() and path.stat().st_size > 0 and not force:
        print(f"Using cached {path}", flush=True)
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".parquet.part")
    subprocess.run(
        [
            "curl", "--fail", "--silent", "--show-error", "--location",
            "--retry", "4", "--retry-all-errors", "--connect-timeout", "20",
            URL.format(year=year, month=month), "--output", str(temporary),
        ],
        check=True,
    )
    temporary.replace(path)
    print(f"Downloaded {path} ({path.stat().st_size / 1_000_000:.1f} MB)", flush=True)
    return path


def aggregate_file(path: Path, month: int) -> pd.DataFrame:
    safe_path = str(path).replace("'", "''")
    return duckdb.sql(
        f"""
        SELECT
            CAST(station_complex_id AS VARCHAR) AS station_complex_id,
            {month}::INTEGER AS month,
            SUM(ridership)::DOUBLE AS entries,
            COUNT(DISTINCT CAST(transit_timestamp AS DATE))::INTEGER AS observed_dates
        FROM read_parquet('{safe_path}')
        WHERE transit_mode = 'subway'
        GROUP BY station_complex_id
        ORDER BY station_complex_id
        """
    ).df()


def build_year(
    year: int,
    months: tuple[int, ...],
    cache_dir: Path,
    output_dir: Path,
    force: bool,
) -> Path:
    frames = [
        aggregate_file(download_file(year, month, cache_dir, force), month)
        for month in months
    ]
    result = pd.concat(frames, ignore_index=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"monthly_trend_{year}.csv"
    result.to_csv(output, index=False)
    print(
        f"Wrote {output}: {len(result):,} station-month rows, "
        f"{result.station_complex_id.nunique():,} stations",
        flush=True,
    )
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=[2019, 2024], choices=[2019, 2024])
    parser.add_argument("--months", nargs="+", type=int, default=list(range(1, 13)), choices=range(1, 13))
    parser.add_argument("--cache-dir", type=Path, default=Path("data/raw/monthly_parquet"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    for year in args.years:
        build_year(year, tuple(args.months), args.cache_dir, args.output_dir, args.force)


if __name__ == "__main__":
    main()
