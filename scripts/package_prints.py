"""Package the tested Roman Rows print files for a GitHub release."""
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
STL_NAMES = (
    "board_stick.stl",
    "piece_small.stl",
    "piece_medium.stl",
    "piece_large.stl",
    "plate_4_board_sticks.stl",
    "plate_one_player_9_pieces.stl",
)
BAMBU_PROJECT = "Roman Rows - P1S.3mf"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--include-bambu", action="store_true",
                        help="Include the editable three-plate P1S project.")
    args = parser.parse_args()

    dist = ROOT / "dist"
    files = [(dist / "STL" / name, Path("STL") / name) for name in STL_NAMES]
    if args.include_bambu:
        project = dist / "roman-rows-print-files" / BAMBU_PROJECT
        files.insert(0, (project, Path(BAMBU_PROJECT)))
    missing = [str(source.relative_to(dist)) for source, _ in files if not source.is_file()]
    if missing:
        parser.error("Missing files in dist/: " + ", ".join(missing))

    name = "roman-rows-print-files.zip" if args.include_bambu else "roman-rows-stls.zip"
    archive = dist / name
    temporary = archive.with_suffix(".tmp")
    with ZipFile(temporary, mode="w", compression=ZIP_DEFLATED, compresslevel=6) as bundle:
        for source, target in files:
            bundle.write(source, target)
        bundle.write(ROOT / "docs" / "print-and-fit.md", "Print and Fit.md")
    temporary.replace(archive)
    print(archive)


if __name__ == "__main__":
    main()
