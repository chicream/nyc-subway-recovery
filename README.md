# Rewriting the Rush Hour

**Live project:** [chicream.github.io/nyc-subway-recovery](https://chicream.github.io/nyc-subway-recovery/)

The GitHub Pages companion reproduces the core linked views entirely in the browser for peer review. The full Python/Dash application in this repository remains the reproducible research implementation.

An interactive spatiotemporal atlas of NYC subway ridership recovery. The project asks:

> How unevenly did subway ridership recover across station complexes, boroughs, weekdays, hours, and months, and how did the shape of rush hour change?

The system is organized around three analytical questions: where recovery was weakest and most uneven, whether each station's result was stable across October, and when a selected station diverged from its borough. It links a borough distribution, compact geography, weekday-by-hour heatmap, four-week borough view, recovery–stability matrix, sortable station table, and monthly station-versus-borough profile.

![Station recovery distribution by borough](screenshots/borough-distribution.png)

![Station recovery overview](screenshots/overview-map.png)

![Times Square recovery heatmap](screenshots/times-square-heatmap.png)

![Times Square and Manhattan monthly comparison](screenshots/times-square-comparison.png)

![Week-to-week borough variability](screenshots/weekly-variability.png)

## Analysis scope

The map, distribution, and heatmap use **all 31 days of October 2019** and **all 31 days of October 2024**. Hourly values are normalized by the number of observed matching weekdays, so weekday-hour cells remain comparable even when a weekday occurs four times in one month and five times in the other. These findings describe October, not either full year.

The variability view uses four complete, non-overlapping seven-day windows: October 1–7, 8–14, 15–21, and 22–28. October 1 has the same weekday in 2019 and 2024, so each paired window has identical weekday composition. This shows whether the borough ordering is stable and how much estimates move within the month. October 29–31 remain in the full-month results but are omitted from the weekly view to avoid unequal partial weeks.

The recovery–stability matrix uses the full-month recovery percentage on the horizontal axis and each station's maximum-minus-minimum recovery across those four matched weeks on a logarithmic vertical axis. Point size represents 2019 average daily entries. This separates persistently low recovery from volatile cases without allowing a small-baseline station or a single extreme week to dominate the interpretation. The exact-value table exposes the same recovery, weekly range, and baseline-volume fields for sorting and filtering.

The monthly trend view uses calendar-month aggregates for all of 2019 and 2024. Each point compares a 2024 month with the same month in 2019. If those files are absent, the app falls back to the October period cache and remains runnable.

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

The October cache and full-year monthly profile are generated from TransitLab's typed monthly Parquet mirror of the same MTA/NY Open Data values because equivalent grouped Socrata requests repeatedly timed out. The retrieval and transformation are explicit in `preprocessing/build_full_month_from_parquet.py` and `preprocessing/download_monthly_trends_parquet.py`; TransitLab is a transport mirror, not a different ridership source.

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

- Click a station dot, map circle, stability-matrix point, table row, or use the searchable station control. Search suggestions show station, borough, and recovery together before selection.
- Switch the spatial overview among Small, Medium, and Large fixed marker sizes. Medium is the default; fixed sizes preserve recovery color without letting high-volume Manhattan complexes hide nearby stations.
- Sort and filter exact station values by full-October recovery, four-week range, and 2019 baseline volume.
- Filter the geographic overview by borough without changing the Citywide recovery reference.
- Switch the heatmap between recovery percentage and absolute 2024 entries.
- Hover to inspect 2019 values, 2024 values, and recovery together.
- Download the selected station's full-October comparison as CSV.
- Export any chart as a high-resolution PNG from Plotly's mode bar.
- Sequential values use Cividis; recovery uses a blue-orange diverging scale centered on `100%`.
- Selected stations use a dark outline, and chart series also differ by marker shape or line style so color is not the only cue.

## Project structure

```text
app.py                                   Dash layout and linked callbacks
components/                              Distribution, map, heatmap, variability, stability, and monthly trend builders
preprocessing/build_full_month_from_parquet.py Full-October cache builder
preprocessing/download_data.py           Legacy matched-week official API retrieval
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

Rebuild and validate the full-October cache from the locally cached official-data mirror:

```bash
python -m preprocessing.build_full_month_from_parquet --month 10
python -m preprocessing.aggregate_data --data-dir data/processed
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

Reverified on December 17, 2026 using Python 3.14.5 on macOS:

- `29 passed, 4 warnings`; the warnings are Dash/Python deprecation notices rather than test failures.
- Flask test client returned HTTP `200` for the application root.
- The full-October cache covers 424 matched station complexes and 31 observed dates in each year.
- The sensitivity cache covers four complete matched seven-day windows; borough recovery varies by 5.0–6.8 percentage points within October.
- The station stability matrix and exact-value table cover 423 complexes above the minimum baseline threshold; the median four-week range is 9.4 percentage points.
- Automated regressions confirm that station changes update the heatmap and trend, the heatmap metric toggle changes both values and legend, and all three fixed map-marker presets preserve the same stations.
- The station-distribution view reports borough station counts, medians, and interquartile ranges; it excludes one station complex with fewer than 100 average daily baseline entries to prevent an unstable percentage.
- Report evidence tables and all three backup figures were regenerated after the station-complex deduplication fix.
- `EVALUATION_AND_PERFORMANCE.md` records the five-task usability inspection, limitations, and an external feedback form; it does not claim unobserved participant feedback.

The static GitHub Pages and Python/Dash browser paths were manually checked at desktop and narrow widths. Search suggestions, linked station selection, all three map-marker presets, map reset, and chart overflow behaved as intended.

## Known limitations

- Fine-grained station/weekday/hour findings use one complete October rather than the complete years.
- The map is an offline-safe longitude/latitude station plot rather than a street-level basemap.
- Station complexes are matched by MTA ID; a production study should audit historical complex reconfigurations in more detail.
- Event and service-change annotations are not yet joined to the ridership data.
- Static figures and callback construction are tested, but the final submission should include a manual browser interaction check on the target display.
