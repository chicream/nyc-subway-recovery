"""Build the compact data bundle used by the GitHub Pages companion site."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from app import (
    DEFAULT_STATION, MONTHLY_COMPARE, MONTHLY_TREND, PERIOD, STATIONS,
    SUMMARY, WEEKLY, WEEKLY_COMPARE, hourly_comparison, map_comparison,
)
from preprocessing.calculate_recovery import WEEKDAY_ORDER, normalized_average, recovery_rate


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "data.json"


def clean(value: float, digits: int = 2) -> float | None:
    return round(float(value), digits) if np.isfinite(value) else None


def main() -> None:
    stations = map_comparison(PERIOD).sort_values(["borough", "station_complex"])
    weekly = WEEKLY.groupby(
        ["station_complex_id", "year", "week"], as_index=False
    ).agg(entries=("entries", "sum"), observed_dates=("observed_dates", "sum"))
    weekly["avg_daily"] = normalized_average(weekly.entries, weekly.observed_dates)
    weekly = weekly.pivot(
        index=["station_complex_id", "week"], columns="year", values="avg_daily"
    ).reset_index()
    weekly.columns.name = None
    weekly["recovery"] = recovery_rate(weekly[2024], weekly[2019])
    station_weekly = {}
    for station_id, frame in weekly.groupby("station_complex_id"):
        values = frame.sort_values("week").recovery.to_numpy(dtype=float)
        station_weekly[str(station_id)] = {
            "weeklyRates": [clean(value, 1) for value in values],
            "weekMin": clean(np.nanmin(values), 1),
            "weekMax": clean(np.nanmax(values), 1),
            "weekRange": clean(np.nanmax(values) - np.nanmin(values), 1),
        }
    station_rows = [
        {"id": str(r.station_complex_id), "name": r.station_complex, "borough": r.borough,
         "lat": clean(r.latitude, 6), "lon": clean(r.longitude, 6),
         "v19": clean(r.avg_daily_2019), "v24": clean(r.avg_daily_2024),
         "recovery": clean(r.recovery_rate, 1),
         **station_weekly[str(r.station_complex_id)]}
        for r in stations.itertuples()
    ]

    hourly = hourly_comparison(PERIOD)
    weekday_rank = {day: index for index, day in enumerate(WEEKDAY_ORDER)}
    hourly_lookup = {}
    for station_id, frame in hourly.groupby("station_complex_id"):
        frame = frame.assign(weekday_rank=frame.weekday.astype(str).map(weekday_rank)).sort_values(["weekday_rank", "hour"])
        hourly_lookup[str(station_id)] = {
            "r": [clean(v, 1) for v in frame.recovery_rate],
            "v19": [clean(v) for v in frame.avg_hourly_2019],
            "v24": [clean(v) for v in frame.avg_hourly_2024],
        }

    monthly_lookup = {}
    for station_id, frame in MONTHLY_COMPARE.groupby("station_complex_id"):
        ordered = frame.set_index("month").reindex(range(1, 13))
        monthly_lookup[str(station_id)] = [clean(v, 1) for v in ordered.recovery_rate]

    monthly_raw = MONTHLY_TREND.merge(
        STATIONS[["station_complex_id", "borough"]], on="station_complex_id",
        how="left", validate="many_to_one",
    )
    borough_monthly = {}
    for borough, frame in monthly_raw.groupby("borough"):
        grouped = frame.groupby(["year", "month"], as_index=False).agg(
            entries=("entries", "sum"), observed_dates=("observed_dates", "max")
        )
        grouped["avg_daily"] = normalized_average(grouped.entries, grouped.observed_dates)
        wide = grouped.pivot(index="month", columns="year", values="avg_daily")
        values = recovery_rate(wide[2024], wide[2019]).reindex(range(1, 13))
        borough_monthly[str(borough)] = [clean(v, 1) for v in values]

    weekly_rows = [
        {"borough": r.borough, "week": int(r.week), "recovery": clean(r.recovery_rate, 1)}
        for r in WEEKLY_COMPARE.sort_values(["borough", "week"]).itertuples()
    ]
    bundle = {
        "defaultStation": DEFAULT_STATION, "weekdays": WEEKDAY_ORDER,
        "summary": SUMMARY, "stations": station_rows, "hourly": hourly_lookup,
        "monthly": monthly_lookup, "boroughMonthly": borough_monthly,
        "weekly": weekly_rows,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(bundle, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
