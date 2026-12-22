"""Build and verify the three-plate Roman Rows Bambu Studio project."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
REBUILD = ROOT / "dist" / "rebuild"
PROJECT_NAME = "Roman Rows - P1S.3mf"
RECEIPT_NAME = "bambu-build.json"
STL_NAMES = (
    "piece_small.stl",
    "piece_medium.stl",
    "piece_large.stl",
    "plate_one_player_9_pieces.stl",
    "stone_board_lower_slots_up.stl",
    "stone_board_upper_slots_down.stl",
    "plate_2_lower_2_upper_stone_rails.stl",
)
PRINTER = "Bambu Lab P1S 0.4 nozzle"
PROCESS = "0.16mm High Quality @BBL X1C"  # Bambu's shared preset includes the P1S.
FILAMENT = "Bambu PLA Basic @BBL P1S 0.4 nozzle"
BED = "Textured PEI Plate"
PLATES = (
    ("Red Player Pieces", "#D42532", 0.16, 4, "plate_one_player_9_pieces.stl"),
    ("Blue Player Pieces", "#235CCC", 0.16, 4, "plate_one_player_9_pieces.stl"),
    ("Stone Board Rails", "#555555", 0.16, 3, "plate_2_lower_2_upper_stone_rails.stl"),
)
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PRODUCTION = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
NS = {"m": CORE}
ET.register_namespace("", CORE)
ET.register_namespace("p", PRODUCTION)
ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
SETTINGS = "Metadata/project_settings.config"
OBJECTS = "Metadata/model_settings.config"
MODEL = "3D/3dmodel.model"


def file_sha256(path):
    with path.open("rb") as file:
        digest = sha256()
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
        return digest.hexdigest()


def git_source():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    return {"source_commit": git("rev-parse", "HEAD"),
            "source_dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}


def resolve_profile(profiles, group, name):
    path = profiles / group / (name + ".json")
    data = json.loads(path.read_text())
    parent = data.pop("inherits", None)
    merged = resolve_profile(profiles, group, parent) if parent else {}
    for entry in data.pop("include", []):
        template = resolve_profile(profiles, group, entry)
        merged.update((key, val) for key, val in template.items()
                      if key not in ("name", "instantiation", "type", "from"))
    return merged | data


def write_profiles(profiles, work):
    machine = resolve_profile(profiles, "machine", PRINTER)
    process = resolve_profile(profiles, "process", PROCESS)
    process.update(enable_support="0", wall_loops="4", sparse_infill_density="15%",
                   outer_wall_speed=["32"], seam_position="aligned", brim_type="no_brim",
                   enable_prime_tower="0", enable_arc_fitting="0")
    filament = resolve_profile(profiles, "filament", FILAMENT)

    def write(name, data):
        path = work / (name + ".json")
        path.write_text(json.dumps(data))
        return str(path)

    settings = [write("machine", machine), write("process", process)]
    filaments = [write(f"filament-{i}", filament | {"filament_colour": [plate[1]]})
                 for i, plate in enumerate(PLATES, 1)]
    return ";".join(settings), ";".join(filaments)


def metadata(node):
    return {item.get("key"): item.get("value") for item in node.findall("metadata")}


def set_metadata(node, key, value):
    entry = node.find(f"metadata[@key='{key}']")
    if entry is None:
        entry = ET.Element("metadata", key=key)
        node.insert(0, entry)
    entry.set("value", str(value))


def separate_plates(source, destination):
    with ZipFile(source) as native:
        config = json.loads(native.read(SETTINGS))
        config["curr_bed_type"] = BED
        model = ET.fromstring(native.read(MODEL))
        model.find("m:metadata[@name='Title']", NS).text = "Roman Rows"
        objects = ET.fromstring(native.read(OBJECTS))
        old_plates = objects.findall("plate")
        members = {metadata(i)["object_id"]: i for plate in old_plates
                   for i in plate.findall("model_instance")}
        by_filament = {metadata(obj)["extruder"]: obj for obj in objects.findall("object")}
        for plate in old_plates:
            objects.remove(plate)

        # Bambu's workspace lays three 256 mm beds out in two columns, with
        # a 20% gap. Each object sits at the center of its own physical bed.
        centers = ((128, 128), (435.2, 128), (128, -179.2))
        for i, ((name, _, layer, walls, _), (x, y)) in enumerate(zip(PLATES, centers), 1):
            obj = by_filament[str(i)]
            object_id = obj.get("id")
            item = model.find(f"m:build/m:item[@objectid='{object_id}']", NS)
            item.set("transform", f"1 0 0 0 1 0 0 0 1 {x} {y} 0")
            set_metadata(obj, "name", name)
            if i == 3:
                set_metadata(obj, "layer_height", layer)
                set_metadata(obj, "wall_loops", walls)
            plate = deepcopy(old_plates[-1])
            for child in list(plate):
                if child.tag == "model_instance" or child.get("key", "").endswith("_file"):
                    plate.remove(child)
            set_metadata(plate, "plater_id", i)
            set_metadata(plate, "plater_name", name)
            plate.append(members[object_id])
            objects.insert(len(objects)-1, plate)

        def xml(node):
            return ET.tostring(node, encoding="utf-8", xml_declaration=True)

        replacements = {
            SETTINGS: json.dumps(config, indent=2),
            OBJECTS: xml(objects),
            MODEL: xml(model),
            "Metadata/filament_sequence.json": json.dumps({
                f"plate_{i}": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}
                for i in range(1, len(PLATES) + 1)
            }),
        }
        with ZipFile(destination, "w", ZIP_DEFLATED) as project:
            for name in native.namelist():
                # Bambu Studio recreates previews for the updated layout.
                if name.startswith("Metadata/") and name.endswith(".png"):
                    continue
                project.writestr(name, replacements[name] if name in replacements else native.read(name))


def inspect_project(path):
    with ZipFile(path) as project:
        config = json.loads(project.read(SETTINGS))
        model = ET.fromstring(project.read(MODEL))
        app = model.find("m:metadata[@name='Application']", NS).text
        objects = ET.fromstring(project.read(OBJECTS))
    if (config["printer_settings_id"], config["curr_bed_type"], config["enable_support"]) != (
        PRINTER, BED, "0"
    ):
        raise ValueError("Saved P1S printer, bed, or support setting differs from the recipe.")
    if len(objects.findall("plate")) != len(PLATES):
        raise ValueError("The saved project does not have three plates.")
    by_id = {obj.get("id"): metadata(obj) for obj in objects.findall("object")}
    saved = []
    for i, (plate, (name, color, layer, walls, _)) in enumerate(zip(objects.findall("plate"), PLATES), 1):
        members = plate.findall("model_instance")
        if len(members) != 1:
            raise ValueError(f"{name} must have one STL layout.")
        obj = by_id[metadata(members[0])["object_id"]]
        actual = (metadata(plate)["plater_name"], int(obj["extruder"]),
                  config["filament_colour"][i-1], float(obj.get("layer_height", config["layer_height"])),
                  int(obj.get("wall_loops", config["wall_loops"])))
        if actual != (name, i, color, layer, walls):
            raise ValueError(f"Unexpected saved settings on plate {i}: {actual}")
        saved.append({"plate": i, "name": name, "color": color, "layer_height_mm": layer, "walls": walls})
    return {"bambu_studio": app, "printer": config["printer_settings_id"],
            "nozzle_mm": float(config["nozzle_diameter"][0]),
            "bed": config["curr_bed_type"], "process_preset": config["print_settings_id"],
            "filament_presets": config["filament_settings_id"],
            "supports": False, "plates": saved}


def verify_slices(folder):
    result = json.loads((folder / "result.json").read_text())
    sliced = result["sliced_plates"]
    if result["return_code"] != 0 or len(sliced) != len(PLATES):
        raise ValueError("Bambu Studio did not slice all three plates.")
    for i, (outcome, (name, _, layer, _, _)) in enumerate(zip(sliced, PLATES), 1):
        if (outcome["warning_message"] or [p["name"] for p in outcome["objects"]] != [name]
                or [p["id"] for p in outcome["filaments"]] != [i]
                or any("support" in feature.lower() for feature in outcome["feature_type_times"])):
            raise ValueError(f"{name} sliced with unexpected settings: {outcome}")
        heights = []
        layer_start = False
        with (folder / f"plate_{i}.gcode").open() as toolpaths:
            for line in toolpaths:
                if line.startswith("; CHANGE_LAYER"):
                    layer_start = True
                elif layer_start and line.startswith("; LAYER_HEIGHT:"):
                    heights.append(float(line.split(":", 1)[1]))
                    layer_start = False
        if len(heights) < 2 or any(abs(h-layer) > 0.001 for h in heights[1:]):
            raise ValueError(f"{name} did not use {layer} mm layers after the first layer.")
        print(f"Verified {name}: {len(heights)} layers, {layer:.2f} mm, filament {i}, supports off.")


def build(studio, profiles, stls, output):
    source = git_source()
    inputs = {name: file_sha256(stls / name) for name in STL_NAMES}
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="roman-rows-bambu-") as scratch:
        work = Path(scratch)
        settings, filaments = write_profiles(profiles, work)

        def run(*args, arrange=False, folder=work):
            folder.mkdir(exist_ok=True)
            subprocess.run([str(studio), "--debug", "2", "--datadir", str(work / "data"),
                            "--orient=0", f"--arrange={int(arrange)}",
                            "--outputdir", str(folder), *args], cwd=work, check=True)

        native = work / "native.3mf"
        run("--load-settings", settings, "--load-filaments", filaments,
            "--load-filament-ids", "1,2,3", "--export-3mf", native.name,
            *(str(stls / p[4]) for p in PLATES), arrange=True)
        arranged = work / "arranged.3mf"
        separate_plates(native, arranged)
        final = work / PROJECT_NAME
        run("--export-3mf", final.name, str(arranged))
        profile = inspect_project(final)
        verification = work / "slices"
        run("--slice=0", str(final), folder=verification)
        verify_slices(verification)
        receipt = source | {"stl_sha256": inputs, "project_sha256": file_sha256(final),
                            "printer_profile": profile, "verified_plates": len(PLATES)}
        copyfile(final, output / PROJECT_NAME)
        (output / RECEIPT_NAME).write_text(json.dumps(receipt, indent=2) + "\n")
    print(output / PROJECT_NAME)
    print(output / RECEIPT_NAME)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--bambu-studio", type=Path,
                        default=Path("/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"))
    parser.add_argument("--profiles", type=Path, help="Path to Bambu Studio's profiles/BBL folder.")
    parser.add_argument("--stl-dir", type=Path, default=REBUILD / "STL")
    parser.add_argument("--output-dir", type=Path, default=REBUILD)
    args = parser.parse_args()
    studio = args.bambu_studio.resolve()
    profiles = (args.profiles or studio.parent.parent / "Resources" / "profiles" / "BBL").resolve()
    try:
        build(studio, profiles, args.stl_dir.resolve(), args.output_dir.resolve())
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Could not build the Bambu Studio project: {exc}\n")


if __name__ == "__main__":
    main()
