"""Expand the three-slide classroom demo into a nine-slide final deck.

The script edits OOXML directly with the Python standard library. It preserves
the original three slides and duplicates the title-slide visual language for
six concise supporting slides. No external package or local install is needed.
"""

from __future__ import annotations

import html
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


SOURCE = Path("/Users/chicream/Desktop/Rewriting the Rush Hour - 5-Minute Demo.pptx")
OUTPUT = Path("presentation/Rewriting_the_Rush_Hour_Final_Presentation.pptx")


NEW_SLIDES = {
    4: (
        "FINAL PRESENTATION  •  MOTIVATION",
        "One citywide total hides",
        "where recovery remains uneven",
        "Target users include transit planners, researchers, and riders. The analysis compares boroughs and stations, examines weekday-hour patterns, and places one selected station in borough context.",
        "Problem definition  |  Target users  |  Analytical tasks",
    ),
    5: (
        "DATA  •  SCOPE",
        "Official MTA hourly entries,",
        "matched for a fair comparison",
        "The distribution, map, and heatmap compare all 31 days of October 2019 and 2024. The monthly profile compares each 2024 month with the same month in 2019.",
        "424 matched station complexes  |  Entries, not complete trips",
    ),
    6: (
        "METHOD  •  PREPROCESSING",
        "Aggregate fare rows first,",
        "then normalize observed dates",
        "Keep subway records, sum ridership across payment and fare classes, never add transfers again, canonicalize station complexes, preserve missing baselines, and calculate recovery as 2024 divided by 2019 times 100.",
        "Compact cached aggregates keep the dashboard fast and offline-safe",
    ),
    7: (
        "SYSTEM  •  INTERACTION",
        "One station selection links",
        "four analytical views",
        "Dash callbacks connect the borough distribution, station map, weekday-hour heatmap, and monthly station-versus-borough profile. Borough filtering leaves the Citywide KPI unchanged. Search, reset, hover, metric toggle, and CSV download support exploration.",
        "Python  |  Dash  |  Plotly  |  Pandas  |  DuckDB",
    ),
    8: (
        "DEMO  •  USER WORKFLOW",
        "Overview first, then inspect",
        "one station’s daily rhythm",
        "Start with all station complexes. Select Times Square or another station. Compare weekday-hour recovery, switch to 2024 entries, inspect the monthly borough reference, and return to the baseline view.",
        "Distribution or map selection updates all detail views",
    ),
    9: (
        "LIMITATIONS  •  CONTRIBUTION",
        "Full-October evidence shows",
        "where deeper analysis is needed",
        "The findings describe one complete October and do not establish causality. Service changes, events, weather, and station reconfigurations remain possible explanations. Next steps include a full-year station-hour comparison and event annotations.",
        "Contribution: linked distribution, spatial, and temporal views",
    ),
}


def replace_text_nodes(xml: str, values: tuple[str, ...]) -> str:
    index = 0

    def replacement(match: re.Match[str]) -> str:
        nonlocal index
        if index >= len(values):
            return match.group(0)
        value = html.escape(values[index], quote=False)
        index += 1
        return f"<a:t>{value}</a:t>"

    result = re.sub(r"<a:t>.*?</a:t>", replacement, xml)
    if index != len(values):
        raise ValueError(f"Expected {len(values)} text nodes, replaced {index}")
    return result


def strip_notes_relationships(xml: str) -> str:
    return re.sub(
        r"<Relationship\b(?=[^>]*relationships/notesSlide)[^>]*/>",
        "",
        xml,
    )


def build() -> Path:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with ZipFile(SOURCE) as source:
        files = {name: source.read(name) for name in source.namelist()}

    template = files["ppt/slides/slide1.xml"].decode("utf-8")
    template_rels = files["ppt/slides/_rels/slide1.xml.rels"].decode("utf-8-sig")
    for slide_number, values in NEW_SLIDES.items():
        files[f"ppt/slides/slide{slide_number}.xml"] = replace_text_nodes(
            template, values
        ).encode("utf-8")
        files[f"ppt/slides/_rels/slide{slide_number}.xml.rels"] = (
            strip_notes_relationships(template_rels).encode("utf-8")
        )

    rel_ids = {number: f"RfinalSlide{number}" for number in NEW_SLIDES}
    relationship_xml = files["ppt/_rels/presentation.xml.rels"].decode("utf-8-sig")
    new_relationships = "".join(
        f'<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
        f'Target="/ppt/slides/slide{number}.xml" Id="{rel_ids[number]}" />'
        for number in NEW_SLIDES
    )
    relationship_xml = relationship_xml.replace(
        "</Relationships>", new_relationships + "</Relationships>"
    )
    files["ppt/_rels/presentation.xml.rels"] = relationship_xml.encode("utf-8")

    presentation_xml = files["ppt/presentation.xml"].decode("utf-8-sig")
    original_ids = dict(
        re.findall(r'<p:sldId id="(\d+)" r:id="([^"]+)"[^>]*/>', presentation_xml)
    )
    original_rel_ids = list(original_ids.values())
    if len(original_rel_ids) != 3:
        raise ValueError("Expected the source presentation to contain three slides")
    order = [
        original_rel_ids[0], rel_ids[4], rel_ids[5], rel_ids[6],
        original_rel_ids[1], rel_ids[7], rel_ids[8], original_rel_ids[2], rel_ids[9],
    ]
    slide_id_xml = "<p:sldIdLst>" + "".join(
        f'<p:sldId id="{256 + index}" r:id="{rel_id}" '
        f'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" />'
        for index, rel_id in enumerate(order)
    ) + "</p:sldIdLst>"
    presentation_xml = re.sub(
        r"<p:sldIdLst>.*?</p:sldIdLst>", slide_id_xml, presentation_xml, flags=re.S
    )
    files["ppt/presentation.xml"] = presentation_xml.encode("utf-8")

    content_types = files["[Content_Types].xml"].decode("utf-8-sig")
    slide_content_type = (
        "application/vnd.openxmlformats-officedocument.presentationml.slide+xml"
    )
    overrides = "".join(
        f'<Override PartName="/ppt/slides/slide{number}.xml" '
        f'ContentType="{slide_content_type}" />'
        for number in NEW_SLIDES
    )
    content_types = content_types.replace("</Types>", overrides + "</Types>")
    files["[Content_Types].xml"] = content_types.encode("utf-8")

    app_xml = files.get("docProps/app.xml", b"").decode("utf-8-sig")
    if app_xml:
        app_xml = re.sub(r"<Slides>\d+</Slides>", "<Slides>9</Slides>", app_xml)
        files["docProps/app.xml"] = app_xml.encode("utf-8")

    with ZipFile(OUTPUT, "w", compression=ZIP_DEFLATED, compresslevel=9) as target:
        for name, data in files.items():
            target.writestr(name, data)

    return OUTPUT


if __name__ == "__main__":
    print(build())
