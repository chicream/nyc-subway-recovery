from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

COLORSCALE = [[0, "#2166ac"], [0.5, "#f7f7f7"], [1, "#b35806"]]
POINT_SIZES = {
    "small": (5, 14),
    "medium": (7, 17),
    "large": (9, 20),
}


def _padded_range(values: pd.Series, minimum_padding: float) -> list[float]:
    """Fit the initial map to the displayed stations without crowding the edge."""
    finite = values[np.isfinite(values)]
    lower = float(finite.min())
    upper = float(finite.max())
    padding = max((upper - lower) * 0.055, minimum_padding)
    return [lower - padding, upper + padding]


def build_map(
    frame: pd.DataFrame,
    selected_id: str | None,
    size_reference: float | None = None,
    point_size: str = "medium",
) -> go.Figure:
    fig = go.Figure()
    if frame.empty:
        fig.add_annotation(text="No station data for this filter", x=.5, y=.5, showarrow=False)
        return fig
    selected = frame["station_complex_id"].eq(str(selected_id))
    base_size, selected_size = POINT_SIZES.get(point_size, POINT_SIZES["medium"])
    custom = np.stack([
        frame["station_complex_id"], frame["station_complex"], frame["borough"],
        frame["avg_daily_2019"], frame["avg_daily_2024"], frame["recovery_rate"],
    ], axis=-1)
    hovertemplate = (
        "<b>%{customdata[1]}</b><br>%{customdata[2]}<br>"
        "2019 avg daily entries: %{customdata[3]:,.0f}<br>"
        "2024 avg daily entries: %{customdata[4]:,.0f}<br>"
        "Recovery: %{customdata[5]:.1f}%<extra>Click to select</extra>"
    )
    fig.add_trace(go.Scattergeo(
        lon=frame.longitude, lat=frame.latitude, mode="markers", customdata=custom,
        showlegend=False,
        marker=dict(
            size=np.full(len(frame), float(base_size)),
            sizemode="diameter", color=frame.recovery_rate,
            colorscale=COLORSCALE, cmin=50, cmid=100, cmax=125,
            colorbar=dict(
                title=dict(text="Recovery (%)", side="top", font=dict(size=12)),
                x=1.02, y=.48, len=.72, thickness=14,
                xpad=8, ypad=4,
                tickvals=[50, 75, 100, 125],
                ticktext=["≤50", "75", "100 baseline", "≥125"],
                tickfont=dict(size=11),
            ),
            line=dict(color="#ffffff", width=.25),
            opacity=.58,
        ),
        hovertemplate=hovertemplate,
    ))
    if selected.any():
        selected_frame = frame.loc[selected]
        selected_custom = custom[selected.to_numpy()]
        fig.add_trace(go.Scattergeo(
            lon=selected_frame.longitude,
            lat=selected_frame.latitude,
            mode="markers",
            customdata=selected_custom,
            showlegend=False,
            marker=dict(
                size=selected_size, sizemode="diameter",
                color=selected_frame.recovery_rate,
                colorscale=COLORSCALE, cmin=50, cmid=100, cmax=125,
                showscale=False, opacity=1,
                line=dict(color="#111827", width=3),
            ),
            hovertemplate=hovertemplate,
        ))
    latitude_range = _padded_range(frame["latitude"], minimum_padding=.012)
    longitude_range = _padded_range(frame["longitude"], minimum_padding=.016)
    fig.update_geos(
        projection_type="mercator", visible=False,
        lataxis_range=latitude_range, lonaxis_range=longitude_range,
        bgcolor="#f4f7fa", showland=True, landcolor="#eef2f6",
        showocean=True, oceancolor="#dbe9f2", showlakes=True, lakecolor="#dbe9f2",
    )
    fig.update_layout(
        title=None,
        margin=dict(l=8, r=88, t=12, b=18),
        paper_bgcolor="white", plot_bgcolor="white", uirevision="map",
        dragmode="pan",
        font=dict(size=12),
        hoverlabel=dict(bgcolor="white", font_size=13),
    )
    return fig

