"""Regenerate with Blender 5.2: Blender -b --factory-startup -P build_set.py."""
from math import ceil, cos, pi, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

OUTPUT = Path(__file__).resolve().parents[1] / "dist" / "template-build"
PIECES = (("small", 10, 12, 22), ("medium", 14, 16, 32), ("large", 18, 20, 40))
WALL = 2.8
GROOVE_DEPTH = 0.8
FOOT_CHAMFER = 0.6
RING_STEP = 0.2
SEGMENTS_PER_GROOVE = 12
DOME_RINGS = 28
STICK_LENGTH = 140
STICK_WIDTH = 8
STICK_HEIGHT = 8
JOINT_CLEARANCE = 0.35
PITCH = 48
END_CHAMFER = 1
WELD_DISTANCE = 0.001
PLAYER_PLATE_NAME = "plate_one_player_9_pieces"
PIECE_COLUMNS = (-40, 0, 40)
PIECE_ROWS = {"small": -32, "medium": -4, "large": 32}
RESERVE_GAP = 5
RESERVE_ROWS = (-40, 0, 40)
BOARD_PLATE_X = 144
# Columns run small to large from the board outward. Within each column, the
# three slots run front to back; board coordinates mark played pieces.
MIDGAME = {
    "Ocean": {"small": [(0, 0), None, (48, 48)], "medium": [None, None, (0, -48)],
              "large": [(0, 0), None, None]},
    "Paprika": {"small": [None, None, (48, -48)], "medium": [(0, 0), None, (-48, 0)],
                "large": [(-48, 48), None, None]},
}

def units(scene):
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.unit_settings.scale_length = 0.001


def collection(parent, name):
    result = bpy.data.collections.new(name)
    parent.children.link(result)
    return result


def mesh_object(name, vertices, faces, target):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    target.objects.link(obj)
    recalculate(obj, weld=False)
    return obj


def recalculate(obj, weld=True):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if weld:
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=WELD_DISTANCE)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def bullet_solid(name, segments, height, radius, target, grooves=0):
    angles = [2 * pi * i / segments for i in range(segments)]
    if grooves:
        # Include the band's exact start, center and end in the 0.2 mm sampling.
        stations = [FOOT_CHAMFER, height * 0.1, height * 0.5, height * 0.9, height]
        heights = [FOOT_CHAMFER]
        for start, end in zip(stations, stations[1:]):
            count = ceil((end - start) / RING_STEP - 1e-9)
            heights.extend(start + (end - start) * i / count for i in range(1, count + 1))
        rings = [(0, radius - FOOT_CHAMFER, 0)]
        for z in heights:
            u = z / height
            envelope = sin(pi * (u - 0.1) / 0.8) ** 2 if 0.1 < u < 0.9 else 0
            rings.append((z, radius, GROOVE_DEPTH * envelope))
    else:
        rings = [(-1, radius, 0), (height, radius, 0)]

    for i in range(1, DOME_RINGS):
        latitude = pi * i / (2 * DOME_RINGS)
        rings.append((height + radius * sin(latitude), radius * cos(latitude), 0))

    wave = [0.5 + 0.5 * cos(grooves * angle) for angle in angles]
    vertices = []
    for z, ring_radius, depth in rings:
        for angle, amplitude in zip(angles, wave):
            r = ring_radius - depth * amplitude
            vertices.append((r * cos(angle), r * sin(angle), z))

    faces = [tuple(reversed(range(segments)))]
    for row in range(len(rings) - 1):
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((row * segments + i, row * segments + j,
                          (row + 1) * segments + j, (row + 1) * segments + i))
    pole = len(vertices)
    vertices.append((0, 0, height + radius))
    last = pole - segments
    for i in range(segments):
        faces.append((last + i, last + (i + 1) % segments, pole))
    return mesh_object(name, vertices, faces, target)


