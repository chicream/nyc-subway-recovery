"""Build the complete final-course submission archive."""

from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUTPUT = DIST / "Rewriting_the_Rush_Hour_Final_Submission.zip"
PACKAGE = Path("Rewriting_the_Rush_Hour_Final_Submission")
REPORT = ROOT / "report" / (
    "Rewriting_the_Rush_Hour__An_Interactive_Spatiotemporal_Atlas_of_"
    "NYC_Subway_Ridership_Recovery__2_.pdf"
)
SLIDES = ROOT / "presentation" / "Rewriting_the_Rush_Hour_Final_Presentation.pptx"

EXCLUDED_DIRS = {
    ".codex-presentation-build", ".git", ".idea", ".pytest_cache", ".venv", "__pycache__",
    "data/raw", "dist", "work", "presentation", "report", "tmp", "output",
}
EXCLUDED_NAMES = {".DS_Store"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}


def include_code_file(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    parts = relative.parts
    for excluded in EXCLUDED_DIRS:
        excluded_parts = Path(excluded).parts
        if parts[: len(excluded_parts)] == excluded_parts:
            return False
    return path.name not in EXCLUDED_NAMES and path.suffix not in EXCLUDED_SUFFIXES


def build() -> None:
    missing = [path for path in (REPORT, SLIDES) if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing final artifact(s): {missing}")

    DIST.mkdir(parents=True, exist_ok=True)
    overview = """REWRITING THE RUSH HOUR - FINAL SUBMISSION

Open these files first:
1. Final_Report.pdf (8 pages)
2. Final_Presentation.pptx (9 slides)
3. nyc-subway-recovery/README.md (setup, data scope, and usage)
4. nyc-subway-recovery/EVALUATION_AND_PERFORMANCE.md (optional evaluation evidence)

The detailed station and weekday-hour findings compare all 31 days of
October 2019 and October 2024. They are not full-year findings.
The monthly profile compares each 2024 month with the same month in 2019.

Verified December 17, 2026:
- pytest: 29 passed, 4 dependency deprecation warnings
- Dash root page: HTTP 200 at http://127.0.0.1:8050/
- Search suggestions, three fixed map-marker sizes, linked views, the
  recovery-stability matrix, and sortable station table verified in browser

The optional demo video was uploaded separately by the student and is not
duplicated in this archive.
"""

    code_files = sorted(
        path for path in ROOT.rglob("*")
        if path.is_file() and include_code_file(path)
    )
    with ZipFile(OUTPUT, "w", ZIP_DEFLATED, compresslevel=9) as archive:
        archive.writestr(str(PACKAGE / "README_FIRST.txt"), overview)
        archive.write(REPORT, PACKAGE / "Final_Report.pdf")
        archive.write(SLIDES, PACKAGE / "Final_Presentation.pptx")
        for path in code_files:
            archive.write(path, PACKAGE / "nyc-subway-recovery" / path.relative_to(ROOT))

    print(f"Wrote {OUTPUT}")
    print(f"Code files: {len(code_files)}")
    print(f"Archive size: {OUTPUT.stat().st_size / 1_000_000:.2f} MB")


if __name__ == "__main__":
    build()
