from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from preprocessing.calculate_recovery import WEEKDAY_ORDER


def build_heatmap(frame: pd.DataFrame, station_name: str, mode: str) -> go.Figure:
    if frame.empty:
        fig = go.Figure()
        fig.add_annotation(text="No hourly comparison is available", x=.5, y=.5, showarrow=False)
        return fig
    value = "recovery_rate" if mode == "recovery" else "avg_hourly_2024"
    pivot = frame.pivot(index="weekday", columns="hour", values=value).reindex(index=WEEKDAY_ORDER, columns=range(24))
    baseline = frame.pivot(index="weekday", columns="hour", values="avg_hourly_2019").reindex(index=WEEKDAY_ORDER, columns=range(24))
    current = frame.pivot(index="weekday", columns="hour", values="avg_hourly_2024").reindex(index=WEEKDAY_ORDER, columns=range(24))
    recovery = frame.pivot(index="weekday", columns="hour", values="recovery_rate").reindex(index=WEEKDAY_ORDER, columns=range(24))
    customdata = np.dstack([baseline.to_numpy(), current.to_numpy(), recovery.to_numpy()])
    if mode == "recovery":
        colorscale = [[0, "#2166ac"], [.5, "#f7f7f7"], [1, "#b35806"]]
        colorbar = "Recovery (%)"
        kwargs = dict(zmin=40, zmid=100, zmax=160)
        template = (
            "%{y}, %{x}:00<br>Recovery: %{z:.1f}%<br>"
            "2019 avg entries: %{customdata[0]:,.0f}<br>"
            "2024 avg entries: %{customdata[1]:,.0f}<extra></extra>"
        )
    else:
        colorscale = "Cividis"
        colorbar = "Avg hourly entries"
        kwargs = dict(zmin=0)
        template = (
            "%{y}, %{x}:00<br>2024 avg entries: %{z:,.0f}<br>"
            "2019 avg entries: %{customdata[0]:,.0f}<br>"
            "Recovery: %{customdata[2]:.1f}%<extra></extra>"
        )
    fig = go.Figure(go.Heatmap(
        z=pivot.to_numpy(), x=list(range(24)), y=WEEKDAY_ORDER,
        customdata=customdata, colorscale=colorscale,
        colorbar=dict(
            title=dict(text=colorbar, side="top", font=dict(size=11)),
            tickformat=".0f", thickness=13, len=.82, tickfont=dict(size=10),
            tickvals=[40, 70, 100, 130, 160] if mode == "recovery" else None,
            ticktext=["≤40", "70", "100 baseline", "130", "≥160"] if mode == "recovery" else None,
        ),
        hovertemplate=template, hoverongaps=False, **kwargs,
    ))
    fig.update_yaxes(
        autorange="reversed", fixedrange=True, automargin=True,
        tickfont=dict(size=10),
    )
    fig.update_xaxes(
        dtick=2, title="Hour of day", range=[-.5, 23.5],
        fixedrange=True, automargin=True, tickfont=dict(size=10),
        title_standoff=12,
    )
    fig.update_layout(
        title=None,
        margin=dict(l=82, r=76, t=24, b=72),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(size=11),
        dragmode=False,
        hoverlabel=dict(bgcolor="white", font_size=13),
    )
    return fig

