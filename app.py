from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from dash import Dash, Input, Output, State, callback, ctx, dash_table, dcc, html, no_update

from components.distribution_view import build_distribution, distribution_statistics
from components.heatmap_view import build_heatmap
from components.map_view import build_map
from components.stability_view import build_stability_matrix
from components.trend_view import build_trend
from components.variability_view import build_weekly_variability
from preprocessing.calculate_recovery import add_weekday_name, normalized_average, recovery_rate

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "processed"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    hourly_parts, period_parts, trend_parts, weekly_parts = [], [], [], []
    for year in (2019, 2024):
        hourly = pd.read_csv(DATA / f"hourly_{year}.csv", dtype={"station_complex_id": str})
        period = pd.read_csv(DATA / f"monthly_{year}.csv", dtype={"station_complex_id": str})
        trend_path = DATA / f"monthly_trend_{year}.csv"
        trend = pd.read_csv(trend_path, dtype={"station_complex_id": str}) if trend_path.exists() else period.copy()
        weekly = pd.read_csv(DATA / f"weekly_{year}.csv", dtype={"station_complex_id": str})
        for frame in (hourly, period, trend, weekly):
            frame["year"] = year
            for col in ("entries", "observed_dates", "latitude", "longitude"):
                if col in frame:
                    frame[col] = pd.to_numeric(frame[col], errors="coerce")
        hourly_parts.append(hourly)
        period_parts.append(period)
        trend_parts.append(trend)
        weekly_parts.append(weekly)
    return (
        pd.concat(hourly_parts, ignore_index=True),
        pd.concat(period_parts, ignore_index=True),
        pd.concat(trend_parts, ignore_index=True),
        pd.concat(weekly_parts, ignore_index=True),
    )


HOURLY, MONTHLY, MONTHLY_TREND, WEEKLY = load_data()
COMMON_IDS = set(MONTHLY.loc[MONTHLY.year.eq(2019), "station_complex_id"]) & set(MONTHLY.loc[MONTHLY.year.eq(2024), "station_complex_id"])
HOURLY = HOURLY[HOURLY.station_complex_id.isin(COMMON_IDS)].copy()
MONTHLY = MONTHLY[MONTHLY.station_complex_id.isin(COMMON_IDS)].copy()
MONTHLY_TREND = MONTHLY_TREND[MONTHLY_TREND.station_complex_id.isin(COMMON_IDS)].copy()
WEEKLY = WEEKLY[WEEKLY.station_complex_id.isin(COMMON_IDS)].copy()
DEFAULT_STATION = "611" if "611" in COMMON_IDS else sorted(COMMON_IDS)[0]
BOROUGHS = sorted(MONTHLY.borough.dropna().unique())
PERIOD = "10"
GRAPH_CONFIG = {
    "displaylogo": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2},
}
MAP_CONFIG = {
    **GRAPH_CONFIG,
    "scrollZoom": True,
    "displayModeBar": True,
}
HEATMAP_CONFIG = {
    "displaylogo": False,
    "scrollZoom": False,
    "doubleClick": False,
    "modeBarButtonsToRemove": [
        "zoom2d", "pan2d", "zoomIn2d", "zoomOut2d",
        "autoScale2d", "resetScale2d", "lasso2d", "select2d",
    ],
    "toImageButtonOptions": {"format": "png", "scale": 2},
}


def period_months(period: str) -> list[int]:
    return [10]


def hourly_comparison(period: str) -> pd.DataFrame:
    subset = HOURLY[HOURLY.month.astype(int).isin(period_months(period))]
    keys = ["station_complex_id", "year", "dow", "hour"]
    grouped = subset.groupby(keys, as_index=False).agg(
        entries=("entries", "sum"), observed_dates=("observed_dates", "sum")
    )
    grouped["avg_hourly"] = normalized_average(grouped.entries, grouped.observed_dates)
    wide = grouped.pivot(index=["station_complex_id", "dow", "hour"], columns="year", values="avg_hourly").reset_index()
    wide.columns.name = None
    wide = wide.rename(columns={2019: "avg_hourly_2019", 2024: "avg_hourly_2024"})
    wide["recovery_rate"] = recovery_rate(wide.avg_hourly_2024, wide.avg_hourly_2019)
    return add_weekday_name(wide)


