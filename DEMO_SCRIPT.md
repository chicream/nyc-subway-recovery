# Five-minute demo script

This script is designed for the three-slide deck plus a short live dashboard interaction. Speak naturally and pause while clicking. The detailed map and heatmap findings refer only to the matched weeks **October 7–13, 2019** and **October 7–13, 2024**.

## 0:00–0:50 — Slide A: question and motivation

New York subway ridership did not recover uniformly after COVID. A single citywide percentage can hide important differences across boroughs, station complexes, weekdays, and hours.

My project asks: where did subway ridership recover, and when did it remain below the pre-pandemic pattern? This matters to transit planners, researchers, and riders because service decisions should reflect not only how many people returned, but also how the daily rhythm of travel changed.

The contribution is an interactive atlas that links a citywide spatial overview with the detailed temporal pattern of a selected station.

## 0:50–1:25 — Slide B: data and visual encoding

The data comes from the official MTA hourly subway ridership datasets published through New York Open Data. For the detailed map and heatmap, I compare two fully matched Monday-to-Sunday weeks: October seventh through thirteenth in 2019 and the same dates in 2024.

Recovery rate is the average 2024 ridership divided by the matching 2019 baseline, multiplied by one hundred. One hundred percent means the 2019 level was reached. These findings describe the matched week, not the full year.

On the map, each circle represents one station complex. Circle area represents average daily entries in 2024, while color represents recovery relative to 2019.

## 1:25–3:30 — Live dashboard interaction

I will now switch to the dashboard. The map provides the overview, and the borough control lets me focus the visible stations without changing the Citywide recovery KPI.

I will click Times Square. This selection is marked with a dark outline, so it does not depend on color alone. The heatmap updates immediately. Each cell compares the same weekday and hour, which lets us ask not only whether Times Square recovered, but exactly when.

I can switch the heatmap from recovery rate to absolute 2024 entries. Recovery highlights change relative to the baseline, while entries show the actual volume. I will switch back to recovery for comparison.

The lower monthly profile also updates. It compares the selected station with its borough using recovery percentages, while hover information preserves the absolute values. Together, the three views support a path from citywide geography to a station's hourly rhythm and broader monthly context.

## 3:30–4:30 — Slide C: two verified findings

Two findings are calculated directly by the analysis code. In this matched October week, Queens recovered to **77.5 percent** of its 2019 level, while the Bronx reached **63.7 percent**.

The temporal comparison shows a different dimension of recovery. Weekend recovery was **81.5 percent**, compared with **74.0 percent** on weekdays. This suggests that the shape of recovery cannot be summarized by station rankings alone.

## 4:30–5:00 — Contribution, limitation, and next step

These are descriptive results from one matched week. Service changes, local events, weather, and measurement differences may also affect the pattern, so I do not claim causality or a full-year conclusion.

This is not another ranking of busy stations. It is a linked spatial and temporal view of how the rhythm of subway use changed after the pandemic. My next step is to extend the same matching logic to a broader hourly period and add service and event annotations.

## Live-click checklist

1. Open `http://127.0.0.1:8050/` before recording.
2. Show the Citywide recovery KPI and station map.
3. Click **Times Sq–42 St** on the map or select it from the station search.
4. Point to the weekday-by-hour heatmap update.
5. Switch **Recovery rate** to **2024 entries**, then switch back.
6. Point to the linked monthly station-versus-borough profile.
7. Return to Slide C for the two findings and limitation.
