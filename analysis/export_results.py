"""Export report-ready evidence tables from the verified processed cache."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from analysis.demo_findings import comparison, load_hourly, load_monthly, load_weekly


def build_tables() -> dict[str, pd.DataFrame]:
    monthly = load_monthly()
    station_sets = {
        year: set(monthly.loc[monthly.year.eq(year), "station_complex_id"])
        for year in (2019, 2024)
    }
    common_ids = station_sets[2019] & station_sets[2024]
    monthly = monthly[monthly.station_complex_id.isin(common_ids)].copy()
    meta = monthly.sort_values("year").drop_duplicates("station_complex_id", keep="last")[[
        "station_complex_id", "station_complex", "borough"
    ]]

    borough_raw = monthly.groupby(["borough", "year"], as_index=False).agg(
        entries=("entries", "sum"), observed_dates=("observed_dates", "max")
    )
    borough = comparison(borough_raw, ["borough"]).rename(
        columns={2019: "avg_daily_2019", 2024: "avg_daily_2024"}
    )

    station = comparison(monthly, ["station_complex_id"]).merge(
        meta, on="station_complex_id", validate="one_to_one"
    ).rename(columns={2019: "avg_daily_2019", 2024: "avg_daily_2024"})

    hourly = load_hourly()
    hourly = hourly[hourly.station_complex_id.isin(common_ids)].copy()
    hourly["day_type"] = hourly.dow.astype(int).map(
        lambda day: "Weekend" if day in (0, 6) else "Weekday"
    )
    day_type = comparison(hourly, ["day_type"]).rename(
        columns={2019: "avg_station_hour_2019", 2024: "avg_station_hour_2024"}
    )
    hourly["peak"] = hourly.hour.astype(int).map(
        lambda hour: "AM peak (07:00-09:59)"
        if 7 <= hour <= 9
        else ("PM peak (16:00-18:59)" if 16 <= hour <= 18 else "Other")
    )
    peak = comparison(hourly[hourly.peak.ne("Other")], ["peak"]).rename(
        columns={2019: "avg_station_hour_2019", 2024: "avg_station_hour_2024"}
    )
    weekly = load_weekly().merge(
        meta[["station_complex_id", "borough"]],
        on="station_complex_id", validate="many_to_one",
    )
    weekly_raw = weekly.groupby(["borough", "week", "year"], as_index=False).agg(
        entries=("entries", "sum"), observed_dates=("observed_dates", "max")
    )
    weekly_result = comparison(weekly_raw, ["borough", "week"]).rename(
        columns={2019: "avg_daily_2019", 2024: "avg_daily_2024"}
    )
    return {
        "borough_recovery": borough.sort_values("recovery_rate", ascending=False),
        "station_recovery": station.sort_values("recovery_rate", ascending=False),
        "day_type_recovery": day_type,
        "peak_recovery": peak,
        "weekly_variability": weekly_result,
    }


def export(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    tables = build_tables()
    for name, frame in tables.items():
        frame.to_csv(output_dir / f"{name}.csv", index=False)

    borough = tables["borough_recovery"].set_index("borough")
    day_type = tables["day_type_recovery"].set_index("day_type")
    peak = tables["peak_recovery"].set_index("peak")
    weekly_ranges = tables["weekly_variability"].groupby("borough").recovery_rate.agg(["min", "max"])
    weekly_ranges["range"] = weekly_ranges["max"] - weekly_ranges["min"]
    summary = f"""# Verified full-October findings

Scope: all 31 days of October 2019 versus all 31 days of October 2024. These descriptive results do not represent either full year and do not establish causality.

1. Queens had the highest borough recovery at **{borough.loc['Queens', 'recovery_rate']:.1f}%**; the Bronx had the lowest at **{borough.loc['Bronx', 'recovery_rate']:.1f}%**.
2. Weekend recovery was **{day_type.loc['Weekend', 'recovery_rate']:.1f}%**, compared with **{day_type.loc['Weekday', 'recovery_rate']:.1f}%** on weekdays.
3. AM peak recovery was **{peak.loc['AM peak (07:00-09:59)', 'recovery_rate']:.1f}%**, compared with **{peak.loc['PM peak (16:00-18:59)', 'recovery_rate']:.1f}%** during the PM peak.
4. Across four complete matched weeks, Queens ranged from **{weekly_ranges.loc['Queens', 'min']:.1f}%–{weekly_ranges.loc['Queens', 'max']:.1f}%** and remained above the Bronx, which ranged from **{weekly_ranges.loc['Bronx', 'min']:.1f}%–{weekly_ranges.loc['Bronx', 'max']:.1f}%**. Borough week-to-week ranges were **{weekly_ranges['range'].min():.1f}–{weekly_ranges['range'].max():.1f} percentage points**.

The weekly sensitivity view uses October 1–7, 8–14, 15–21, and 22–28. Each paired window contains the same weekdays in 2019 and 2024. All values are generated from the processed official MTA aggregates. Station-complex period tables contain one row per complex, preventing multi-coordinate transfer complexes from being counted more than once.
"""
    (output_dir / "findings_summary.md").write_text(summary, encoding="utf-8")
    print(f"Exported {len(tables)} evidence tables and summary to {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    export(parser.parse_args().output_dir)
