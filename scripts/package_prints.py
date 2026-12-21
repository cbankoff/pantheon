"""Package the tested Roman Rows print files for a GitHub release."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
from shutil import copyfileobj
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_bambu_project import (
    PLATES, PROJECT_NAME, REBUILD, RECEIPT_NAME, ROOT, STL_NAMES,
    file_sha256, git_source,
)


def release_receipt():
    receipt = json.loads((REBUILD / RECEIPT_NAME).read_text())
    source = git_source()
    if source["source_dirty"] or receipt["source_dirty"]:
        raise ValueError("Build and package from a clean source commit.")
    if receipt["source_commit"] != source["source_commit"]:
        raise ValueError("The Bambu project was built at a different commit. Rebuild it at HEAD.")
    if receipt["verified_plates"] != len(PLATES):
        raise ValueError("The Bambu build receipt does not verify all three plates.")
    for name in STL_NAMES:
        if file_sha256(REBUILD / "STL" / name) != receipt["stl_sha256"][name]:
            raise ValueError(f"{name} changed since the Bambu project was verified.")
    if file_sha256(REBUILD / PROJECT_NAME) != receipt["project_sha256"]:
        raise ValueError("The Bambu project changed since verification. Rebuild it before packaging.")
    return receipt


def write_archive(archive, files):
    temporary = archive.with_suffix(".tmp")
    with ZipFile(temporary, mode="w") as bundle:
        for source, target in files:
            # Keep filesystem times and permissions out of release ZIPs.
            entry = ZipInfo(target.as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            with source.open("rb") as data, bundle.open(entry, "w") as member:
                copyfileobj(data, member)
    temporary.replace(archive)


def record_release(archive, version, receipt):
    checksum = file_sha256(archive)
    checksum_file = archive.with_suffix(".zip.sha256")
    checksum_file.write_text(f"{checksum}  {archive.name}\n")
    manifest = archive.with_name(archive.stem + "-manifest.json")
    manifest.write_text(json.dumps({
        "version": version,
        "source_commit": receipt["source_commit"],
        "printer_profile": receipt["printer_profile"],
        "verified_plates": receipt["verified_plates"],
        "artifact": {"filename": archive.name, "bytes": archive.stat().st_size, "sha256": checksum},
        "bambu_project_sha256": receipt["project_sha256"],
        "stl_sha256": receipt["stl_sha256"],
    }, indent=2) + "\n")
    print(checksum_file)
    print(manifest)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--include-bambu", action="store_true",
                        help="Include the editable three-plate P1S project.")
    parser.add_argument("--version", metavar="vMAJOR.MINOR.PATCH",
                        help="Package a verified dist/rebuild build and write release provenance.")
    args = parser.parse_args()
    if args.version and not re.fullmatch(r"v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", args.version):
        parser.error("Use a release version such as v0.1.0.")
    if args.version and not args.include_bambu:
        parser.error("--version requires --include-bambu for a verified P1S release.")

    dist = ROOT / "dist"
    inputs = REBUILD if args.version else dist
    files = [(inputs / "STL" / name, Path("STL") / name) for name in STL_NAMES]
    if args.include_bambu:
        project_root = REBUILD if args.version else dist / "roman-rows-print-files"
        files.insert(0, (project_root / PROJECT_NAME, Path(PROJECT_NAME)))
    files.append((ROOT / "docs" / "print-and-fit.md", Path("Print and Fit.md")))
    missing = [str(source.relative_to(ROOT)) for source, _ in files if not source.is_file()]
    if missing:
        parser.error("Missing files: " + ", ".join(missing))

    try:
        receipt = release_receipt() if args.version else None
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    if args.version:
        name = f"roman-rows-{args.version}.zip"
    else:
        name = "roman-rows-print-files.zip" if args.include_bambu else "roman-rows-stls.zip"
    archive = dist / name
    write_archive(archive, files)
    print(archive)
    if receipt:
        record_release(archive, args.version, receipt)


if __name__ == "__main__":
    main()
