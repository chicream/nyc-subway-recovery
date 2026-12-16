"""Synchronize the existing presentation copy with the revised final analysis."""

from __future__ import annotations

from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile


PRESENTATION = Path("presentation/Rewriting_the_Rush_Hour_Final_Presentation.pptx")

REPLACEMENTS = {
    "Official MTA entries  •  matched weeks: Oct 7–13, 2019 vs. Oct 7–13, 2024":
        "Official MTA entries  •  full October: 2019 vs. 2024",
    "MAP  Circle area = 2024 entries  |  Color = recovery":
        "DISTRIBUTION  Station spread + median/IQR  |  MAP  Fixed points + recovery color",
    "LIVE ACTION  Click Times Square → inspect linked heatmap and monthly station-versus-borough profile → switch Recovery / Entries":
        "LIVE ACTION  Select Morrison Av-Soundview → verify every linked view → switch Recovery / Entries",
    "Queens recovered more strongly than the Bronx":
        "Recovery varied across boroughs and stations",
    "Two reproducible findings from the matched October week":
        "Full-October aggregates with station counts and spread",
    "77.5%": "77.8%",
    "63.7%": "62.0%",
    "81.5%": "86.2%",
    "vs. 74.0%": "vs. 71.7%",
    "This is a descriptive comparison of one matched week. Service changes, local events, and measurement differences may also affect the pattern.":
        "This is a descriptive comparison of one complete October. Station counts, medians, and interquartile ranges show within-borough variation. Service changes and local events may also affect the pattern.",
    "Contribution: not another ranking of busy stations, but a linked spatial and temporal view of how the rhythm of subway use changed after the pandemic.":
        "Contribution: linked distribution, spatial, and temporal views with an explicit 2019 baseline.",
    "The detailed map and heatmap compare Monday through Sunday, October 7–13, 2019 and 2024. The monthly profile compares each 2024 month with the same month in 2019.":
        "The distribution, map, and heatmap compare all 31 days of October 2019 and 2024. The monthly profile compares each 2024 month with the same month in 2019.",
    "423 matched station complexes  |  Entries, not complete trips":
        "424 matched station complexes  |  Entries, not complete trips",
    "three analytical views": "four analytical views",
    "Dash callbacks connect the station map, weekday-hour heatmap, and monthly station-versus-borough profile. Borough filtering leaves the Citywide KPI unchanged. Search, reset, hover, metric toggle, and CSV download support exploration.":
        "Dash callbacks connect the borough distribution, station map, weekday-hour heatmap, and monthly station-versus-borough profile. Search, reset, hover, metric toggle, and CSV download support exploration.",
    "Start with all station complexes. Select Times Square or another station. Compare weekday-hour recovery, switch to 2024 entries, inspect the monthly borough reference, and return to the baseline view.":
        "Start with all station complexes. Select Morrison Av-Soundview. Confirm the station card and every linked chart update, switch to 2024 entries, and return to the recovery baseline view.",
    "Map selection updates both detail views":
        "Distribution, map, and search update every linked view",
    "Matched-week evidence shows": "Full-October evidence shows",
    "The findings describe one October week and do not establish causality. Service changes, events, weather, and station reconfigurations remain possible explanations. Next steps include a full-year station-hour comparison and event annotations.":
        "The findings describe one complete October and do not establish causality. Service changes, events, weather, and station reconfigurations remain possible explanations. Next steps include a full-year station-hour comparison and event annotations.",
    "Contribution: a linked spatial and temporal view of recovery":
        "Contribution: linked distribution, spatial, and temporal views",
    "The system uses official MTA hourly subway ridership data. For the detailed spatial and hourly comparison, I use two fully matched Monday-to-Sunday weeks: October 7 to 13 in 2019 and the same dates in 2024. This avoids comparing different weekday mixes. On the map, circle area represents average daily 2024 entries, while color represents recovery relative to the 2019 baseline. I will now switch to the live dashboard, click Times Square, and show how the heatmap and comparison view update. I will briefly switch the heatmap from recovery rate to absolute entries, then return to recovery rate.":
        "The system uses official MTA hourly subway ridership data. The detailed comparison uses all 31 days of October 2019 and 2024, normalized by observed dates. The distribution reports station counts, medians, and interquartile ranges, while the compact map uses fixed-size points and recovery color. I will switch to the live dashboard, select Morrison Av-Soundview, verify that every linked view updates, and switch the heatmap from recovery rate to absolute entries and back.",
    "The clearest spatial finding is that Queens recovered to 77.5 percent of its 2019 level, while the Bronx reached 63.7 percent. The temporal pattern also matters: weekend recovery was 81.5 percent, compared with 74.0 percent on weekdays. These results describe this matched October week, not all of 2024. They may also reflect service changes or local events. The contribution is therefore not another ranking of busy stations. It is a linked spatial and temporal view of how the rhythm of subway use changed after the pandemic. The next step is to extend the same careful matching to a broader period and add service and event context.":
        "Across full October, aggregate recovery reached 77.8 percent in Queens and 62.0 percent in the Bronx. Weekend recovery was 86.2 percent, compared with 71.7 percent on weekdays. The distribution also reports station counts, medians, and interquartile ranges because borough aggregates hide within-borough variation. These results describe October, not all of 2024, and may reflect service changes or local events. The contribution is a linked distribution, spatial, and temporal view with an explicit 2019 baseline.",
}


def main() -> None:
    with ZipFile(PRESENTATION) as source:
        files = {name: source.read(name) for name in source.namelist()}

    applied: set[str] = set()
    for name, payload in list(files.items()):
        if not name.endswith(".xml"):
            continue
        text = payload.decode("utf-8")
        for old, new in REPLACEMENTS.items():
            if old in text:
                text = text.replace(old, new)
                applied.add(old)
        files[name] = text.encode("utf-8")

    missing = set(REPLACEMENTS) - applied
    if missing:
        raise ValueError(f"Expected presentation text was not found: {sorted(missing)}")

    with NamedTemporaryFile(suffix=".pptx", dir=PRESENTATION.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
    with ZipFile(temporary_path, "w", ZIP_DEFLATED) as output:
        for name, payload in files.items():
            output.writestr(name, payload)
    temporary_path.replace(PRESENTATION)
    print(f"Updated {PRESENTATION} with {len(applied)} synchronized replacements")


if __name__ == "__main__":
    main()
