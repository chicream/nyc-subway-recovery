"""Download the legacy matched-week aggregate from official NY Open Data.

Default demo period: October 7–13, 2019 versus October 7–13, 2024 (both Monday
through Sunday). For the current full-month dashboard cache, use
``preprocessing.build_full_month_from_parquet``. Socrata sums ridership
across fare/payment rows. Transfers are not added because they are included in
ridership already.
"""
from __future__ import annotations
import argparse, calendar, csv, json, subprocess, time, urllib.parse
from datetime import date
from pathlib import Path

import pandas as pd

from preprocessing.calculate_recovery import collapse_station_complex_rows

API = "https://data.ny.gov/resource/{dataset}.json"
DATASETS = {2019: "t69i-h2me", 2024: "wujg-7c2s"}
PAGE_SIZE = 50_000


def fetch_pages(dataset: str, select: str, where: str, group: str, order: str) -> list[dict]:
    rows, offset = [], 0
    while True:
        params = {"$select": select, "$where": where, "$group": group, "$order": order, "$limit": PAGE_SIZE, "$offset": offset}
        url = API.format(dataset=dataset) + "?" + urllib.parse.urlencode(params)
        for attempt in range(5):
            try:
                result = subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location", url], check=True, capture_output=True, text=True, timeout=300)
                page = json.loads(result.stdout)
                break
            except Exception as exc:
                if attempt == 4:
                    if isinstance(exc, subprocess.CalledProcessError):
                        print(exc.stderr, flush=True)
                    raise
                time.sleep(2 ** attempt)
        rows.extend(page)
        print(f"  fetched {len(rows):,} rows", flush=True)
        if len(page) < PAGE_SIZE:
            return rows
        offset += PAGE_SIZE


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise RuntimeError(f"No rows returned for {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def download_year(year: int, month: int, output: Path) -> None:
    dataset = DATASETS[year]
    print(f"Downloading {calendar.month_name[month]} 7–13, {year} station × weekday × hour", flush=True)
    hourly = []
    for day in range(7, 14):
        where = ('transit_mode="subway" AND ' f'transit_timestamp between "{year}-{month:02d}-{day:02d}T00:00:00" and "{year}-{month:02d}-{day:02d}T23:59:59"')
        day_rows = fetch_pages(dataset,
            "station_complex_id,date_extract_hh(transit_timestamp) AS hour,sum(ridership) AS entries",
            where, "station_complex_id,hour", "station_complex_id,hour")
        # Convert Python Monday=0 to the MTA/Socrata convention Sunday=0.
        dow = (date(year, month, day).weekday() + 1) % 7
        for row in day_rows:
            row.update(dow=dow, observed_dates=1, month=month)
        hourly.extend(day_rows)
    write_csv(output / f"hourly_{year}.csv", hourly)

    print(f"Downloading {calendar.month_name[month]} 7–13, {year} station metadata and totals", flush=True)
    station_fields = "station_complex_id,station_complex,borough,latitude,longitude"
    metadata_where = ('transit_mode="subway" AND ' f'transit_timestamp between "{year}-{month:02d}-07T00:00:00" and "{year}-{month:02d}-13T23:59:59"')
    metadata = fetch_pages(dataset, station_fields, metadata_where, station_fields, "station_complex_id")
    totals = {}
    for row in hourly:
        totals[row["station_complex_id"]] = totals.get(row["station_complex_id"], 0.0) + float(row["entries"])
    monthly = []
    for row in metadata:
        station_id = row["station_complex_id"]
        if station_id in totals:
            row.update(entries=totals[station_id], observed_dates=7, month=month)
            monthly.append(row)
    # A complex can have several station coordinates. Collapse them to one
    # display centroid before writing so its period total is never duplicated.
    collapsed = collapse_station_complex_rows(pd.DataFrame(monthly))
    write_csv(output / f"monthly_{year}.csv", collapsed.to_dict("records"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("data/processed"))
    parser.add_argument("--month", type=int, default=10, choices=range(1, 13))
    parser.add_argument("--years", nargs="+", type=int, default=[2019, 2024], choices=DATASETS)
    args = parser.parse_args()
    for year in args.years: download_year(year, args.month, args.output)


if __name__ == "__main__": main()