def monthly_comparison() -> pd.DataFrame:
    frame = MONTHLY_TREND.copy()
    frame["avg_daily"] = normalized_average(frame.entries, frame.observed_dates)
    keys = ["station_complex_id", "month"]
    wide = frame.pivot_table(index=keys, columns="year", values="avg_daily").reset_index()
    wide.columns.name = None
    wide = wide.rename(columns={2019: "avg_daily_2019", 2024: "avg_daily_2024"})
    wide["recovery_rate"] = recovery_rate(wide.avg_daily_2024, wide.avg_daily_2019)
    return wide


MONTHLY_COMPARE = monthly_comparison()
STATIONS = MONTHLY.sort_values("year").drop_duplicates("station_complex_id", keep="last")[[
    "station_complex_id", "station_complex", "borough", "latitude", "longitude"
]]


def weekly_comparison() -> pd.DataFrame:
    """Aggregate four complete matched weeks by borough and compare years."""
    frame = WEEKLY.merge(
        STATIONS[["station_complex_id", "borough"]],
        on="station_complex_id", how="left", validate="many_to_one",
    )
    grouped = frame.groupby(["borough", "year", "week"], as_index=False).agg(
        entries=("entries", "sum"), observed_dates=("observed_dates", "max")
    )
    grouped["avg_daily"] = normalized_average(grouped.entries, grouped.observed_dates)
    wide = grouped.pivot(
        index=["borough", "week"], columns="year", values="avg_daily"
    ).reset_index()
    wide.columns.name = None
    wide = wide.rename(columns={2019: "avg_daily_2019", 2024: "avg_daily_2024"})
    wide["recovery_rate"] = recovery_rate(
        wide.avg_daily_2024, wide.avg_daily_2019
    )
    return wide


WEEKLY_COMPARE = weekly_comparison()


def station_weekly_comparison() -> pd.DataFrame:
    """Compare the four matched weeks for every station complex."""
    grouped = WEEKLY.groupby(
        ["station_complex_id", "year", "week"], as_index=False
    ).agg(entries=("entries", "sum"), observed_dates=("observed_dates", "sum"))
    grouped["avg_daily"] = normalized_average(
        grouped.entries, grouped.observed_dates
    )
    wide = grouped.pivot(
        index=["station_complex_id", "week"],
        columns="year",
        values="avg_daily",
    ).reset_index()
    wide.columns.name = None
    wide["recovery_rate"] = recovery_rate(wide[2024], wide[2019])
    return wide


STATION_WEEKLY_COMPARE = station_weekly_comparison()


def station_stability() -> pd.DataFrame:
    """Join full-month recovery with station-level weekly variability."""
    weekly = STATION_WEEKLY_COMPARE.groupby("station_complex_id").recovery_rate.agg(
        week_count="count", week_min="min", week_max="max", week_mean="mean"
    ).reset_index()
    weekly["week_range"] = weekly.week_max - weekly.week_min
    return map_comparison(PERIOD).merge(
        weekly, on="station_complex_id", how="left", validate="one_to_one"
    )


def station_table_rows(borough: str = "all") -> list[dict]:
    """Return exact station values for native table sorting and filtering."""
    rows = STATION_STABILITY[
        STATION_STABILITY.avg_daily_2019.ge(100)
        & STATION_STABILITY.week_count.eq(4)
    ]
    if borough != "all":
        rows = rows[rows.borough.eq(borough)]
    rows = rows.sort_values(["recovery_rate", "avg_daily_2019"])
    return [
        {
            "station_id": str(row.station_complex_id),
            "station": row.station_complex,
            "borough": row.borough,
            "recovery": round(float(row.recovery_rate), 1),
            "weekly_range": round(float(row.week_range), 1),
            "baseline_volume": round(float(row.avg_daily_2019)),
        }
        for row in rows.itertuples()
    ]
def map_comparison(period: str) -> pd.DataFrame:
    months = period_months(period)
    subset = MONTHLY[MONTHLY.month.astype(int).isin(months)]
    grouped = subset.groupby(["station_complex_id", "year"], as_index=False).agg(entries=("entries", "sum"), observed_dates=("observed_dates", "sum"))
    grouped["avg_daily"] = normalized_average(grouped.entries, grouped.observed_dates)
    wide = grouped.pivot(index="station_complex_id", columns="year", values="avg_daily").reset_index()
    wide.columns.name = None
    wide = wide.rename(columns={2019: "avg_daily_2019", 2024: "avg_daily_2024"})
    wide["recovery_rate"] = recovery_rate(wide.avg_daily_2024, wide.avg_daily_2019)
    return STATIONS.merge(wide, on="station_complex_id", how="inner")


