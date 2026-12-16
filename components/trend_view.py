from __future__ import annotations
import calendar
import numpy as np
import pandas as pd
import plotly.graph_objects as go


def build_trend(station: pd.DataFrame, reference: pd.DataFrame, station_name: str, reference_name: str) -> go.Figure:
    """Compare monthly recovery against the same month of 2019."""
    station_columns = [
        "month", "avg_daily_2019", "avg_daily_2024", "recovery_rate"
    ]
    reference_columns = ["month", 2019, 2024, "recovery_rate"]
    combined = station[station_columns].merge(
        reference[reference_columns],
        on="month",
        how="inner",
        suffixes=("_station", "_reference"),
        validate="one_to_one",
    ).sort_values("month")
    months = [calendar.month_abbr[int(month)] for month in combined.month]
    fig = go.Figure()
    station_custom = np.column_stack([
        combined.avg_daily_2019, combined.avg_daily_2024
    ])
    reference_custom = np.column_stack([combined[2019], combined[2024]])
    fig.add_trace(go.Scatter(
        x=months, y=combined.recovery_rate_station,
        customdata=station_custom,
        name="Selected station", mode="lines+markers",
        line=dict(color="#5b3c88", width=3), marker=dict(size=8, symbol="circle"),
        hovertemplate=(
            "%{x}<br>Recovery: %{y:.1f}%<br>"
            "2019 avg daily entries: %{customdata[0]:,.0f}<br>"
            "2024 avg daily entries: %{customdata[1]:,.0f}<extra>Selected station</extra>"
        ),
    ))
    fig.add_trace(go.Scatter(
        x=months, y=combined.recovery_rate_reference,
        customdata=reference_custom,
        name="Borough total",
        mode="lines+markers",
        line=dict(color="#168aad", width=3, dash="dash"), marker=dict(size=8, symbol="square"),
        hovertemplate=(
            "%{x}<br>Recovery: %{y:.1f}%<br>"
            "2019 avg daily entries: %{customdata[0]:,.0f}<br>"
            f"2024 avg daily entries: %{{customdata[1]:,.0f}}<extra>{reference_name}</extra>"
        ),
    ))
    fig.add_hline(y=100, line_dash="dot", line_color="#374151", line_width=2, annotation_text="100% = 2019 same-month baseline", annotation_position="bottom right")
    fig.update_yaxes(
        title="Recovery (%)", rangemode="tozero", automargin=True,
        tickfont=dict(size=10), title_standoff=10,
    )
    fig.update_xaxes(
        title="Month",
        categoryorder="array",
        categoryarray=list(calendar.month_abbr)[1:],
        automargin=True, tickfont=dict(size=10), title_standoff=12,
    )
    fig.update_layout(
        title=None,
        margin=dict(l=72, r=30, t=62, b=76), paper_bgcolor="white", plot_bgcolor="white",
        legend=dict(
            orientation="h", x=1, xanchor="right", y=1.18, yanchor="top",
            font=dict(size=10), itemsizing="constant",
            bgcolor="rgba(255,255,255,.88)", bordercolor="#d7dee6", borderwidth=1,
        ),
        font=dict(size=12), hovermode="x unified",
        hoverlabel=dict(bgcolor="white", font_size=13),
    )
    return fig

