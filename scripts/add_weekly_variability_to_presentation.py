"""Add the matched-week sensitivity evidence to the current final deck."""

from __future__ import annotations

from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile


PRESENTATION = Path("presentation/Rewriting_the_Rush_Hour_Final_Presentation.pptx")

REPLACEMENTS = {
    "HEATMAP  Matching weekday × hour":
        "HEATMAP  Matching weekday × hour  |  VARIABILITY  Four complete weeks",
    "This is a descriptive comparison of one complete October. Station counts, medians, and interquartile ranges show within-borough variation. Service changes and local events may also affect the pattern.":
        "This is a descriptive comparison of one complete October. Across four matched weeks, borough recovery moves by 5.0–6.8 points. Station counts, medians, and IQRs show spatial variation. Service changes and local events may also matter.",
    "The distribution, map, and heatmap compare all 31 days of October 2019 and 2024. The monthly profile compares each 2024 month with the same month in 2019.":
        "The main views compare all 31 days of October 2019 and 2024. Four complete paired weeks test within-month variability. The monthly profile compares each 2024 month with the same month in 2019.",
    "four analytical views":
        "five analytical views",
    "Dash callbacks connect the borough distribution, station map, weekday-hour heatmap, and monthly station-versus-borough profile. Search, reset, hover, metric toggle, and CSV download support exploration.":
        "Dash links the borough distribution, map, weekday-hour heatmap, four-week variability view, and monthly profile. Search, reset, hover, metric toggle, and CSV download support exploration.",
    "Start with all station complexes. Select Morrison Av-Soundview. Confirm the station card and every linked chart update, switch to 2024 entries, and return to the recovery baseline view.":
        "Start with all stations. Select Morrison Av-Soundview and confirm that every linked chart updates. Switch to 2024 entries, then inspect the four matched weeks before returning to recovery.",
    "The findings describe one complete October and do not establish causality. Service changes, events, weather, and station reconfigurations remain possible explanations. Next steps include a full-year station-hour comparison and event annotations.":
        "The findings use one complete October and four matched weeks. Weekly ranges show sensitivity, but they do not capture seasonal variation or establish causality. Next steps include full-year station-hour comparisons and event annotations.",
    "Contribution: linked distribution, spatial, and temporal views":
        "Contribution: linked views of station spread and temporal sensitivity",
    "This is a descriptive comparison of one complete October. Across four matched weeks, borough recovery moves by 5.0–6.8 points. Station counts, medians, and IQRs show spatial variation. Service changes and local events may also matter.":
        "Full October is descriptive. Across four matched weeks, borough recovery varies by 5.0–6.8 points. Station counts and IQRs show spatial spread. Events and service changes may matter.",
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
            elif new in text:
                applied.add(old)
        files[name] = text.encode("utf-8")

    missing = set(REPLACEMENTS) - applied
    if missing:
        raise ValueError(f"Expected current deck text was not found: {sorted(missing)}")

    with NamedTemporaryFile(suffix=".pptx", dir=PRESENTATION.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
    with ZipFile(temporary_path, "w", ZIP_DEFLATED) as output:
        for name, payload in files.items():
            output.writestr(name, payload)
    temporary_path.replace(PRESENTATION)
    print(f"Updated {PRESENTATION} with {len(applied)} weekly-variability changes")


if __name__ == "__main__":
    main()
