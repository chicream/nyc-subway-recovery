import numpy as np
import pandas as pd

from app import DEFAULT_STATION, citywide_recovery, map_comparison, update_views
from components.map_view import build_map
from components.trend_view import build_trend


def test_citywide_recovery_is_invariant_to_borough_filter():
    all_map_data = map_comparison("10")
    expected = citywide_recovery(all_map_data)
    all_result = update_views("all", "recovery", DEFAULT_STATION)
    assert all_result[5] == f"{expected:.1f}%"
    for borough in all_map_data["borough"].unique():
        filtered_result = update_views(borough, "recovery", DEFAULT_STATION)
        assert filtered_result[5] == all_result[5]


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


def test_heatmap_view_is_locked_to_full_week_and_24_hours():
    heatmap = update_views("all", "recovery", DEFAULT_STATION)[1]
    assert heatmap.layout.dragmode is False
    assert heatmap.layout.xaxis.fixedrange is True
    assert list(heatmap.layout.xaxis.range) == [-0.5, 23.5]
    assert heatmap.layout.yaxis.fixedrange is True
    assert heatmap.layout.yaxis.autorange == "reversed"
