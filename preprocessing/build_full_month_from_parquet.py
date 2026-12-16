"""Build full-month dashboard caches from locally cached MTA parquet files.

The resulting files keep the existing dashboard schema while replacing the
original matched-week sample with every service date in the selected month.
Ridership is summed across fare/payment rows; transfers are not added because
they are already included in the MTA ridership field.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd


YEARS = (2019, 2024)


def build_year(source: Path, output: Path, year: int, month: int) -> None:
    parquet = source / str(year) / f"{year}-{month:02d}.parquet"
    if not parquet.exists():
        raise FileNotFoundError(f"Missing cached source: {parquet}")
    safe_path = str(parquet).replace("'", "''")

    monthly = duckdb.sql(
        f"""
        SELECT
            CAST(station_complex_id AS VARCHAR) AS station_complex_id,
            ANY_VALUE(station_complex) AS station_complex,
            ANY_VALUE(borough) AS borough,
            MEDIAN(latitude)::DOUBLE AS latitude,
            MEDIAN(longitude)::DOUBLE AS longitude,
            SUM(ridership)::DOUBLE AS entries,
            COUNT(DISTINCT CAST(transit_timestamp AS DATE))::INTEGER AS observed_dates,
            {month}::INTEGER AS month
        FROM read_parquet('{safe_path}')
        WHERE transit_mode = 'subway'
        GROUP BY station_complex_id
        ORDER BY station_complex_id
        """
    ).df()

    hourly = duckdb.sql(
        f"""
        SELECT
            CAST(station_complex_id AS VARCHAR) AS station_complex_id,
            EXTRACT('hour' FROM transit_timestamp)::INTEGER AS hour,
            SUM(ridership)::DOUBLE AS entries,
            DAYOFWEEK(transit_timestamp)::INTEGER AS dow,
            COUNT(DISTINCT CAST(transit_timestamp AS DATE))::INTEGER AS observed_dates,
            {month}::INTEGER AS month
        FROM read_parquet('{safe_path}')
        WHERE transit_mode = 'subway'
        GROUP BY station_complex_id, hour, dow
        ORDER BY station_complex_id, dow, hour
        """
    ).df()

    # Four complete, non-overlapping seven-day windows provide a like-for-like
    # week-to-week sensitivity check. October 1 falls on the same weekday in
    # 2019 and 2024, so each paired window has identical weekday composition.
    weekly = duckdb.sql(
        f"""
        SELECT
            CAST(station_complex_id AS VARCHAR) AS station_complex_id,
            ((DAY(CAST(transit_timestamp AS DATE)) - 1) // 7 + 1)::INTEGER AS week,
            SUM(ridership)::DOUBLE AS entries,
            COUNT(DISTINCT CAST(transit_timestamp AS DATE))::INTEGER AS observed_dates,
            {month}::INTEGER AS month
        FROM read_parquet('{safe_path}')
        WHERE transit_mode = 'subway'
          AND DAY(CAST(transit_timestamp AS DATE)) <= 28
        GROUP BY station_complex_id, week
        ORDER BY station_complex_id, week
        """
    ).df()

    output.mkdir(parents=True, exist_ok=True)
    monthly_path = output / f"monthly_{year}.csv"
    hourly_path = output / f"hourly_{year}.csv"
    weekly_path = output / f"weekly_{year}.csv"
    monthly.to_csv(monthly_path, index=False)
    hourly.to_csv(hourly_path, index=False)
    weekly.to_csv(weekly_path, index=False)
    print(
        f"{year}: {len(monthly):,} stations, {len(hourly):,} station-day-hour cells, "
        f"and {len(weekly):,} station-week cells; "
        f"{int(monthly.observed_dates.max())} observed dates"
    )


def validate(output: Path, month: int) -> None:
    station_sets: dict[int, set[str]] = {}
    for year in YEARS:
        monthly = pd.read_csv(
            output / f"monthly_{year}.csv", dtype={"station_complex_id": str}
        )
        hourly = pd.read_csv(
            output / f"hourly_{year}.csv", dtype={"station_complex_id": str}
        )
        weekly = pd.read_csv(
            output / f"weekly_{year}.csv", dtype={"station_complex_id": str}
        )
        if monthly.station_complex_id.duplicated().any():
            raise ValueError(f"monthly_{year}.csv contains duplicate station IDs")
        if hourly.duplicated(["station_complex_id", "dow", "hour"]).any():
            raise ValueError(f"hourly_{year}.csv contains duplicate cells")
        if weekly.duplicated(["station_complex_id", "week"]).any():
            raise ValueError(f"weekly_{year}.csv contains duplicate cells")
        if set(monthly.month.astype(int)) != {month}:
            raise ValueError(f"monthly_{year}.csv contains an unexpected month")
        if set(hourly.month.astype(int)) != {month}:
            raise ValueError(f"hourly_{year}.csv contains an unexpected month")
        if set(weekly.month.astype(int)) != {month}:
            raise ValueError(f"weekly_{year}.csv contains an unexpected month")
        if set(weekly.week.astype(int)) != {1, 2, 3, 4}:
            raise ValueError(f"weekly_{year}.csv must contain four complete windows")
        if int(weekly.observed_dates.max()) != 7:
            raise ValueError(f"weekly_{year}.csv does not cover complete seven-day windows")
        station_sets[year] = set(monthly.station_complex_id)
    common = station_sets[2019] & station_sets[2024]
    if len(common) < 400:
        raise ValueError(f"Expected at least 400 matched stations, found {len(common)}")
    print(f"Validated {len(common):,} matched station complexes")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--month", type=int, default=10, choices=range(1, 13))
    parser.add_argument(
        "--source", type=Path, default=Path("data/raw/monthly_parquet")
    )
    parser.add_argument("--output", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    for year in YEARS:
        build_year(args.source, args.output, year, args.month)
    validate(args.output, args.month)


if __name__ == "__main__":
    main()
