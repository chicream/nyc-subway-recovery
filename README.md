# Rewriting the Rush Hour

An interactive spatiotemporal atlas of NYC subway ridership recovery. The project asks:

> How unevenly did subway ridership recover across station complexes, boroughs, weekdays, hours, and months, and how did the shape of rush hour change?

The system links a geographic overview, a weekday-by-hour heatmap, and a monthly station-versus-borough recovery profile. It is an analytical comparison rather than a ranking of busy stations.

![Station recovery overview](screenshots/overview-map.png)

![Times Square recovery heatmap](screenshots/times-square-heatmap.png)

![Times Square and Manhattan monthly comparison](screenshots/times-square-comparison.png)

## Analysis scope

The map and heatmap use the exactly matched Monday-Sunday weeks **October 7-13, 2019** and **October 7-13, 2024**. This controls weekday composition and keeps the interactive hourly cache small and offline-safe. Findings from those views describe only the matched week, not either full year.

The lower trend view uses calendar-month aggregates for all of 2019 and 2024. Each point compares a 2024 month with the same month in 2019. If those files are absent, the app falls back to the matched-week period cache and remains runnable.

## Data

Official New York State/MTA sources:

- [MTA Subway Hourly Ridership: 2017-2019](https://data.ny.gov/Transportation/MTA-Subway-Hourly-Ridership-2017-2019/t69i-h2me), Socrata ID `t69i-h2me`
- [MTA Subway Hourly Ridership: 2020-2024](https://data.ny.gov/Transportation/MTA-Subway-Hourly-Ridership-2020-2024/wujg-7c2s), Socrata ID `wujg-7c2s`

The preprocessing code:

- keeps only `transit_mode = "subway"`;
- sums `ridership` across payment methods and fare classes;
- does not add `transfers`, because transfers are already a subset of ridership;
- normalizes by observed service dates;
- matches only station complex IDs present in both periods;
- collapses multiple physical coordinates to one median display centroid per station complex so transfer complexes are never counted more than once.

The matched-week cache is queried directly from NY Open Data. The full-year monthly profile is generated from TransitLab's typed monthly Parquet mirror of the same MTA/NY Open Data values because equivalent grouped Socrata requests repeatedly timed out. The retrieval route and transformation are explicit in `preprocessing/download_monthly_trends_parquet.py`; TransitLab is a transport mirror, not a different ridership source.

The values estimate entries, not complete origin-destination trips. Internal transfers within a station complex are not new entries. Service changes, closures, holidays, weather, and events can affect comparisons, so the descriptive results do not establish causality.

## Metrics

For a matched station/weekday/hour cell:

```text
recovery_rate = average 2024 entries per observed date
                / average 2019 entries per observed date
                * 100
```

For the monthly profile, the denominator is the same calendar month in 2019. A value of `100%` means the 2019 baseline was reached. Missing or zero baselines remain missing.

## Interaction and accessibility

- Click a map circle or use the searchable station control to update both detail views.
- Filter the geographic overview by borough without changing the Citywide recovery reference.
- Switch the heatmap between recovery percentage and absolute 2024 entries.
- Hover to inspect 2019 values, 2024 values, and recovery together.
- Download the selected station's matched-week comparison as CSV.
- Export any chart as a high-resolution PNG from Plotly's mode bar.
- Sequential values use Cividis; recovery uses a blue-orange diverging scale centered on `100%`.
- Selected stations use a dark outline, and chart series also differ by marker shape or line style so color is not the only cue.

## Project structure

```text
app.py                                   Dash layout and linked callbacks
components/                              Map, heatmap, and monthly trend builders
preprocessing/download_data.py           Matched-week official API retrieval
preprocessing/download_monthly_trends.py Resumable week-chunked monthly retrieval
preprocessing/download_monthly_trends_parquet.py Fast monthly Parquet retrieval
preprocessing/canonicalize_processed.py  One-row-per-complex cache repair
preprocessing/aggregate_data.py          Schema, uniqueness, and coverage validation
preprocessing/calculate_recovery.py       Shared tested metric helpers
analysis/demo_findings.py                 Reproducible console findings
analysis/export_results.py                Report-ready CSV and Markdown evidence
analysis/export_screenshots.py            Reproducible static backup images
analysis/benchmark.py                     Three-scenario callback benchmark
data/processed/                           Compact committed application cache
results/                                  Generated evidence tables
tests/                                    Metric, data-integrity, and dashboard tests
screenshots/                              Offline backup figures
DEMO_SCRIPT.md                            277-word three-minute live-demo script
EVALUATION_AND_PERFORMANCE.md             Task evaluation, benchmark, feedback form
FINAL_SUBMISSION_CHECKLIST.md             Remaining report/package checks
```

## Setup

Python 3.11-3.13 is recommended. Python 3.14 also runs the project, but Dash currently emits internal deprecation warnings.

```bash
cd "/Users/chicream/PycharmProjects/mini project3/nyc-subway-recovery"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:8050/`. No token or internet connection is needed after preprocessing.

## Rebuild the data

Rebuild and validate the matched-week cache:

```bash
python -m preprocessing.download_data --month 10
python -m preprocessing.canonicalize_processed
python preprocessing/aggregate_data.py
```

Build the full-year monthly profile from the documented Parquet mirror. Monthly files are cached under the ignored `data/raw/` directory, so interrupted runs resume without repeating completed downloads.

```bash
python -m preprocessing.download_monthly_trends_parquet
```

`python -m preprocessing.download_monthly_trends` remains available as a direct Socrata alternative, but the historical API may time out even after requests are divided into week-sized blocks.

## Reproduce results and figures

```bash
python -m analysis.demo_findings
python -m analysis.export_results
python -m analysis.export_screenshots
python -m analysis.benchmark --iterations 100
python -m pytest -q
```

The numerical findings used in the report should be copied from `results/findings_summary.md` or its accompanying CSV files, not transcribed from visual estimates.

## Verified build

Verified on December 4, 2026 using Python 3.14.5 on macOS:

- `16 passed, 3 warnings in 0.63s`; the warnings come from Dash calling a Python 3.14 API scheduled for future deprecation.
- Flask test client returned HTTP `200` for the application root.
- All 423 matched station selections constructed a map, heatmap, and two-series monthly profile with zero failures.
- The processed cache is `3.03 MB` and covers 423 station complexes.
- Across 100 runs per scenario, median callback construction was `50.54 ms` citywide, `47.57 ms` with a Queens filter, and `50.25 ms` for absolute 2024 entries. All p95 values were below `53 ms`; the highest observed maximum was `92.74 ms`.
- Report evidence tables and all three backup figures were regenerated after the station-complex deduplication fix.
- `EVALUATION_AND_PERFORMANCE.md` records the five-task usability inspection, limitations, and an external feedback form; it does not claim unobserved participant feedback.

The browser click path still requires one manual check on the final presentation or submission machine.

## Known limitations

- Fine-grained station/weekday/hour findings use one matched week rather than the complete years.
- The map is an offline-safe longitude/latitude station plot rather than a street-level basemap.
- Station complexes are matched by MTA ID; a production study should audit historical complex reconfigurations in more detail.
- Event and service-change annotations are not yet joined to the ridership data.
- Static figures and callback construction are tested, but the final submission should include a manual browser interaction check on the target display.
