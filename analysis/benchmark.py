"""Measure local callback construction time for reproducible performance notes."""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import time
from pathlib import Path

import numpy as np

from app import DEFAULT_STATION, STATIONS, update_views


def _measure(iterations: int, borough: str, metric: str) -> dict[str, float | int]:
    station_ids = STATIONS.station_complex_id.tolist()
    samples: list[float] = []
    for index in range(iterations):
        station_id = station_ids[index % len(station_ids)]
        started = time.perf_counter()
        result = update_views(borough, metric, station_id)
        elapsed_ms = (time.perf_counter() - started) * 1000
        assert len(result) == 8
        samples.append(elapsed_ms)
    return {
        "iterations": iterations,
        "median_ms": round(statistics.median(samples), 2),
        "p95_ms": round(float(np.percentile(samples, 95)), 2),
        "max_ms": round(max(samples), 2),
    }


def benchmark(iterations: int) -> dict[str, object]:
    processed = Path("data/processed")
    return {
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "station_complexes": int(len(STATIONS)),
        "processed_cache_mb": round(
            sum(path.stat().st_size for path in processed.glob("*.*")) / 1_000_000,
            2,
        ),
        "scenarios": {
            "citywide_recovery": _measure(iterations, "all", "recovery"),
            "queens_recovery": _measure(iterations, "Queens", "recovery"),
            "citywide_2024_entries": _measure(iterations, "all", "absolute"),
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--output", type=Path, default=Path("results/performance.json"))
    args = parser.parse_args()
    result = benchmark(args.iterations)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
