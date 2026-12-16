"""Create reproducible static backup figures from the current processed data."""

from __future__ import annotations

import os
from pathlib import Path

MPL_CACHE = Path(__file__).resolve().parents[1] / "work" / "matplotlib"
MPL_CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CACHE))
os.environ.setdefault("MPLBACKEND", "Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from app import (
    DEFAULT_STATION,
    MONTHLY,
    MONTHLY_COMPARE,
    MONTHLY_TREND,
    STATIONS,
    WEEKLY_COMPARE,
    hourly_comparison,
    map_comparison,
)
from components.distribution_view import build_distribution, distribution_statistics
from components.heatmap_view import build_heatmap
from components.map_view import build_map
from components.trend_view import build_trend
from components.variability_view import COLORS, WEEK_LABELS, build_weekly_variability
from preprocessing.calculate_recovery import normalized_average, recovery_rate


RECOVERY_CMAP = LinearSegmentedColormap.from_list(
    "recovery", ["#2166ac", "#f7f7f7", "#b35806"]
)


def export_with_matplotlib(
    output: Path,
    map_data,
    selected_hourly,
    station_name: str,
    station_trend,
    reference,
    reference_name: str,
    weekly_comparison,
) -> None:
    """Browser-free fallback matching the dashboard's visual encodings."""
    plt.rcParams.update({
        "font.size": 12,
        "axes.titlesize": 17,
        "axes.labelsize": 13,
        "figure.facecolor": "white",
        "axes.facecolor": "#f4f7fa",
    })

    figure, axis = plt.subplots(figsize=(10.5, 6.75))
    # Reserve a balanced landscape frame for the geographic plot and its
    # colorbar. With constrained_layout plus an equal geographic aspect,
    # Matplotlib pushed the map to the far right and left a large blank area.
    figure.subplots_adjust(left=.10, right=.84, bottom=.12, top=.89)
    scatter = axis.scatter(
        map_data.longitude,
        map_data.latitude,
        s=18,
        c=map_data.recovery_rate,
        cmap=RECOVERY_CMAP,
        norm=TwoSlopeNorm(vmin=50, vcenter=100, vmax=125),
        alpha=.55,
        edgecolors="white",
        linewidths=.25,
    )
    selected = map_data[map_data.station_complex_id.eq(DEFAULT_STATION)]
    if not selected.empty:
        axis.scatter(
            selected.longitude,
            selected.latitude,
            s=110,
            facecolors="none",
            edgecolors="#111827",
            linewidths=2.5,
        )
    axis.set_title("Station-complex recovery overview", loc="left", fontweight="bold")
    axis.set_xlabel("Longitude")
    axis.set_ylabel("Latitude")
    axis.set_aspect(1 / np.cos(np.deg2rad(40.72)))
    axis.set_anchor("W")
    axis.grid(color="white", linewidth=.8)
    colorbar = figure.colorbar(scatter, ax=axis, pad=.025, fraction=.045)
    colorbar.set_label("Recovery rate (%)\n100 = 2019 baseline")
    # Center the map-plus-legend group inside the exported landscape canvas.
    # This keeps the report figure visually centered without distorting NYC's
    # geographic aspect ratio.
    axis.set_position([.27, .12, .38, .77])
    colorbar.ax.set_position([.68, .12, .025, .77])
    figure.savefig(output / "overview-map.png", dpi=160)
    plt.close(figure)

    stats = distribution_statistics(map_data)
    eligible = map_data[map_data.avg_daily_2019.ge(100)].copy()
    order = stats.borough.tolist()
    figure, axis = plt.subplots(figsize=(10.5, 6.4), constrained_layout=True)
    for position, borough in enumerate(order):
        values = eligible.loc[eligible.borough.eq(borough), "recovery_rate"].sort_values()
        offsets = np.linspace(-.23, .23, len(values))
        axis.scatter(values, position + offsets, s=24, color="#6f879d", alpha=.45, edgecolors="white", linewidths=.4)
        row = stats.loc[stats.borough.eq(borough)].iloc[0]
        axis.plot([row.q1, row.q3], [position, position], color="#17212b", linewidth=4)
        axis.scatter([row["median"]], [position], marker="D", s=72, color="#17212b", zorder=3)
    axis.axvline(100, color="#374151", linestyle=":", linewidth=1.8)
    axis.text(101.5, len(order) - .4, "100% = 2019 baseline", color="#374151", fontsize=10)
    axis.set_yticks(
        range(len(order)),
        labels=[f"{row.borough} (n={int(row.station_count)})" for row in stats.itertuples()],
    )
    axis.set_xlim(0, 220)
    axis.set_xlabel("October 2024 entries as a percentage of October 2019")
    axis.set_title("Station recovery distribution by borough", loc="left", fontweight="bold")
    axis.grid(axis="x", color="#d8dee5", linewidth=.8)
    figure.savefig(output / "borough-distribution.png", dpi=160)
    plt.close(figure)

    weekday_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    heat = selected_hourly.pivot(index="weekday", columns="hour", values="recovery_rate").reindex(index=weekday_order, columns=range(24))
    figure, axis = plt.subplots(figsize=(10.5, 6), constrained_layout=True)
    image = axis.imshow(
        heat.to_numpy(), aspect="auto", cmap=RECOVERY_CMAP,
        norm=TwoSlopeNorm(vmin=40, vcenter=100, vmax=160),
    )
    axis.set_title(f"Weekday × hour — {station_name}", loc="left", fontweight="bold")
    axis.set_xlabel("Hour of day")
    axis.set_xticks(range(0, 24, 2), labels=range(0, 24, 2))
    axis.set_yticks(range(7), labels=weekday_order)
    colorbar = figure.colorbar(image, ax=axis, pad=.02)
    colorbar.set_label("Recovery rate (%)")
    figure.savefig(output / "times-square-heatmap.png", dpi=160)
    plt.close(figure)

    station = station_trend.merge(
        reference[["month", "recovery_rate"]], on="month", suffixes=("_station", "_reference")
    ).sort_values("month")
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    figure, axis = plt.subplots(figsize=(10.5, 6), constrained_layout=True)
    axis.plot(
        station.month, station.recovery_rate_station,
        color="#5b3c88", marker="o", linewidth=2.8, label=station_name,
    )
    axis.plot(
        station.month, station.recovery_rate_reference,
        color="#168aad", marker="s", linestyle="--", linewidth=2.8, label=reference_name,
    )
    axis.axhline(100, color="#374151", linestyle=":", linewidth=1.8, label="2019 same-month baseline")
    axis.set_title("Monthly recovery profile: station vs. borough", loc="left", fontweight="bold")
    axis.set_xlabel("Month")
    axis.set_ylabel("Recovery (% of 2019 same-month average)")
    axis.set_xticks(range(1, 13), labels=month_labels)
    axis.set_ylim(bottom=0)
    axis.legend(frameon=False, ncols=3, loc="upper center", bbox_to_anchor=(.5, 1.13))
    axis.grid(axis="y", color="#d8dee5", linewidth=.8)
    figure.savefig(output / "times-square-comparison.png", dpi=160)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(10.5, 5.6), constrained_layout=True)
    for borough in sorted(weekly_comparison.borough.unique()):
        subset = weekly_comparison.loc[
            weekly_comparison.borough.eq(borough)
        ].sort_values("week")
        axis.plot(
            subset.week, subset.recovery_rate,
            color=COLORS[borough], marker="o", linewidth=2.8,
            markersize=7, label=borough,
        )
    axis.axhline(100, color="#374151", linestyle=":", linewidth=1.8)
    axis.text(4.02, 98.5, "100% = 2019 baseline", ha="right", va="top", fontsize=10)
    axis.set_title("Week-to-week recovery variability by borough", loc="left", fontweight="bold")
    axis.set_xlabel("Matched complete seven-day window")
    axis.set_ylabel("Recovery (%)")
    axis.set_xticks(range(1, 5), labels=[WEEK_LABELS[index] for index in range(1, 5)])
    axis.set_ylim(0, 105)
    axis.legend(frameon=False, ncols=4, loc="upper center", bbox_to_anchor=(.5, 1.14))
    axis.grid(axis="y", color="#d8dee5", linewidth=.8)
    figure.savefig(output / "weekly-variability.png", dpi=160)
    plt.close(figure)