def exact_boolean(obj, cutter, operation):
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new("Exact " + operation.lower(), "BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def discard(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def finish_piece(size, radius, height, grooves, target):
    name = "piece_" + size
    segments = grooves * SEGMENTS_PER_GROOVE
    obj = bullet_solid(name, segments, height, radius, target, grooves)
    cutter = bullet_solid("Cavity cutter", segments, height, radius - WALL, target)
    exact_boolean(obj, cutter, "DIFFERENCE")
    discard(cutter)
    recalculate(obj)
    for face in obj.data.polygons:
        face.use_smooth = abs(face.normal.z) < 0.99999
    # Preserve a crisp break at the bed and at the two edges of the foot chamfer.
    points = obj.data.vertices
    for edge in obj.data.edges:
        za, zb = (points[index].co.z for index in edge.vertices)
        edge.use_edge_sharp = abs(za - zb) < 1e-6 and (
            abs(za) < 1e-6 or abs(za - FOOT_CHAMFER) < 1e-6)
    obj["Outside diameter (mm)"] = 2 * radius
    obj["Overall height (mm)"] = height + radius
    obj["Nominal shell thickness (mm)"] = WALL
    obj["Minimum grip thickness (mm)"] = round(WALL - GROOVE_DEPTH, 3)
    obj["Grooves"] = grooves
    return obj


def prism(name, outline, bottom, top, target):
    n = len(outline)
    vertices = [(x, y, z) for z in (bottom, top) for x, y in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    return mesh_object(name, vertices, faces, target)


def finish_stick(target):
    x, y, c = STICK_LENGTH / 2, STICK_WIDTH / 2, END_CHAMFER
    outline = [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c),
               (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]
    obj = prism("board_stick", outline, 0, STICK_HEIGHT, target)
    half_notch = (STICK_WIDTH + JOINT_CLEARANCE) / 2
    for center in (-PITCH / 2, PITCH / 2):
        a, b, depth = center - half_notch, center + half_notch, y + 1
        cutter = prism("Lap cutter", [(a, -depth), (b, -depth), (b, depth), (a, depth)],
                       STICK_HEIGHT / 2, STICK_HEIGHT + 1, target)
        exact_boolean(obj, cutter, "DIFFERENCE")
        discard(cutter)
    recalculate(obj)
    obj["Notch width (mm)"] = STICK_WIDTH + JOINT_CLEARANCE
    obj["Notch depth (mm)"] = STICK_HEIGHT / 2
    obj["Cell pitch (mm)"] = PITCH
    return obj


def instance(source, name, target, position, material=None, transform=None):
    obj = source.copy()
    obj.name = name
    target.objects.link(obj)
    obj.location = position
    if transform is not None:
        obj.data = source.data.copy()
        obj.data.transform(transform)
    if material is not None:
        obj.material_slots[0].link = "OBJECT"
        obj.material_slots[0].material = material
    return obj


def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def export_stl(filename, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    # STL has no unit tag. Coordinates are already millimeters, so avoid
    # Blender's optional conversion to meters using scene scale 0.001.
    bpy.ops.wm.stl_export(filepath=str(OUTPUT / "STL" / (filename + ".stl")),
                         export_selected_objects=True, apply_modifiers=True,
                         use_scene_unit=False, global_scale=1.0,
                         forward_axis="Y", up_axis="Z")


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def camera(name, target_collection, location, aim, span):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = span
    data.clip_end = 1500
    obj = bpy.data.objects.new(name, data)
    target_collection.objects.link(obj)
    obj.location = location
    point_at(obj, aim)
    return obj


def light(name, target, position, aim, energy, size, color):
    data = bpy.data.lights.new(name, type="AREA")
    data.energy, data.shape, data.size, data.color = energy, "DISK", size, color
    obj = bpy.data.objects.new(name, data)
    target.objects.link(obj)
    obj.location = position
    point_at(obj, aim)


def midgame_locations():
    positions = {}
    columns = {}
    edge = STICK_LENGTH / 2 + RESERVE_GAP
    for size, radius, _, _ in PIECES:
        columns[size] = edge + radius
        edge += 2 * radius + RESERVE_GAP
    for player, sizes in MIDGAME.items():
        side = -1 if player == "Ocean" else 1
        for size, slots in sizes.items():
            for i, (y, board_position) in enumerate(zip(RESERVE_ROWS, slots), 1):
                positions[(player, size, i)] = (
                    board_position if board_position is not None else (side * columns[size], y))
    return positions


def layout_player_plate(entries, player_plate):
    for size, y in PIECE_ROWS.items():
        source = entries[size]
        source.location = (PIECE_COLUMNS[0], y, 0)
        for i, x in enumerate(PIECE_COLUMNS[1:], 2):
            name = f"piece_{size}_{i:02}"
            obj = player_plate.objects.get(name)
            if obj is None:
                instance(source, name, player_plate, (x, y, 0))
            else:
                obj.location = (x, y, 0)


def setup_preview(scene, target, entries, stick, amber, clay, blue):
    board = collection(target, "Half-lap grid")
    for i, y in enumerate((-PITCH / 2, PITCH / 2), 1):
        instance(stick, f"Rail {i} • slots up", board, (0, y, 0), amber)
    flip = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, -1, STICK_HEIGHT), (0, 0, 0, 1)))
    for i, x in enumerate((-PITCH / 2, PITCH / 2), 3):
        instance(stick, f"Rail {i} • slots down", board, (x, 0, 0), amber, flip)
    players = {name: collection(target, name) for name in ("Ocean", "Paprika")}
    for (player, size, i), (x, y) in midgame_locations().items():
        obj = instance(entries[size], f"{player} • {size} {i}", players[player],
                       (x, y, 0), blue if player == "Ocean" else clay)
        if (x, y) == (0, 0):
            obj["Center cell"] = "Top of stack" if size == "large" else "Covered piece"

    studio = collection(scene.collection, "Studio • preview only")
    floor = mesh_object("Backdrop", [(-1200, -1200, -0.025), (1200, -1200, -0.025),
                                     (1200, 1200, -0.025), (-1200, 1200, -0.025)],
                        [(0, 1, 2, 3)], studio)
    floor.data.materials.append(material("Warm paper", (0.66, 0.62, 0.51), 0.83))
    floor.hide_set(True)
    scene.camera = camera("Product camera", studio, (100, -220, 315), (0, 0, 9), 345)
    camera("Reference • overhead layout", studio, (0, -24, 320), (0, 0, 8), 330)
    light("Key", studio, (-155, -115, 245), (0, 0, 4), 2450000, 180, (1, 0.87, 0.73))
    light("Fill", studio, (150, -24, 165), (0, 0, 5), 900000, 140, (0.78, 0.88, 1))
    light("Rim", studio, (45, 164, 220), (0, 0, 8), 2000000, 110, (1, 0.96, 0.86))
    for obj in studio.objects:
        obj.hide_set(True)

    scene.world = bpy.data.worlds.new("Studio ambient")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.48, 0.55, 0.69, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.28
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 20
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 1120
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUTPUT / "Preview.png")


