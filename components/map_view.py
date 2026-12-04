from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

COLORSCALE = [[0, "#2166ac"], [0.5, "#f7f7f7"], [1, "#b35806"]]


def build_map(
    frame: pd.DataFrame,
    selected_id: str | None,
    size_reference: float | None = None,
) -> go.Figure:
    fig = go.Figure()
    if frame.empty:
        fig.add_annotation(text="No station data for this filter", x=.5, y=.5, showarrow=False)
        return fig
    scale_max = size_reference or frame["avg_daily_2024"].max()
    scale_max = max(float(scale_max), 1.0)
    size = np.sqrt(frame["avg_daily_2024"].clip(lower=0) / scale_max) * 24 + 5
    selected = frame["station_complex_id"].eq(str(selected_id))
    custom = np.stack([
        frame["station_complex_id"], frame["station_complex"], frame["borough"],
        frame["avg_daily_2019"], frame["avg_daily_2024"], frame["recovery_rate"],
    ], axis=-1)
    fig.add_trace(go.Scattergeo(
        lon=frame.longitude, lat=frame.latitude, mode="markers", customdata=custom,
        showlegend=False,
        marker=dict(
            size=size, sizemode="diameter", color=frame.recovery_rate,
            colorscale=COLORSCALE, cmin=50, cmid=100, cmax=150,
            colorbar=dict(
                title=dict(text="Recovery (%)", side="top", font=dict(size=12)),
                x=1.02, y=.48, len=.72, thickness=14,
                xpad=8, ypad=4,
                tickvals=[50, 75, 100, 125, 150],
                ticktext=["≤50", "75", "100", "125", "≥150"],
                tickfont=dict(size=11),
            ),
            line=dict(color=np.where(selected, "#111827", "#ffffff"), width=np.where(selected, 4, 0.7)),
            opacity=.88,
        ),
        hovertemplate=(
            "<b>%{customdata[1]}</b><br>%{customdata[2]}<br>"
            "2019 avg daily entries: %{customdata[3]:,.0f}<br>"
            "2024 avg daily entries: %{customdata[4]:,.0f}<br>"
            "Recovery: %{customdata[5]:.1f}%<extra>Click to select</extra>"
        ),
    ))
    borough_labels = frame.groupby("borough", as_index=False).agg(
        latitude=("latitude", "median"), longitude=("longitude", "median")
    )
    fig.add_trace(go.Scattergeo(
        lon=borough_labels.longitude,
        lat=borough_labels.latitude,
        text=borough_labels.borough.str.upper(),
        mode="text",
        textfont=dict(size=11, color="#34495e"),
        hoverinfo="skip",
        showlegend=False,
    ))
    fig.update_geos(
        projection_type="mercator", fitbounds="locations", visible=False,
        bgcolor="#f4f7fa", showland=True, landcolor="#eef2f6",
        showocean=True, oceancolor="#dbe9f2", showlakes=True, lakecolor="#dbe9f2",
    )
    fig.update_layout(
        title=None,
        margin=dict(l=8, r=82, t=16, b=8),
        paper_bgcolor="white", plot_bgcolor="white", uirevision="map",
        font=dict(size=12),
        hoverlabel=dict(bgcolor="white", font_size=13),
    )
    return fig

