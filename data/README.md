# Processed data

The core CSV files are compact server-side aggregates of official MTA hourly ridership data.

- `hourly_*.csv`: station complex × weekday × hour; fare/payment rows already summed.
- `monthly_*.csv`: one row per station complex with metadata and full-October totals.
- `weekly_*.csv`: station complex × four complete seven-day windows (October 1–7, 8–14, 15–21, and 22–28) for matched-week sensitivity analysis.
- `monthly_trend_*.csv`: optional station-by-month totals and observed-date counts for all calendar months in 2019 and 2024.

Rebuild from the repository root:

```bash
python -m preprocessing.build_full_month_from_parquet --month 10
python -m preprocessing.aggregate_data --data-dir data/processed
python -m preprocessing.download_monthly_trends_parquet
```

The legacy matched-week downloader uses the official Socrata API and system `curl`, avoiding a common macOS Python CA-certificate issue without disabling TLS verification. The current full-October cache and full-year trend use TransitLab's monthly Parquet mirror of the MTA values because grouped historical Socrata requests were not consistently responsive.

Station complexes can contain several physical coordinates. The preprocessing pipeline takes their median latitude/longitude as a display centroid and retains only one copy of the already aggregated complex total. `aggregate_data.py` rejects duplicate station-complex rows.

