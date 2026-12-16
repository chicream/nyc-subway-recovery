from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go


MIN_BASELINE_DAILY = 100


def distribution_statistics(frame: pd.DataFrame) -> pd.DataFrame:
    eligible = frame[
        frame["avg_daily_2019"].ge(MIN_BASELINE_DAILY)
        & np.isfinite(frame["recovery_rate"])
    ].copy()
    return (
        eligible.groupby("borough")["recovery_rate"]
        .agg(
            station_count="size",
            median="median",
            q1=lambda values: values.quantile(0.25),
            q3=lambda values: values.quantile(0.75),
        )
        .reset_index()
        .sort_values("median", ascending=True)
    )


def build_distribution(frame: pd.DataFrame, selected_id: str | None) -> go.Figure:
    fig = go.Figure()
    if frame.empty:
        fig.add_annotation(text="No station data for this filter", x=.5, y=.5, showarrow=False)
        return fig

    eligible = frame[
        frame["avg_daily_2019"].ge(MIN_BASELINE_DAILY)
        & np.isfinite(frame["recovery_rate"])
    ].copy()
    stats = distribution_statistics(eligible)
    order = stats.borough.tolist()
    counts = stats.set_index("borough").station_count.to_dict()
    labels = {borough: f"{borough} (n={counts[borough]})" for borough in order}
    eligible["borough_label"] = eligible.borough.map(labels)
    eligible["is_selected"] = eligible.station_complex_id.eq(str(selected_id))

    custom = np.stack(
        [
            eligible.station_complex_id,
            eligible.station_complex,
            eligible.borough,
            eligible.avg_daily_2019,
            eligible.avg_daily_2024,
        ],
        axis=-1,
    )
    fig.add_trace(
        go.Scatter(
            x=eligible.recovery_rate,
            y=eligible.borough_label,
            customdata=custom,
            mode="markers",
            name="Station complexes",
            showlegend=False,
            marker=dict(
                size=np.where(eligible.is_selected, 13, 7),
                color=np.where(eligible.is_selected, "#5b3c88", "#6f879d"),
                opacity=np.where(eligible.is_selected, 1.0, 0.42),
                line=dict(
                    color=np.where(eligible.is_selected, "#111827", "#ffffff"),
                    width=np.where(eligible.is_selected, 2.2, 0.5),
                ),
            ),
            hovertemplate=(
                "<b>%{customdata[1]}</b><br>%{customdata[2]}<br>"
                "Recovery: %{x:.1f}%<br>"
                "2019 avg daily entries: %{customdata[3]:,.0f}<br>"
                "2024 avg daily entries: %{customdata[4]:,.0f}"
                "<extra>Click to select</extra>"
            ),
        )
    )

    stat_labels = [labels[borough] for borough in stats.borough]
    fig.add_trace(
        go.Scatter(
            x=stats["median"],
            y=stat_labels,
            mode="markers",
            name="Median and IQR",
            marker=dict(size=11, symbol="diamond", color="#17212b"),
            error_x=dict(
                type="data",
                symmetric=False,
                array=(stats.q3 - stats["median"]).to_numpy(),
                arrayminus=(stats["median"] - stats.q1).to_numpy(),
                color="#17212b",
                thickness=3,
                width=7,
            ),
            customdata=np.stack([stats.station_count, stats.q1, stats.q3], axis=-1),
            hovertemplate=(
                "Median recovery: %{x:.1f}%<br>"
                "Station complexes: %{customdata[0]:.0f}<br>"
                "IQR: %{customdata[1]:.1f}%-%{customdata[2]:.1f}%"
                "<extra>Borough distribution</extra>"
            ),
        )
    )
    fig.add_vline(
        x=100,
        line_dash="dot",
        line_color="#374151",
        line_width=2,
        annotation_text="100% = 2019 baseline",
        annotation_position="top right",
    )
    fig.update_xaxes(
        title="October 2024 entries as a percentage of October 2019",
        range=[0, 220],
        fixedrange=True,
        ticksuffix="%",
    )
    fig.update_yaxes(
        categoryorder="array",
        categoryarray=[labels[borough] for borough in order],
        fixedrange=True,
    )
    fig.update_layout(
        title=None,
        margin=dict(l=126, r=28, t=34, b=88),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(size=11),
        legend=dict(
            orientation="h", x=1, xanchor="right", y=1.14, yanchor="top",
            font=dict(size=10),
        ),
        hoverlabel=dict(bgcolor="white", font_size=13),
        dragmode=False,
    )
    return fig
