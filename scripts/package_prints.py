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
BAMBU_NAMES = (
    "Roman Rows - Player Pieces - A1 Mini.3mf",
    "Roman Rows - Board Sticks - A1 Mini.3mf",
)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--include-bambu", action="store_true",
                        help="Include both editable Bambu Studio projects.")
    args = parser.parse_args()

    dist = ROOT / "dist"
    files = [Path("STL") / name for name in STL_NAMES]
    if args.include_bambu:
        files.extend(Path("Bambu Studio") / name for name in BAMBU_NAMES)
    missing = [str(path) for path in files if not (dist / path).is_file()]
    if missing:
        parser.error("Missing files in dist/: " + ", ".join(missing))

    name = "roman-rows-print-files.zip" if args.include_bambu else "roman-rows-stls.zip"
    archive = dist / name
    with ZipFile(archive, mode="w", compression=ZIP_DEFLATED, compresslevel=6) as bundle:
        for path in files:
            bundle.write(dist / path, path)
        bundle.write(ROOT / "docs" / "print-and-fit.md", "Print and Fit.md")
    print(archive)


if __name__ == "__main__":
    main()
