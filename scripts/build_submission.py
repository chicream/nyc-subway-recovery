"""Create a clean code submission archive with deterministic exclusions."""

from __future__ import annotations

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {
    ".git", ".idea", ".pytest_cache", ".venv", "__pycache__",
    "data/raw", "dist", "work",
}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".DS_Store"}


def is_included(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    parts = relative.parts
    for excluded in EXCLUDED_DIRS:
        excluded_parts = tuple(Path(excluded).parts)
        if parts[: len(excluded_parts)] == excluded_parts:
            return False
    return path.suffix not in EXCLUDED_SUFFIXES and path.name != ".DS_Store"


def build(output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(
        path for path in ROOT.rglob("*")
        if path.is_file() and is_included(path) and path.resolve() != output.resolve()
    )
    prefix = "nyc-subway-recovery"
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            archive.write(path, Path(prefix) / path.relative_to(ROOT))
    print(f"Wrote {output} with {len(files)} files ({output.stat().st_size / 1_000_000:.2f} MB)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", type=Path,
        default=ROOT / "dist" / "nyc-subway-recovery-submission.zip",
    )
    build(parser.parse_args().output)
