import numpy as np
import pandas as pd

from preprocessing.calculate_recovery import (
    WEEKDAY_ORDER, add_weekday_name, aggregate_fare_rows,
    collapse_station_complex_rows, normalized_average, recovery_rate,
)


def test_recovery_rate_constructed_example():
    result = recovery_rate(pd.Series([80.0, 120.0]), pd.Series([100.0, 100.0]))
    assert result.tolist() == [80.0, 120.0]


def test_normalizes_by_observed_dates():
    result = normalized_average(pd.Series([700.0, 800.0]), pd.Series([7, 8]))
    assert result.tolist() == [100.0, 100.0]


def test_fare_rows_sum_ridership_without_transfers():
    rows = pd.DataFrame({"station": ["A", "A"], "ridership": [10, 20], "transfers": [3, 4]})
    result = aggregate_fare_rows(rows, ["station"])
    assert result.loc[0, "ridership"] == 30
    assert "transfers" not in result.columns


def test_zero_and_missing_baseline_are_missing():
    result = recovery_rate(pd.Series([10.0, 10.0, np.nan]), pd.Series([0.0, np.nan, 10.0]))
    assert result.isna().all()


def test_weekday_and_hour_ordering():
    rows = pd.DataFrame({"dow": [0, 3, 1], "hour": [23, 5, 0]})
    result = add_weekday_name(rows).sort_values(["weekday", "hour"])
    assert list(result.weekday.astype(str)) == ["Monday", "Wednesday", "Sunday"]
    assert list(result.hour) == [0, 5, 23]
    assert list(result.weekday.cat.categories) == WEEKDAY_ORDER


def test_station_complex_metadata_collapses_without_repeating_totals():
    rows = pd.DataFrame({
        "station_complex_id": ["611", "611"],
        "station_complex": ["Times Square", "Times Square"],
        "borough": ["Manhattan", "Manhattan"],
        "latitude": [40.75, 40.77],
        "longitude": [-73.99, -73.97],
        "entries": [7000, 7000],
        "observed_dates": [7, 7],
        "month": [10, 10],
    })
    result = collapse_station_complex_rows(rows)
    assert len(result) == 1
    assert result.loc[0, "entries"] == 7000
    assert np.isclose(result.loc[0, "latitude"], 40.76)
    assert np.isclose(result.loc[0, "longitude"], -73.98)


def test_station_complex_metadata_rejects_conflicting_totals():
    rows = pd.DataFrame({
        "station_complex_id": ["611", "611"],
        "station_complex": ["Times Square", "Times Square"],
        "borough": ["Manhattan", "Manhattan"],
        "latitude": [40.75, 40.77],
        "longitude": [-73.99, -73.97],
        "entries": [7000, 7100],
        "observed_dates": [7, 7],
        "month": [10, 10],
    })
    with np.testing.assert_raises(ValueError):
        collapse_station_complex_rows(rows)

