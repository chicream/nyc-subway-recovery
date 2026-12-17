import numpy as np
import pandas as pd

from app import (
    DEFAULT_STATION, HOURLY, STATIONS, STATION_OPTIONS, STATION_STABILITY, WEEKLY,
    WEEKLY_COMPARE, citywide_recovery, map_comparison, station_table_rows,
    update_views,
)
from components.map_view import build_map
from components.stability_view import build_stability_matrix
from components.trend_view import build_trend
from components.variability_view import build_weekly_variability


def test_citywide_recovery_is_invariant_to_borough_filter():
    all_map_data = map_comparison("10")
    expected = citywide_recovery(all_map_data)
    all_result = update_views("all", "recovery", DEFAULT_STATION)
    assert all_result[6] == f"{expected:.1f}%"
    for borough in all_map_data["borough"].unique():
        filtered_result = update_views(borough, "recovery", DEFAULT_STATION)
        assert filtered_result[6] == all_result[6]


def comparison_figure():
    station = pd.DataFrame({
        "month": [10],
        "avg_daily_2019": [1_000.0],
        "avg_daily_2024": [800.0],
        "recovery_rate": [80.0],
    })
    borough = pd.DataFrame({"month": [10], 2019: [100_000.0], 2024: [70_000.0], "recovery_rate": [70.0]})
    return build_trend(station, borough, "Selected station", "Queens total")


def test_comparison_uses_a_100_percent_reference_line():
    figure = comparison_figure()
    horizontal_shapes = [shape for shape in figure.layout.shapes if shape.y0 == 100 and shape.y1 == 100]
    assert horizontal_shapes


def test_comparison_2024_values_equal_recovery_rates():
    figure = comparison_figure()
    assert figure.data[0].y[0] == 80.0
    assert figure.data[1].y[0] == 70.0


def test_comparison_hover_data_preserves_absolute_entries():
    figure = comparison_figure()
    assert np.asarray(figure.data[0].customdata).reshape(-1).tolist() == [1_000.0, 800.0]
    assert np.asarray(figure.data[1].customdata).reshape(-1).tolist() == [100_000.0, 70_000.0]
    assert "2019 avg daily entries" in figure.data[0].hovertemplate
    assert "2024 avg daily entries" in figure.data[0].hovertemplate
    assert "2019 avg daily entries" in figure.data[1].hovertemplate
    assert "2024 avg daily entries" in figure.data[1].hovertemplate


def test_map_marker_scale_stays_fixed_when_filtering():
    all_data = map_comparison("10")
    fixed_max = all_data.avg_daily_2024.max()
    station_id = all_data.sort_values("avg_daily_2024", ascending=False).iloc[10].station_complex_id
    station_borough = all_data.set_index("station_complex_id").loc[station_id, "borough"]
    full_figure = build_map(all_data, station_id, fixed_max)
    filtered = all_data[all_data.borough.eq(station_borough)]
    filtered_figure = build_map(filtered, station_id, fixed_max)
    full_ids = list(np.asarray(full_figure.data[0].customdata)[:, 0])
    filtered_ids = list(np.asarray(filtered_figure.data[0].customdata)[:, 0])
    full_size = full_figure.data[0].marker.size[full_ids.index(station_id)]
    filtered_size = filtered_figure.data[0].marker.size[filtered_ids.index(station_id)]
    assert full_size == filtered_size


def test_map_point_size_presets_are_fixed_and_keep_selected_ring():
    data = map_comparison("10")
    expected = {"small": (5, 14), "medium": (7, 17), "large": (9, 20)}
    for preset, (base_size, selected_size) in expected.items():
        figure = build_map(
            data, DEFAULT_STATION, data.avg_daily_2024.max(), preset
        )
        sizes = np.asarray(figure.data[0].marker.size, dtype=float)
        assert np.all(sizes == base_size)
        assert figure.data[0].marker.opacity < 0.7
        assert len(figure.data) == 2
        assert figure.data[1].marker.size == selected_size
        assert figure.data[1].marker.line.width == 3


def test_station_search_labels_include_context_before_selection():
    assert STATION_OPTIONS
    assert all(" — " in option["label"] for option in STATION_OPTIONS)
    assert all("% recovery" in option["label"] for option in STATION_OPTIONS)
    assert all(option["search"] for option in STATION_OPTIONS)


def test_map_point_size_control_changes_only_marker_scale():
    small = update_views("all", "recovery", DEFAULT_STATION, "small")[1]
    large = update_views("all", "recovery", DEFAULT_STATION, "large")[1]
    assert list(small.data[0].lon) == list(large.data[0].lon)
    assert np.max(small.data[0].marker.size) < np.max(large.data[0].marker.size)


