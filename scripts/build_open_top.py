"""Regenerate the approved geometry from models/studio-template.blend."""
import importlib.util
from math import ceil, cos, pi, radians, sin, sqrt, tan
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

SCRIPTS = Path(__file__).resolve().parent
OUTPUT = SCRIPTS.parent / "dist" / "rebuild"
SOURCE = SCRIPTS / "build_set.py"
SPECS = (("small", 18, 20, 40), ("medium", 22, 24, 50), ("large", 26, 28, 58))
PITCH = 64
PIECE_X = (-56, 0, 56)
PIECE_Y = {"small": -50, "medium": -6, "large": 46}
RESERVE_PITCH = 56
SECTIONS = 22
SHOULDER_LIMIT = radians(42)
INNER_BLEND_RADIUS = 4.2
ROOF_SKIN = 3.1
TOP_OPENINGS = {"small": 10, "medium": 13, "large": 16}
BOARD_OFFSET_X = 162


def original_helpers():
    spec = importlib.util.spec_from_file_location("closed_set_helpers", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.OUTPUT = OUTPUT
    module.PITCH = PITCH
    return module


build = original_helpers()


def cutter_mesh(size, radius, height, rim_z, segments, target):
    hole = TOP_OPENINGS[size] / 2
    cavity = radius - build.WALL
    limit = SHOULDER_LIMIT
    blend = INNER_BLEND_RADIUS
    # Above the tapered interior roof, the cutter is a straight cylinder
    # that crosses the regular hemisphere without altering its profile.
    throat_z = rim_z - ROOF_SKIN
    shoulder_r = cavity - blend * (1 - cos(limit))
    shoulder_z = throat_z - (shoulder_r - hole) / tan(limit) - blend * sin(limit)
    profile = [(-1, cavity), (shoulder_z, cavity)]
    for i in range(1, SECTIONS + 1):
        angle = limit * i / SECTIONS
        profile.append((shoulder_z + blend * sin(angle),
                        cavity - blend * (1 - cos(angle))))
    bend_end = profile[-1][0]
    cone_steps = ceil((throat_z - bend_end) / 1.4)
    for i in range(1, cone_steps + 1):
        t = i / cone_steps
        profile.append((bend_end + t * (throat_z - bend_end), shoulder_r + t * (hole - shoulder_r)))
    profile.append((height + radius + 2, hole))
    angles = [2 * pi * i / segments for i in range(segments)]
    vertices = [(r * cos(t), r * sin(t), z) for z, r in profile for t in angles]
    faces = [tuple(reversed(range(segments)))]
    for row in range(len(profile) - 1):
        current = row * segments
        next_row = (row + 1) * segments
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((current + i, current + j, next_row + j, next_row + i))
    last = (len(profile) - 1) * segments
    faces.append(tuple(range(last, last + segments)))
    return build.mesh_object("Open Top • Exact cutter", vertices, faces, target)


def ring_shell(size, radius, height, grooves, target):
    segments = grooves * build.SEGMENTS_PER_GROOVE
    opening_radius = TOP_OPENINGS[size] / 2
    rim_z = height + sqrt(radius ** 2 - opening_radius ** 2)
    obj = build.bullet_solid("Open Top • " + size, segments, height, radius, target, grooves)
    cutter = cutter_mesh(size, radius, height, rim_z, segments, target)
    build.exact_boolean(obj, cutter, "DIFFERENCE")
    build.discard(cutter)
    build.recalculate(obj)
    for face in obj.data.polygons:
        face.use_smooth = abs(face.normal.z) < 0.99999
    # Match the two endpoints rather than a theoretical latitude, since the
    # Exact cut intersects the polygonal surface between sampled latitudes.
    crown_z = max(v.co.z for v in obj.data.vertices)
    for edge in obj.data.edges:
        a, b = (obj.data.vertices[i].co.z for i in edge.vertices)
        edge.use_edge_sharp = any(
            abs(a-z) < tol and abs(b-z) < tol
            for z, tol in ((0, 1e-5), (build.FOOT_CHAMFER, 1e-5), (crown_z, 0.025))
        )
    obj["Outside diameter (mm)"] = 2 * radius
    obj["Overall height (mm)"] = round(crown_z, 3)
    obj["Vertical opening diameter (mm)"] = TOP_OPENINGS[size]
    obj["Nominal straight wall (mm)"] = build.WALL
    obj["Minimum grip wall (mm)"] = round(build.WALL - build.GROOVE_DEPTH, 3)
    obj["Maximum inside overhang from vertical (degrees)"] = 42
    return obj


def replace_geometry(obj, data):
    old_slots = [slot.material for slot in obj.material_slots]
    obj.data = data
    for slot, mat in zip(obj.material_slots, old_slots):
        slot.link = "OBJECT"
        slot.material = mat


def change_layout(entries, straight_rail):
    entries["small"].data.materials.append(bpy.data.objects["piece_small"].data.materials[0])
    entries["medium"].data.materials.append(entries["small"].data.materials[0])
    entries["large"].data.materials.append(entries["small"].data.materials[0])
    straight_rail.data.materials.append(bpy.data.objects["board_stick"].data.materials[0])
    player = bpy.data.collections[build.PLAYER_PLATE_NAME]
    board = bpy.data.collections["plate_4_board_sticks"]
    for size, template in entries.items():
        for i, x in enumerate(PIECE_X, 1):
            name = "piece_" + size + ("" if i == 1 else f"_{i:02}")
            obj = player.objects[name]
            replace_geometry(obj, template.data)
            obj.location = (x, PIECE_Y[size], 0)
            for key in list(obj.keys()):
                del obj[key]
            for key, value in template.items():
                obj[key] = value
        build.export_stl("piece_" + size, [template])
    build.export_stl(player.name, player.objects)
    for i, y in enumerate((-18, -6, 6, 18), 1):
        obj = board.objects["board_stick" if i == 1 else f"board_stick_{i:02}"]
        replace_geometry(obj, straight_rail.data)
        obj.location = (0, y, 0)
        for key, value in straight_rail.items():
            obj[key] = value
    build.export_stl("board_stick", [straight_rail])
    build.export_stl(board.name, board.objects)
    for obj in board.objects:
        obj.location.x += BOARD_OFFSET_X


def clear_reserve_pieces(positions):
    """Shift both reserve grids just enough to clear all played pieces."""
    radii = {size: radius for size, radius, _, _ in SPECS}
    played = [(x, y, radii[size]) for (_, size, _), (x, y) in positions.items()
              if abs(x) <= PITCH]
    reserve_shift = 0
    for (_, size, _), (x, y) in positions.items():
        if abs(x) <= PITCH:
            continue
        side = -1 if x < 0 else 1
        for played_x, played_y, played_radius in played:
            separation = radii[size] + played_radius + build.RESERVE_GAP
            offset = abs(y - played_y)
            if offset < separation:
                needed_x = side * played_x + sqrt(separation**2 - offset**2)
                reserve_shift = max(reserve_shift, needed_x - abs(x))
    return {key: (x + (-reserve_shift if x < 0 else reserve_shift), y)
            if abs(x) > PITCH else (x, y) for key, (x, y) in positions.items()}


def change_assembly(entries, straight_rail):
    rails = bpy.data.collections["Half-lap grid"]
    flip = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, -1, build.STICK_HEIGHT), (0, 0, 0, 1)))
    crossed = straight_rail.data.copy()
    crossed.name = "Open Top • Crossed rail"
    crossed.transform(flip)
    for i, y in enumerate((-PITCH/2, PITCH/2), 1):
        rail = rails.objects[f"Rail {i} • slots up"]
        replace_geometry(rail, straight_rail.data)
        rail.location = (0, y, 0)
    for i, x in enumerate((-PITCH/2, PITCH/2), 3):
        rail = rails.objects[f"Rail {i} • slots down"]
        replace_geometry(rail, crossed)
        rail.location = (x, 0, 0)

    build.PIECES = SPECS
    build.RESERVE_ROWS = (-RESERVE_PITCH, 0, RESERVE_PITCH)
    build.MIDGAME = {
        player: {size: [None if point is None else tuple(v * PITCH/48 for v in point)
                         for point in slots] for size, slots in sizes.items()}
        for player, sizes in build.MIDGAME.items()
    }
    for (player, size, i), (x, y) in clear_reserve_pieces(build.midgame_locations()).items():
        obj = bpy.data.collections[player].objects[f"{player} • {size} {i}"]
        replace_geometry(obj, entries[size].data)
        obj.location = (x, y, 0)