def main() -> None:
    output = Path(__file__).resolve().parents[1] / "screenshots"
    output.mkdir(exist_ok=True)
    meta = STATIONS.set_index("station_complex_id").loc[DEFAULT_STATION]
    map_data = map_comparison("10")
    map_figure = build_map(map_data, DEFAULT_STATION, map_data.avg_daily_2024.max())
    distribution_figure = build_distribution(map_data, DEFAULT_STATION)
    hourly = hourly_comparison("10")
    heat = build_heatmap(
        hourly[hourly.station_complex_id.eq(DEFAULT_STATION)],
        meta.station_complex,
        "recovery",
    )
    station_trend = MONTHLY_COMPARE[
        MONTHLY_COMPARE.station_complex_id.eq(DEFAULT_STATION)
    ].sort_values("month")
    reference_ids = set(
        STATIONS.loc[STATIONS.borough.eq(meta.borough), "station_complex_id"]
    )
    reference_raw = MONTHLY_TREND[
        MONTHLY_TREND.station_complex_id.isin(reference_ids)
    ].groupby(["year", "month"], as_index=False).agg(
        entries=("entries", "sum"), observed_dates=("observed_dates", "max")
    )
    reference_raw["avg_daily"] = normalized_average(
        reference_raw.entries, reference_raw.observed_dates
    )
    reference = reference_raw.pivot(
        index="month", columns="year", values="avg_daily"
    ).reset_index()
    reference.columns.name = None
    reference["recovery_rate"] = recovery_rate(reference[2024], reference[2019])
    trend = build_trend(
        station_trend, reference, meta.station_complex, f"{meta.borough} total"
    )
    variability = build_weekly_variability(WEEKLY_COMPARE)

    if os.environ.get("NYC_RECOVERY_USE_KALEIDO") == "1":
        map_figure.write_image(output / "overview-map.png", width=1680, height=1080, scale=1)
        distribution_figure.write_image(output / "borough-distribution.png", width=1680, height=1024, scale=1)
        heat.write_image(output / "times-square-heatmap.png", width=1680, height=960, scale=1)
        trend.write_image(output / "times-square-comparison.png", width=1680, height=960, scale=1)
        variability.write_image(output / "weekly-variability.png", width=1680, height=896, scale=1)
        renderer = "Plotly/Kaleido"
    else:
        selected_hourly = hourly[hourly.station_complex_id.eq(DEFAULT_STATION)]
        export_with_matplotlib(
            output,
            map_data,
            selected_hourly,
            meta.station_complex,
            station_trend,
            reference,
            f"{meta.borough} total",
            WEEKLY_COMPARE,
        )
        renderer = "Matplotlib fallback"
    print(f"Wrote five screenshots to {output} using {renderer}")


if __name__ == "__main__":
    main()