def main():
    (OUTPUT / "STL").mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    plates = bpy.context.scene
    plates.name = "Print Plates"
    units(plates)
    root = collection(plates.collection, "Print Plates")
    player_plate = collection(root, PLAYER_PLATE_NAME)
    board_plate = collection(root, "plate_4_board_sticks")
    neutral = material("Print parts", (0.32, 0.38, 0.43), 0.4)
    amber = material("Black PLA • board", (0.007, 0.007, 0.0085), 0.38)
    clay = material("Red • player two", (0.558, 0.019, 0.033), 0.43)
    blue = material("Blue • player one", (0.009, 0.105, 0.418), 0.43)
    entries = {}
    for size, radius, height, grooves in PIECES:
        obj = finish_piece(size, radius, height, grooves, player_plate)
        obj.data.materials.append(neutral)
        entries[size] = obj
        export_stl(obj.name, [obj])
    stick = finish_stick(board_plate)
    stick.data.materials.append(neutral)
    export_stl(stick.name, [stick])

    layout_player_plate(entries, player_plate)
    stick.location = (0, -18, 0)
    for i, y in enumerate((-6, 6, 18), 2):
        instance(stick, f"board_stick_{i:02}", board_plate, (0, y, 0))
    export_stl(player_plate.name, player_plate.objects)
    export_stl(board_plate.name, board_plate.objects)
    # Place the layouts beside each other for the source scene. STL files retain
    # the individual, centered layouts.
    for obj in board_plate.objects:
        obj.location.x += BOARD_PLATE_X
    bpy.ops.object.select_all(action="DESELECT")

    assembly = bpy.data.scenes.new("Assembled Preview")
    units(assembly)
    bpy.context.window.scene = assembly
    preview = collection(assembly.collection, "Assembled Preview")
    setup_preview(assembly, preview, entries, stick, amber, clay, blue)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.clip_end = 2000
                space.overlay.show_floor = False
                space.overlay.show_axis_x = space.overlay.show_axis_y = False
                space.overlay.show_face_orientation = True
                space.shading.color_type = "MATERIAL"
                space.region_3d.view_rotation = assembly.camera.rotation_euler.to_quaternion()
                space.region_3d.view_distance = 275
                space.region_3d.view_location = (24, 0, 10)
                space.region_3d.view_perspective = "ORTHO"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / "Nesting Tic-Tac-Toe.blend"), compress=True)
    if "--render-preview" in sys.argv:
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
