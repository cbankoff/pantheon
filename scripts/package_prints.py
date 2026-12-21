"""Package the tested STLs for a GitHub release."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILENAMES = (
    "board_stick.stl",
    "piece_small.stl",
    "piece_medium.stl",
    "piece_large.stl",
    "plate_4_board_sticks.stl",
    "plate_one_player_9_pieces.stl",
)


def main():
    parts = ROOT / "dist" / "STL"
    missing = [name for name in FILENAMES if not (parts / name).is_file()]
    if missing:
        raise SystemExit("Missing STLs in dist/STL: " + ", ".join(missing))

    archive = ROOT / "dist" / "nesting-tic-tac-toe-stls.zip"
    with ZipFile(archive, mode="w", compression=ZIP_DEFLATED, compresslevel=6) as bundle:
        for name in FILENAMES:
            bundle.write(parts / name, "STL/" + name)
        bundle.write(ROOT / "docs" / "print-and-fit.md", "Print and Fit.md")
    print(archive)


if __name__ == "__main__":
    main()
