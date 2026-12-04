"""Pure metric functions shared by preprocessing, analysis, and tests."""

from __future__ import annotations

import numpy as np
import pandas as pd

WEEKDAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SOCRATA_DOW_TO_NAME = {
    1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday",
    5: "Friday", 6: "Saturday", 0: "Sunday",
}


def normalized_average(entries: pd.Series, observed_dates: pd.Series) -> pd.Series:
    """Return entries per observed date, preserving missing/zero denominators."""
    numerator = pd.to_numeric(entries, errors="coerce")
    denominator = pd.to_numeric(observed_dates, errors="coerce")
    return numerator.div(denominator.where(denominator > 0))


def recovery_rate(current: pd.Series, baseline: pd.Series, minimum_baseline: float = 0) -> pd.Series:
    """Return current / baseline * 100; invalid or too-small baselines become NaN."""
    current_num = pd.to_numeric(current, errors="coerce")
    baseline_num = pd.to_numeric(baseline, errors="coerce")
    valid = baseline_num.notna() & current_num.notna() & (baseline_num > minimum_baseline)
    return pd.Series(np.where(valid, current_num / baseline_num * 100, np.nan), index=current.index)


def aggregate_fare_rows(frame: pd.DataFrame, group_columns: list[str]) -> pd.DataFrame:
    """Sum ridership across fare/payment rows; transfers are intentionally ignored."""
    return frame.groupby(group_columns, as_index=False, dropna=False)["ridership"].sum()


def add_weekday_name(frame: pd.DataFrame, source: str = "dow") -> pd.DataFrame:
    result = frame.copy()
    result["weekday"] = result[source].astype(int).map(SOCRATA_DOW_TO_NAME)
    result["weekday"] = pd.Categorical(result["weekday"], WEEKDAY_ORDER, ordered=True)
    return result


def collapse_station_complex_rows(frame: pd.DataFrame) -> pd.DataFrame:
    """Return exactly one period row per station complex.

    MTA station complexes can contain multiple physical stations and therefore
    multiple latitude/longitude pairs. Period totals are already aggregated at
    the complex level, so repeating the total for every coordinate would
    double-count transfer complexes. The median coordinate provides a stable
    display centroid while preserving one copy of the complex total.
    """
    required = {
        "station_complex_id", "station_complex", "borough", "latitude",
        "longitude", "entries", "observed_dates", "month",
    }
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Cannot collapse station rows; missing {sorted(missing)}")

    work = frame.copy()
    work["station_complex_id"] = work["station_complex_id"].astype(str)
    for column in ("latitude", "longitude", "entries", "observed_dates", "month"):
        work[column] = pd.to_numeric(work[column], errors="coerce")

    inconsistent = work.groupby("station_complex_id")["entries"].nunique(dropna=False)
    if inconsistent.gt(1).any():
        ids = inconsistent[inconsistent.gt(1)].index.tolist()[:10]
        raise ValueError(f"Conflicting period totals for station complexes: {ids}")

    collapsed = work.groupby("station_complex_id", as_index=False).agg(
        station_complex=("station_complex", "first"),
        borough=("borough", "first"),
        latitude=("latitude", "median"),
        longitude=("longitude", "median"),
        entries=("entries", "first"),
        observed_dates=("observed_dates", "max"),
        month=("month", "first"),
    )
    return collapsed

