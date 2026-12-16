from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go


COLORS = {
    "Bronx": "#b35806",
    "Brooklyn": "#2166ac",
    "Manhattan": "#5b3c88",
    "Queens": "#168aad",
}
WEEK_LABELS = {
    1: "Oct 1–7",
    2: "Oct 8–14",
    3: "Oct 15–21",
    4: "Oct 22–28",
}


def build_weekly_variability(frame: pd.DataFrame) -> go.Figure:
    """Show borough recovery across four matched complete October weeks."""
    fig = go.Figure()
    for borough in sorted(frame.borough.unique()):
        subset = frame.loc[frame.borough.eq(borough)].sort_values("week")
        fig.add_trace(go.Scatter(
            x=[WEEK_LABELS[int(week)] for week in subset.week],
            y=subset.recovery_rate,
            customdata=subset[["avg_daily_2019", "avg_daily_2024"]],
            name=borough,
            mode="lines+markers",
            line=dict(color=COLORS.get(borough, "#526170"), width=2.5),
            marker=dict(size=9),
            hovertemplate=(
                "%{x}<br>Recovery: %{y:.1f}%<br>"
                "2019 avg daily entries: %{customdata[0]:,.0f}<br>"
                "2024 avg daily entries: %{customdata[1]:,.0f}"
                f"<extra>{borough}</extra>"
            ),
        ))
    fig.add_hline(
        y=100, line_dash="dot", line_color="#374151", line_width=2,
        annotation_text="100% = 2019 baseline", annotation_position="bottom right",
    )
    fig.update_xaxes(title="Matched seven-day window", fixedrange=True, automargin=True)
    fig.update_yaxes(title="Recovery (%)", rangemode="tozero", fixedrange=True, automargin=True)
    fig.update_layout(
        title=None,
        margin=dict(l=70, r=28, t=54, b=58),
        paper_bgcolor="white", plot_bgcolor="white",
        legend=dict(
            orientation="h", x=0, xanchor="left", y=1.16, yanchor="top",
            font=dict(size=11), itemsizing="constant",
        ),
        font=dict(size=12), hovermode="x unified",
        hoverlabel=dict(bgcolor="white", font_size=13),
    )
    return fig