STATION_STABILITY = station_stability()
STATION_OPTIONS = [
    {
        "label": (
            f"{row.station_complex} — {row.borough} · "
            f"{row.recovery_rate:.1f}% recovery"
        ),
        "value": row.station_complex_id,
        "search": f"{row.station_complex} {row.borough}",
    }
    for row in STATION_STABILITY.sort_values(
        ["station_complex", "borough"]
    ).itertuples()
]


def citywide_recovery(map_data: pd.DataFrame) -> float:
    """Compute the stable citywide reference before any borough filtering."""
    city_2019 = map_data["avg_daily_2019"].sum()
    city_2024 = map_data["avg_daily_2024"].sum()
    return city_2024 / city_2019 * 100 if city_2019 > 0 else np.nan


def summary_findings() -> dict[str, float | str]:
    borough_raw = MONTHLY.groupby(["borough", "year"], as_index=False).agg(
        entries=("entries", "sum"), observed_dates=("observed_dates", "max")
    )
    borough_raw["average"] = normalized_average(
        borough_raw.entries, borough_raw.observed_dates
    )
    borough = borough_raw.pivot(
        index="borough", columns="year", values="average"
    )
    borough["recovery_rate"] = recovery_rate(borough[2024], borough[2019])

    hourly = HOURLY.copy()
    hourly["day_type"] = hourly.dow.astype(int).map(
        lambda day: "Weekend" if day in (0, 6) else "Weekday"
    )
    day_raw = hourly.groupby(["day_type", "year"], as_index=False).agg(
        entries=("entries", "sum"), observed_dates=("observed_dates", "sum")
    )
    day_raw["average"] = normalized_average(day_raw.entries, day_raw.observed_dates)
    day_type = day_raw.pivot(
        index="day_type", columns="year", values="average"
    )
    day_type["recovery_rate"] = recovery_rate(day_type[2024], day_type[2019])
    station_distribution = distribution_statistics(map_comparison(PERIOD)).set_index("borough")
    highest = str(borough.recovery_rate.idxmax())
    lowest = str(borough.recovery_rate.idxmin())
    return {
        "highest_borough": highest,
        "highest_borough_rate": float(borough.recovery_rate.max()),
        "highest_borough_n": int(station_distribution.loc[highest, "station_count"]),
        "highest_borough_median": float(station_distribution.loc[highest, "median"]),
        "highest_borough_q1": float(station_distribution.loc[highest, "q1"]),
        "highest_borough_q3": float(station_distribution.loc[highest, "q3"]),
        "lowest_borough": lowest,
        "lowest_borough_rate": float(borough.recovery_rate.min()),
        "lowest_borough_n": int(station_distribution.loc[lowest, "station_count"]),
        "lowest_borough_median": float(station_distribution.loc[lowest, "median"]),
        "lowest_borough_q1": float(station_distribution.loc[lowest, "q1"]),
        "lowest_borough_q3": float(station_distribution.loc[lowest, "q3"]),
        "weekend_rate": float(day_type.loc["Weekend", "recovery_rate"]),
        "weekday_rate": float(day_type.loc["Weekday", "recovery_rate"]),
    }


SUMMARY = summary_findings()


