# Final submission checklist

## Code and reproducibility

- [ ] Create a clean virtual environment and follow the README from start to finish.
- [x] Run `python preprocessing/aggregate_data.py` with no validation errors.
- [x] Run `python -m analysis.demo_findings` and compare the values with `results/findings_summary.md`.
- [x] Run `python -m pytest -q` and record the exact result in the report appendix or README.
- [x] Launch `python app.py` and confirm `http://127.0.0.1:8050/` returns HTTP 200.
- [ ] Before presenting, manually test map click, station search, heatmap toggle, borough filter, CSV download, reset, and chart image export on the classroom laptop/projector.
- [x] Confirm the Citywide recovery KPI does not change when filtering by borough through automated regression tests.
- [x] Confirm the generated submission archive excludes raw data, virtual environments, caches, secrets, and tokens.

## Data claims

- [x] Describe October 7-13 findings as a matched-week comparison, never as full-year 2024 results.
- [x] Distinguish estimated entries from trips, exits, and internal transfers.
- [x] Report the one-row-per-station-complex canonicalization and unmatched-ID count.
- [x] State that the study is descriptive and does not infer that COVID alone caused observed changes.
- [ ] Investigate event or service explanations before interpreting extreme individual stations.

## Visual design

- [x] Include a legend and unit for every chart.
- [x] Explain circle area, recovery color, the `100%` reference, and linked selection in the report.
- [x] Document the blue-orange/Cividis accessibility choices and non-color selection cues.
- [x] Check the dashboard screenshots and the nine-slide deck at presentation resolution.
- [x] Regenerate screenshots after the final code or data change.

## Complete package

- [x] Final report PDF is 7 pages and includes all eight required sections.
- [x] Related work critically compares transportation-recovery work, existing trackers, and visualization/interaction literature.
- [x] Results contain concrete generated values, not only screenshots.
- [x] Limitations discuss matched-week scope, estimated entries, station changes, and possible events/service disruptions.
- [x] The 9-slide deck contains problem, data, tasks, design, demo, findings, contribution, and limitations.
- [x] Submission includes source code, processed cache, `requirements.txt`, README, results tables, and data-source links.
- [x] Performance measurements are included; the student reports that the optional demo video was uploaded separately.
