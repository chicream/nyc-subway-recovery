"""Recovery-versus-stability view for station-complex diagnosis."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go


COLORS = {
    "Bronx": "#b35806",
    "Brooklyn": "#2166ac",
    "Manhattan": "#5b3c88",
    "Queens": "#168aad",
}


def build_stability_matrix(frame: pd.DataFrame, selected_id: str | None) -> go.Figure:
    """Plot full-month recovery against four-week variability."""
    eligible = frame[
        frame.avg_daily_2019.ge(100)
        & frame.week_count.eq(4)
        & frame.week_range.gt(0)
    ].copy()
    median_range = float(eligible.week_range.median())
    max_volume = float(eligible.avg_daily_2019.max())
    size = 7 + 13 * np.sqrt(eligible.avg_daily_2019 / max_volume)

    figure = go.Figure()
    for borough in sorted(eligible.borough.unique()):
        subset = eligible[eligible.borough.eq(borough)]
        subset_size = size.loc[subset.index]
        figure.add_trace(go.Scatter(
            x=subset.recovery_rate,
            y=subset.week_range,
            mode="markers",
            name=borough,
            customdata=np.column_stack([
                subset.station_complex_id,
                subset.station_complex,
                subset.avg_daily_2019,
                subset.week_min,
                subset.week_max,
            ]),
            marker={
                "size": subset_size,
                "color": COLORS[borough],
                "opacity": .62,
                "line": {"color": "white", "width": .6},
            },
            hovertemplate=(
                "<b>%{customdata[1]}</b><br>"
                + borough
                + "<br>Full-October recovery: %{x:.1f}%<br>"
                "Four-week range: %{y:.1f} points<br>"
                "Weekly minimum–maximum: %{customdata[3]:.1f}%–%{customdata[4]:.1f}%<br>"
                "2019 avg daily entries: %{customdata[2]:,.0f}"
                "<extra>Click to select</extra>"
            ),
        ))

    selected = eligible[eligible.station_complex_id.eq(str(selected_id))]
    if not selected.empty:
        row = selected.iloc[0]
        figure.add_trace(go.Scatter(
            x=[row.recovery_rate],
            y=[row.week_range],
            mode="markers",
            name="Selected station",
            showlegend=False,
            customdata=[[row.station_complex_id]],
            marker={
                "size": 19,
                "color": "rgba(255,255,255,.1)",
                "line": {"color": "#17212b", "width": 3},
            },
            hoverinfo="skip",
        ))

    figure.update_layout(
        template="plotly_white",
        margin={"l": 68, "r": 24, "t": 72, "b": 68},
        font={"family": "Inter, Arial, sans-serif", "color": "#253b59"},
        xaxis={
            "title": "Full-October recovery (% of 2019)",
            "range": [35, 220],
            "ticksuffix": "%",
        },
        yaxis={
            "title": "Four-week recovery range (percentage points, log scale)",
            "type": "log",
            "range": [np.log10(.8), np.log10(650)],
            "tickvals": [1, 2, 5, 10, 20, 50, 100, 500],
            "ticktext": ["1", "2", "5", "10", "20", "50", "100", "500"],
        },
        legend={"orientation": "h", "x": 0, "y": 1.16},
        hovermode="closest",
        shapes=[
            {"type": "line", "x0": 100, "x1": 100, "y0": 0, "y1": 1, "yref": "paper", "line": {"color": "#374151", "dash": "dot"}},
            {"type": "line", "x0": 0, "x1": 1, "xref": "paper", "y0": median_range, "y1": median_range, "line": {"color": "#8b98a5", "dash": "dash"}},
        ],
        annotations=[
            {"x": 100, "y": 1.03, "yref": "paper", "text": "100% baseline", "showarrow": False, "xanchor": "left"},
            {"x": 1, "xref": "paper", "y": median_range, "text": f"median variability {median_range:.1f} pp", "showarrow": False, "xanchor": "right", "yshift": 12},
        ],
    )
    return figure