app = Dash(__name__, title="Rewriting the Rush Hour")
server = app.server
app.layout = html.Div([
    html.Header([
        html.P("NYC SUBWAY RIDERSHIP RECOVERY", className="eyebrow"),
        html.H1("Rewriting the Rush Hour"),
        html.P("A linked spatial and temporal comparison of the full month of October in 2019 and 2024.", className="dek"),
    ]),
    html.Section([
        html.Article([html.Span("Question 1"), html.H3("Where was recovery weakest and most uneven?"), html.P("Compare borough aggregates with the full station distribution and spatial context.")]),
        html.Article([html.Span("Question 2"), html.H3("Was the pattern stable across October?"), html.P("Separate persistent under-recovery from stations driven by one volatile week.")]),
        html.Article([html.Span("Question 3"), html.H3("When did a station diverge from its borough?"), html.P("Follow one station across weekday, hour, and same-month comparisons.")]),
    ], className="question-grid"),
    html.Div([
        html.Label(["Borough", dcc.Dropdown([{"label": "All boroughs", "value": "all"}] + [{"label": b, "value": b} for b in BOROUGHS], "all", id="borough")]),
        html.Label(["Station complex", dcc.Dropdown(STATION_OPTIONS, DEFAULT_STATION, id="station", clearable=False, searchable=True)]),
        html.Label(["Heatmap metric", dcc.RadioItems([{"label": "Recovery", "value": "recovery"}, {"label": "2024 entries", "value": "absolute"}], "recovery", id="heat-mode", inline=True)]),
        html.Label(["Map point size", dcc.RadioItems([{"label": "Small", "value": "small"}, {"label": "Medium", "value": "medium"}, {"label": "Large", "value": "large"}], "medium", id="map-point-size", inline=True)]),
        html.Button("Reset station", id="reset", n_clicks=0, className="secondary-button"),
        html.Button("Download station data", id="download-button", n_clicks=0, className="primary-button"),
        dcc.Download(id="download"),
    ], className="controls"),
    html.Div(id="status", role="status"),
    html.Div([html.Div([html.Span("Selected station"), html.Strong(id="station-kpi")]), html.Div([html.Span("Station recovery"), html.Strong(id="recovery-kpi")]), html.Div([html.Span("Citywide recovery"), html.Strong(id="city-kpi")])], className="kpis"),
    html.Main([
        html.Section([
            html.Div([html.H3("Station recovery distribution by borough"), html.Span("Median, IQR, and station count")], className="view-header"),
            dcc.Loading(dcc.Graph(id="distribution", config=HEATMAP_CONFIG, className="view-graph"), type="circle", className="view-loading"),
        ], className="distribution-panel view-panel"),
        html.Section([
            html.Div([html.H3("Station-complex recovery overview"), html.Span("Scroll/pinch to zoom · drag to pan")], className="view-header"),
            dcc.Loading(dcc.Graph(id="map", config=MAP_CONFIG, className="view-graph"), type="circle", className="view-loading"),
        ], className="map-panel view-panel"),
        html.Section([
            html.Div([html.H3("Weekday × hour recovery"), html.Span("Selected station detail")], className="view-header"),
            dcc.Loading(dcc.Graph(id="heatmap", config=HEATMAP_CONFIG, className="view-graph"), type="circle", className="view-loading"),
        ], className="heatmap-panel view-panel"),
        html.Section([
            html.Div([html.H3("Monthly recovery: station vs. borough"), html.Span("Same-month 2019 baseline")], className="view-header"),
            dcc.Loading(dcc.Graph(id="trend", config=GRAPH_CONFIG, className="view-graph"), type="circle", className="view-loading"),
        ], className="trend-panel view-panel"),
    ], className="grid"),
    html.Section([
        html.Div([
            html.H3("Week-to-week recovery variability by borough"),
            html.Span("Four matched complete seven-day windows"),
        ], className="view-header"),
        dcc.Graph(
            id="weekly-variability",
            figure=build_weekly_variability(WEEKLY_COMPARE),
            config=HEATMAP_CONFIG,
            className="view-graph",
        ),
    ], className="variability-panel view-panel"),
    html.Section([
        html.Div([
            html.H3("Recovery–stability matrix"),
            html.Span("Full-month level × four-week range · point size = 2019 baseline volume"),
        ], className="view-header"),
        dcc.Graph(
            id="stability",
            config=GRAPH_CONFIG,
            className="view-graph stability-graph",
        ),
    ], className="stability-panel view-panel"),
    html.Section([
        html.Div([
            html.H3("Station evidence table"),
            html.Span("Sort or filter exact values; click a row to update every linked view"),
        ], className="view-header"),
        dash_table.DataTable(
            id="priority-table",
            columns=[
                {"name": "Station ID", "id": "station_id"},
                {"name": "Station", "id": "station"},
                {"name": "Borough", "id": "borough"},
                {"name": "October recovery (%)", "id": "recovery", "type": "numeric"},
                {"name": "Four-week range (pp)", "id": "weekly_range", "type": "numeric"},
                {"name": "2019 avg daily entries", "id": "baseline_volume", "type": "numeric"},
            ],
            data=station_table_rows(),
            hidden_columns=["station_id"],
            sort_action="native",
            filter_action="native",
            page_action="native",
            page_size=10,
            cell_selectable=True,
            style_as_list_view=True,
            style_cell={"fontFamily": "Inter, Arial, sans-serif", "fontSize": 14, "padding": "11px 12px", "textAlign": "left"},
            style_header={"fontWeight": 800, "backgroundColor": "#edf2f6", "color": "#203957"},
            style_data_conditional=[{"if": {"state": "active"}, "backgroundColor": "#ebe3f4", "border": "1px solid #5b3c88"}],
        ),
    ], className="table-panel view-panel"),
    html.Section([
        html.Div([
            html.P("VERIFIED FULL-OCTOBER FINDINGS", className="section-eyebrow"),
            html.H2("Recovery was uneven across both place and time"),
        ]),
        html.Div([
            html.Article([html.Strong(f"{SUMMARY['highest_borough_rate']:.1f}%"), html.Span(f"{SUMMARY['highest_borough']} aggregate recovery; n={SUMMARY['highest_borough_n']}, station median {SUMMARY['highest_borough_median']:.1f}% (IQR {SUMMARY['highest_borough_q1']:.1f}–{SUMMARY['highest_borough_q3']:.1f}%)")]),
            html.Article([html.Strong(f"{SUMMARY['lowest_borough_rate']:.1f}%"), html.Span(f"{SUMMARY['lowest_borough']} aggregate recovery; n={SUMMARY['lowest_borough_n']}, station median {SUMMARY['lowest_borough_median']:.1f}% (IQR {SUMMARY['lowest_borough_q1']:.1f}–{SUMMARY['lowest_borough_q3']:.1f}%)")]),
            html.Article([html.Strong(f"{SUMMARY['weekend_rate']:.1f}% vs {SUMMARY['weekday_rate']:.1f}%"), html.Span("Weekend vs weekday recovery")]),
        ], className="finding-grid"),
        html.P("These descriptive results use all 31 days of October in each year. Four matched complete weeks quantify within-month variability; the results do not establish causality or represent the full year.", className="finding-note"),
    ], className="findings"),
    html.Details([
        html.Summary("Method, scope, and limitations"),
        html.P("Each hourly cell compares the same station complex, weekday, and hour across full October 2019 and October 2024. Recovery equals 2024 average entries divided by the matching 2019 average, multiplied by 100; 100% is the full-recovery reference."),
        html.P("The source measures estimated entries rather than complete trips. Internal station-complex transfers are not new entries. Service changes, closures, weather, holidays, and events can still affect a monthly comparison."),
        html.P("Station-complex metadata are collapsed to one row per complex; median latitude and longitude provide a display centroid without duplicating ridership totals."),
        html.P("The borough distribution excludes station complexes with fewer than 100 average daily entries in the 2019 baseline, preventing unstable percentages from very small denominators. Borough headline values are aggregate ridership recovery, while the distribution reports station-level medians and interquartile ranges."),
        html.P("Week-to-week sensitivity uses four non-overlapping, complete seven-day windows: October 1–7, 8–14, 15–21, and 22–28. The paired 2019 and 2024 windows have identical weekday composition. October 29–31 remain in the full-month headline results but are omitted from the weekly sensitivity view so every weekly point covers seven days."),
    ], className="method-note"),
    html.Footer("Period: October 1–31 in 2019 and 2024, plus four matched complete weeks for variability. Metric: average entries per observed date; recovery = 2024 / matching 2019 × 100. Source: MTA via NY Open Data. Transfers are already included in ridership. Missing baselines remain missing."),
], className="page")


