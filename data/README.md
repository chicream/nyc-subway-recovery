# Processed data

The core CSV files are compact server-side aggregates of official MTA hourly ridership data.

- `hourly_*.csv`: station complex × weekday × hour; fare/payment rows already summed.
- `monthly_*.csv`: one row per station complex with metadata and matched-week totals (the historical filename is retained for code compatibility).
- `monthly_trend_*.csv`: optional station-by-month totals and observed-date counts for all calendar months in 2019 and 2024.

Rebuild from the repository root:

```bash
python preprocessing/download_data.py --month 10
python preprocessing/aggregate_data.py
python -m preprocessing.download_monthly_trends_parquet
```

The matched-week downloader uses the official Socrata API and system `curl`, avoiding a common macOS Python CA-certificate issue without disabling TLS verification. The full-year trend downloader uses TransitLab's monthly Parquet mirror of the MTA values because grouped historical Socrata requests were not consistently responsive.

Station complexes can contain several physical coordinates. The preprocessing pipeline takes their median latitude/longitude as a display centroid and retains only one copy of the already aggregated complex total. `aggregate_data.py` rejects duplicate station-complex rows.

