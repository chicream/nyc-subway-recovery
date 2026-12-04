from pathlib import Path

import pandas as pd


DATA = Path(__file__).resolve().parents[1] / "data" / "processed"


def test_period_cache_has_one_row_per_station_complex():
    for year in (2019, 2024):
        frame = pd.read_csv(
            DATA / f"monthly_{year}.csv", dtype={"station_complex_id": str}
        )
        assert not frame.station_complex_id.duplicated().any()


def test_hourly_cache_has_unique_station_weekday_hour_cells():
    for year in (2019, 2024):
        frame = pd.read_csv(
            DATA / f"hourly_{year}.csv", dtype={"station_complex_id": str}
        )
        assert not frame.duplicated(["station_complex_id", "dow", "hour"]).any()
        assert set(frame.dow.astype(int)) == set(range(7))
        assert set(frame.hour.astype(int)) == set(range(24))


def test_monthly_trend_cache_covers_all_months_without_duplicate_cells():
    for year in (2019, 2024):
        frame = pd.read_csv(
            DATA / f"monthly_trend_{year}.csv", dtype={"station_complex_id": str}
        )
        assert not frame.duplicated(["station_complex_id", "month"]).any()
        assert set(frame.month.astype(int)) == set(range(1, 13))
        assert (frame.observed_dates > 0).all()