def reframe_assembly(scene):
    bpy.context.view_layer.update()
    game = bpy.data.collections["Assembled Preview"].all_objects
    corners = [obj.matrix_world @ Vector(co) for obj in game for co in obj.bound_box]
    for cam in scene.objects:
        if cam.type != "CAMERA" or cam.name == "Kid POV • Board Detail":
            continue
        projected = [world_to_camera_view(scene, cam, corner) for corner in corners]
        x, y = [v.x for v in projected], [v.y for v in projected]
        factor = min(0.86 / (max(x)-min(x)), 0.84 / (max(y)-min(y)), 1)
        if cam.data.type == "ORTHO":
            cam.data.ortho_scale /= factor
        else:
            cam.data.lens *= factor


def add_nesting_inspection(assembly, entries):
    scene = bpy.data.scenes.new("Nesting Inspection")
    build.units(scene)
    group = build.collection(scene.collection, "Three nested shells")
    source = bpy.data.collections["Assembled Preview"].all_objects
    blue = source["Ocean • large 2"].material_slots[0].material
    red = source["Paprika • medium 2"].material_slots[0].material
    for size, material in (("small", blue), ("medium", red), ("large", blue)):
        build.instance(entries[size], "Nested " + size.title(), group, (0, 0, 0), material)
    scene.world = assembly.world
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 18
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 680
    scene.render.resolution_y = 680
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = True
    scene.render.filepath = "//nested-openings.png"
    tree = bpy.data.node_groups.new("Nesting inspection over white", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers = tree.nodes.new("CompositorNodeRLayers")
    layers.scene = scene
    white = tree.nodes.new("CompositorNodeAlphaOver")
    white.inputs["Background"].default_value = (1, 1, 1, 1)
    tree.links.new(layers.outputs["Image"], white.inputs["Foreground"])
    output = tree.nodes.new("NodeGroupOutput")
    tree.links.new(white.outputs["Image"], output.inputs["Image"])
    scene.view_settings.view_transform = "Standard"
    studio = build.collection(scene.collection, "Inspection lighting")
    perspective = build.camera("Nested from above", studio, (0, 0, 160), (0, 0, 12), 65)
    perspective.rotation_euler = (0, 0, 0)
    scene.camera = perspective
    build.camera("Oculus detail", studio, (60, -82, 116), (0, 0, 25), 66)
    build.light("Inspection key", studio, (-44, -40, 104), (0, 0, 22), 190000, 64,
                (1, 0.99, 0.985))
    build.light("Inspection fill", studio, (42, 20, 82), (0, 0, 13), 85000, 65, (1, 1, 1))
    return scene


def main():
    (OUTPUT / "STL").mkdir(parents=True, exist_ok=True)
    plates = bpy.data.scenes["Print Plates"]
    assembly = bpy.data.scenes["Assembled Preview"]
    bpy.context.window.scene = plates
    work = build.collection(plates.collection, "Temporary geometry sources")
    entries = {size: ring_shell(size, radius, height, grooves, work)
               for size, radius, height, grooves in SPECS}
    straight_rail = build.finish_stick(work)
    bpy.context.view_layer.update()
    change_layout(entries, straight_rail)
    bpy.context.window.scene = assembly
    change_assembly(entries, straight_rail)
    reframe_assembly(assembly)
    inspection = add_nesting_inspection(assembly, entries)
    for obj in list(work.objects):
        build.discard(obj)
    bpy.data.collections.remove(work)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    assembly.render.filepath = "//midgame.png"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / "nesting-tic-tac-toe.blend"), compress=True)
    if "--inspection" in sys.argv:
        bpy.context.window.scene = inspection
        bpy.ops.render.render(write_still=True)
        inspection.camera = inspection.objects["Oculus detail"]
        inspection.render.filepath = "//oculus-detail.png"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