def test_heatmap_view_is_locked_to_full_week_and_24_hours():
    heatmap = update_views("all", "recovery", DEFAULT_STATION)[2]
    assert heatmap.layout.dragmode is False
    assert heatmap.layout.xaxis.fixedrange is True
    assert list(heatmap.layout.xaxis.range) == [-0.5, 23.5]
    assert heatmap.layout.yaxis.fixedrange is True
    assert heatmap.layout.yaxis.autorange == "reversed"


def test_full_october_cache_contains_multiple_observations_per_weekday():
    assert HOURLY.observed_dates.max() >= 4
    assert HOURLY.observed_dates.sum() > len(HOURLY)


def test_weekly_cache_contains_four_matched_complete_windows():
    assert set(WEEKLY.week.astype(int)) == {1, 2, 3, 4}
    assert set(WEEKLY.year.astype(int)) == {2019, 2024}
    assert WEEKLY.observed_dates.max() == 7
    assert len(WEEKLY_COMPARE) == 16


def test_weekly_variability_view_shows_four_borough_series_and_baseline():
    figure = build_weekly_variability(WEEKLY_COMPARE)
    assert len(figure.data) == 4
    assert all(len(trace.x) == 4 for trace in figure.data)
    assert all(np.ptp(np.asarray(trace.y, dtype=float)) > 0 for trace in figure.data)
    assert any(shape.y0 == 100 and shape.y1 == 100 for shape in figure.layout.shapes)


def test_station_stability_matrix_uses_four_weeks_and_selected_ring():
    eligible = STATION_STABILITY[
        STATION_STABILITY.avg_daily_2019.ge(100)
        & STATION_STABILITY.week_count.eq(4)
    ]
    assert len(eligible) == 423
    assert (eligible.week_range > 0).all()
    figure = build_stability_matrix(eligible, DEFAULT_STATION)
    assert figure.layout.yaxis.type == "log"
    assert any(shape.x0 == 100 and shape.x1 == 100 for shape in figure.layout.shapes)
    assert figure.data[-1].marker.line.width == 3


def test_station_evidence_table_is_exact_and_borough_filterable():
    all_rows = station_table_rows()
    queens = station_table_rows("Queens")
    assert len(all_rows) == 423
    assert queens and all(row["borough"] == "Queens" for row in queens)
    assert [row["recovery"] for row in all_rows] == sorted(
        row["recovery"] for row in all_rows
    )
    assert {"station_id", "station", "borough", "recovery", "weekly_range", "baseline_volume"} <= set(all_rows[0])


def test_linked_callback_returns_stability_and_table_views():
    result = update_views("Queens", "recovery", DEFAULT_STATION)
    stability, table_rows = result[8], result[9]
    assert stability.data
    assert table_rows and all(row["borough"] == "Queens" for row in table_rows)


def test_station_selection_changes_all_detail_views():
    alternate_id = STATIONS.loc[
        STATIONS.station_complex_id.ne(DEFAULT_STATION), "station_complex_id"
    ].iloc[0]
    default = update_views("all", "recovery", DEFAULT_STATION)
    alternate = update_views("all", "recovery", alternate_id)
    assert default[4] != alternate[4]
    assert not np.array_equal(default[2].data[0].z, alternate[2].data[0].z)
    assert not np.array_equal(default[3].data[0].y, alternate[3].data[0].y)


def test_heatmap_metric_switch_changes_values_and_legend():
    recovery = update_views("all", "recovery", DEFAULT_STATION)[2]
    absolute = update_views("all", "absolute", DEFAULT_STATION)[2]
    assert not np.array_equal(recovery.data[0].z, absolute.data[0].z)
    assert "Recovery" in recovery.data[0].colorbar.title.text
    assert "Avg hourly entries" in absolute.data[0].colorbar.title.text
    assert "100 baseline" in list(recovery.data[0].colorbar.ticktext)


def test_distribution_reports_counts_and_spread():
    distribution = update_views("all", "recovery", DEFAULT_STATION)[0]
    station_trace, summary_trace = distribution.data
    assert len(station_trace.x) >= 400
    assert len(summary_trace.x) == 4
    assert all("n=" in str(label) for label in station_trace.y)
    assert all(value >= 0 for value in summary_trace.error_x.array)
    assert all(value >= 0 for value in summary_trace.error_x.arrayminus)


def test_map_initial_view_fits_station_extent_with_small_padding():
    map_figure = update_views("all", "recovery", DEFAULT_STATION)[1]
    station_trace = map_figure.data[0]
    longitude_range = map_figure.layout.geo.lonaxis.range
    latitude_range = map_figure.layout.geo.lataxis.range

    assert longitude_range[0] < min(station_trace.lon)
    assert longitude_range[1] > max(station_trace.lon)
    assert latitude_range[0] < min(station_trace.lat)
    assert latitude_range[1] > max(station_trace.lat)
    assert longitude_range[1] - longitude_range[0] < .35
    assert latitude_range[1] - latitude_range[0] < .38
    assert map_figure.layout.dragmode == "pan"
