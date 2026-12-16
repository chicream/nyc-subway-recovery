"""Calculate reproducible demo findings from the cached official aggregates."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from preprocessing.calculate_recovery import normalized_average, recovery_rate

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
MIN_BASELINE_DAILY = 1_000


def load_monthly() -> pd.DataFrame:
    parts = []
    for year in (2019, 2024):
        frame = pd.read_csv(DATA / f"monthly_{year}.csv", dtype={"station_complex_id": str})
        frame["year"] = year
        parts.append(frame)
    return pd.concat(parts, ignore_index=True)


def load_hourly() -> pd.DataFrame:
    parts = []
    for year in (2019, 2024):
        frame = pd.read_csv(DATA / f"hourly_{year}.csv", dtype={"station_complex_id": str})
        frame["year"] = year
        parts.append(frame)
    return pd.concat(parts, ignore_index=True)


def load_weekly() -> pd.DataFrame:
    parts = []
    for year in (2019, 2024):
        frame = pd.read_csv(DATA / f"weekly_{year}.csv", dtype={"station_complex_id": str})
        frame["year"] = year
        parts.append(frame)
    return pd.concat(parts, ignore_index=True)


def comparison(frame: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    grouped = frame.groupby(keys + ["year"], as_index=False).agg(entries=("entries", "sum"), observed_dates=("observed_dates", "sum"))
    grouped["average"] = normalized_average(grouped.entries, grouped.observed_dates)
    wide = grouped.pivot(index=keys, columns="year", values="average").reset_index()
    wide.columns.name = None
    wide["recovery_rate"] = recovery_rate(wide[2024], wide[2019])
    return wide


def main() -> None:
    monthly = load_monthly()
    station_sets = {
        year: set(monthly.loc[monthly.year.eq(year), "station_complex_id"])
        for year in (2019, 2024)
    }
    common_ids = station_sets[2019] & station_sets[2024]
    monthly = monthly[monthly.station_complex_id.isin(common_ids)].copy()
    station_meta = monthly.sort_values("year").drop_duplicates("station_complex_id", keep="last")[["station_complex_id", "station_complex", "borough"]]

    # Borough totals: observed dates use max, not sum, because stations share dates.
    borough_raw = monthly.groupby(["borough", "year", "month"], as_index=False).agg(entries=("entries", "sum"), observed_dates=("observed_dates", "max"))
    borough = comparison(borough_raw, ["borough"])
    print("\nFINDING 1 — full-October borough recovery (average daily entries):")
    print(borough.sort_values("recovery_rate", ascending=False)[["borough", 2019, 2024, "recovery_rate"]].to_string(index=False, float_format=lambda x: f"{x:,.1f}"))

    weekly = load_weekly().merge(
        station_meta[["station_complex_id", "borough"]],
        on="station_complex_id", validate="many_to_one",
    )
    weekly_raw = weekly.groupby(["borough", "week", "year"], as_index=False).agg(
        entries=("entries", "sum"), observed_dates=("observed_dates", "max")
    )
    weekly_result = comparison(weekly_raw, ["borough", "week"])
    print("\nSENSITIVITY — four matched complete-week recovery rates:")
    print(weekly_result[["borough", "week", 2019, 2024, "recovery_rate"]].to_string(index=False, float_format=lambda x: f"{x:,.1f}"))
    ranges = weekly_result.groupby("borough").recovery_rate.agg(["min", "max", "median"])
    ranges["range"] = ranges["max"] - ranges["min"]
    print("\nSENSITIVITY — within-October borough ranges:")
    print(ranges.to_string(float_format=lambda x: f"{x:.1f}"))

    stations = comparison(monthly, ["station_complex_id"]).merge(station_meta, on="station_complex_id")
    eligible = stations[stations[2019].ge(MIN_BASELINE_DAILY)].sort_values("recovery_rate")
    print(f"\nFINDING 2 — full-October station extremes, baseline >= {MIN_BASELINE_DAILY:,} average daily entries:")
    print("Lowest recovery:")
    print(eligible.head(5)[["station_complex", "borough", 2019, 2024, "recovery_rate"]].to_string(index=False, float_format=lambda x: f"{x:,.1f}"))
    print("Highest recovery:")
    print(eligible.tail(5).sort_values("recovery_rate", ascending=False)[["station_complex", "borough", 2019, 2024, "recovery_rate"]].to_string(index=False, float_format=lambda x: f"{x:,.1f}"))

    hourly = load_hourly()
    hourly = hourly[hourly.station_complex_id.isin(common_ids)].copy()
    hourly["day_type"] = hourly.dow.astype(int).map(lambda d: "Weekend" if d in (0, 6) else "Weekday")
    day_type = comparison(hourly, ["day_type"])
    print("\nSUPPORTING — weekday vs weekend recovery (average station-hour entries):")
    print(day_type[["day_type", 2019, 2024, "recovery_rate"]].to_string(index=False, float_format=lambda x: f"{x:,.1f}"))

    hourly["peak"] = hourly.hour.astype(int).map(lambda h: "AM peak (7–9)" if 7 <= h <= 9 else ("PM peak (16–18)" if 16 <= h <= 18 else "Other"))
    peak = comparison(hourly[hourly.peak.ne("Other")], ["peak"])
    print("\nSUPPORTING — morning vs evening peak recovery:")
    print(peak[["peak", 2019, 2024, "recovery_rate"]].to_string(index=False, float_format=lambda x: f"{x:,.1f}"))


if __name__ == "__main__":
    main()