@callback(
    Output("station", "value"),
    Input("map", "clickData"),
    Input("distribution", "clickData"),
    Input("stability", "clickData"),
    Input("priority-table", "active_cell"),
    Input("reset", "n_clicks"),
    State("priority-table", "derived_virtual_data"),
    prevent_initial_call=True,
)
def choose_station(map_click_data, distribution_click_data, stability_click_data, table_cell, _reset, table_rows):
    if ctx.triggered_id == "reset":
        return DEFAULT_STATION
    if ctx.triggered_id == "priority-table" and table_cell and table_rows:
        candidate = str(table_rows[table_cell["row"]].get("station_id", ""))
        return candidate if candidate in COMMON_IDS else no_update
    click_data = {
        "map": map_click_data,
        "distribution": distribution_click_data,
        "stability": stability_click_data,
    }.get(ctx.triggered_id)
    if click_data and click_data.get("points"):
        customdata = click_data["points"][0].get("customdata")
        if customdata:
            candidate = str(customdata[0])
            if candidate in COMMON_IDS:
                return candidate
    return no_update


@callback(
    Output("distribution", "figure"), Output("map", "figure"), Output("heatmap", "figure"), Output("trend", "figure"),
    Output("station-kpi", "children"), Output("recovery-kpi", "children"), Output("city-kpi", "children"), Output("status", "children"),
    Output("stability", "figure"), Output("priority-table", "data"),
    Input("borough", "value"), Input("heat-mode", "value"), Input("station", "value"), Input("map-point-size", "value"),
)
def update_views(borough, heat_mode, selected_id, map_point_size="medium", period=PERIOD):
    all_map_data = map_comparison(period)
    city_recovery = citywide_recovery(all_map_data)
    map_data = all_map_data
    if borough != "all":
        map_data = map_data[map_data.borough.eq(borough)]
    if map_data.empty:
        empty = build_map(map_data, None, point_size=map_point_size)
        return empty, empty, empty, empty, "No station", "—", "—", "No data for this filter.", empty, []
    if selected_id not in COMMON_IDS:
        selected_id = DEFAULT_STATION
    visible_ids = set(map_data.station_complex_id)
    meta = STATIONS.set_index("station_complex_id").loc[selected_id]
    hourly = hourly_comparison(period)
    selected_hourly = hourly[hourly.station_complex_id.eq(selected_id)]
    heat = build_heatmap(selected_hourly, meta.station_complex, heat_mode)
    station_trend = MONTHLY_COMPARE[MONTHLY_COMPARE.station_complex_id.eq(selected_id)].sort_values("month")
    ref_ids = set(STATIONS.loc[STATIONS.borough.eq(meta.borough), "station_complex_id"])
    ref_raw = MONTHLY_TREND[MONTHLY_TREND.station_complex_id.isin(ref_ids)].groupby(["year", "month"], as_index=False).agg(entries=("entries", "sum"), observed_dates=("observed_dates", "max"))
    ref_raw["avg_daily"] = normalized_average(ref_raw.entries, ref_raw.observed_dates)
    ref = ref_raw.pivot(index="month", columns="year", values="avg_daily").reset_index()
    ref.columns.name = None
    ref["recovery_rate"] = recovery_rate(ref[2024], ref[2019])
    trend = build_trend(station_trend, ref, meta.station_complex, f"{meta.borough} total")
    selected_row = all_map_data.set_index("station_complex_id").loc[selected_id]
    if selected_id in visible_ids:
        status = f"Showing {len(map_data):,} matched station complexes. Click a station dot, a map circle, or use station search to update all linked views."
    else:
        status = f"Showing {len(map_data):,} matched station complexes. The selected station is outside this borough filter; its linked detail views remain visible."
    fixed_size_max = all_map_data["avg_daily_2024"].max()
    distribution = build_distribution(all_map_data, selected_id)
    stability_data = STATION_STABILITY
    if borough != "all":
        stability_data = stability_data[stability_data.borough.eq(borough)]
    stability = build_stability_matrix(stability_data, selected_id)
    return distribution, build_map(map_data, selected_id, fixed_size_max, map_point_size), heat, trend, meta.station_complex, f"{selected_row.recovery_rate:.1f}%", f"{city_recovery:.1f}%", status, stability, station_table_rows(borough)


@callback(
    Output("download", "data"),
    Input("download-button", "n_clicks"),
    State("station", "value"),
    prevent_initial_call=True,
)
def download_station_data(_clicks, selected_id):
    selected_id = str(selected_id) if selected_id in COMMON_IDS else DEFAULT_STATION
    meta = STATIONS.set_index("station_complex_id").loc[selected_id]
    export = hourly_comparison(PERIOD)
    export = export[export.station_complex_id.eq(selected_id)].copy()
    export["weekday"] = export["weekday"].astype(str)
    export.insert(1, "station_complex", meta.station_complex)
    export.insert(2, "borough", meta.borough)
    columns = [
        "station_complex_id", "station_complex", "borough", "weekday", "hour",
        "avg_hourly_2019", "avg_hourly_2024", "recovery_rate",
    ]
    safe_name = "".join(character if character.isalnum() else "-" for character in meta.station_complex).strip("-").lower()
    return dcc.send_data_frame(export[columns].to_csv, f"{safe_name}-october-comparison.csv", index=False)


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
