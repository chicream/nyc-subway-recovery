# Three-minute demo script

Read only the normal paragraphs. Bold bracketed text is an unspoken action cue.

## 0:00–0:25 — Problem and motivation

**[Show the opening slide.]**

Hi everyone. COVID changed subway travel across New York City, but recovery was not equal everywhere or at every time. My project asks where ridership recovered and when it remained below the pre-pandemic baseline. A single citywide total can hide important differences among boroughs, station complexes, weekdays, and hours.

## 0:25–0:50 — Data, baseline, and variability

**[Show the data and scope slide.]**

I use official MTA hourly estimated-entry data. The main results compare all thirty-one days of October 2019 with all thirty-one days of October 2024. I also compare four complete seven-day windows with identical weekday composition to show week-to-week variability instead of relying on one selected week. Recovery rate is the 2024 average divided by the matching 2019 average, times one hundred, so one hundred percent is the recovery baseline.

## 0:50–2:10 — Linked interaction

**[Switch to the dashboard. Reset, then select Morrison Av-Soundview.]**

The distribution view shows every eligible station, with a diamond and horizontal interval for each borough's station median and interquartile range. The y-axis also reports station counts. The compact map preserves geographic context using fixed-size circles so large Manhattan stations no longer cover the rest. I select Morrison Avenue-Soundview, and the station card, distribution, map, heatmap, and monthly comparison update together.

**[Point to the heatmap; switch Recovery to 2024 entries and back.]**

The heatmap shows the selected station by weekday and hour. I can switch to 2024 entries for absolute volume, then return to recovery to identify when activity remained below or exceeded 2019.

**[Point briefly to the week-to-week variability chart, then the monthly comparison.]**

The weekly view checks whether borough findings persist across four complete windows. The monthly chart then indexes both the station and borough to 100 in the same month of 2019, while hover preserves absolute entry values.

## 2:10–2:45 — Verified findings

**[Show the findings slide.]**

Across the full month, aggregate recovery was 77.8 percent in Queens and 62.0 percent in the Bronx. Queens remained above the Bronx in all four complete weeks, but borough recovery still varied by about five to seven percentage points across the month. The station distribution separately reports counts, medians, and interquartile ranges. Weekend recovery was 86.2 percent, compared with 71.7 percent on weekdays. These are descriptive comparisons; service changes and local events may also matter.

## 2:45–3:00 — Contribution and next step

The contribution is a linked, reproducible view of station-level spatial and temporal recovery. It connects station spread, geographic context, weekly sensitivity, hourly patterns, and monthly trends while keeping the 2019 baseline explicit. A future version would extend the station-hour analysis across a full year and add event annotations. Thank you.

## Recording checklist

1. Open with the question and full-October limitation.
2. Reset the dashboard and select **Morrison Av-Soundview**.
3. Show the linked heatmap and normalized comparison.
4. Toggle **Recovery → 2024 entries → Recovery**.
5. Show the four matched weeks and state the observed range, not a single-week claim.
6. End with the verified findings and one limitation.
