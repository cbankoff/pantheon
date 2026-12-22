"""Build an optional stacked-stone board using the Roman Rows studio file."""
from bisect import bisect_right
from math import atan, degrees, pi, sin
from pathlib import Path
from random import Random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

import importlib.util
SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
OUTPUT = ROOT / "dist" / "stone-board" / "p1s-240mm"
SOURCE_PITCH = 64
SOURCE_LENGTH = 140
PITCH = 100
LENGTH = 240
WIDTH = HEIGHT = 14
PLATE_ROW_SPACING = WIDTH + 6
CROWN_ROWS = (-1, -.86, -.64, -.43, -.23, 0, .23, .43, .64, .86, 1)
spec = importlib.util.spec_from_file_location("roman_rows_helpers", SCRIPTS / "build_set.py")
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
helpers.OUTPUT = OUTPUT
NOTCH_WIDTH = WIDTH + helpers.JOINT_CLEARANCE
JOINT_WALL_HEIGHT = 3.25
JOINT_ROOF_SLOPE = 1.08
JOINT_VERTICAL_CLEARANCE = .25


def ease(t):
    t = max(0., min(1., t))
    return t*t*(3-2*t)


class StoneCourse:
    def __init__(self, seed, start_width):
        rng = Random(seed)
        self.edges = [-70., -70. + start_width]
        while self.edges[-1] + 13 < 70:
            self.edges.append(self.edges[-1] + rng.uniform(7.1, 12.0))
        self.edges.append(70.)
        self.stones = [(rng.uniform(.06, .40), rng.uniform(.12, .98), rng.randrange(5))
                       for _ in self.edges[:-1]]

    def at(self, x):
        index = min(len(self.stones)-1, bisect_right(self.edges, x)-1)
        setback, rise, tone = self.stones[index]
        left, right = self.edges[index:index+2]
        edge_factor = 1.
        seam = 0.
        for edge in (left, right):
            if abs(edge) != 70:
                distance = abs(x-edge)
                edge_factor *= ease(distance/.63)
                seam = max(seam, 1-ease((distance-.11)/.53))
        return setback * edge_factor, rise * edge_factor, seam, tone


def keepout(x):
    # The mating surfaces stay square, smooth, and full size.
    x *= LENGTH / SOURCE_LENGTH
    distance = min(abs(x-PITCH/2), abs(x+PITCH/2))
    return ease((distance-NOTCH_WIDTH/2-.48)/1.9)


def stone_materials():
    palette = ((.23,.208,.177), (.31,.282,.237), (.28,.271,.239),
               (.36,.328,.280), (.205,.191,.164), (.088,.077,.061))
    result = []
    for i, color in enumerate(palette):
        mat = helpers.material("Stone joint" if i == 5 else f"Weathered ashlar {i+1}", color, .82)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1.6
        noise.inputs["Detail"].default_value = 3
        coords = nodes.new("ShaderNodeTexCoord")
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .24
        bump.inputs["Distance"].default_value = .12
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], nodes.get("Principled BSDF").inputs["Normal"])
        result.append(mat)
    return result


def sample_profile(x, courses):
    amount = keepout(x)
    data = [course.at(x) for course in courses]
    lower_left, upper_left, lower_right, upper_right = data
    edge_chamfer = max(0., 1.-(70.-abs(x))) * .85
    middle = 4. + amount * (.15*sin(x*.29)+.065*sin(x*.84+.36))

    def crown(t, left, right):
        blend = ease((t + .14) / .28)
        left_depth = 1.32 * left[1] + .51 * left[2]
        right_depth = 1.32 * right[1] + .51 * right[2]
        wave = .12*sin(x*.68 + 2.7*t) + .09*sin(x*.31 - t)
        center_joint = .48 * (1 - ease(abs(t) / .23))
        return amount * max(0., .14 + (1-blend)*left_depth + blend*right_depth
                            + center_joint + wave)

    def face_y(course):
        return 4. - edge_chamfer - amount * (course[0]+.59*course[2])

    seam_offset = amount * (.11*sin(x*.19) + .05*sin(x*.49+.4))
    top = [((t + seam_offset * (1-abs(t))) *
            (face_y(upper_left if t<0 else upper_right)-.19*amount),
            8.-crown(t, upper_left, upper_right)) for t in CROWN_ROWS]
    # Keep the entire underside on the bed plane. The small inset preserves
    # the foot bevel while the upper rail's notches interrupt the flat sole.
    bottom = [(t*(face_y(lower_left if t<0 else lower_right)-.12*amount), 0.)
              for t in reversed(CROWN_ROWS)]

    def side(lower, upper, top_z, sign):
        return [(sign*face_y(upper), top_z-.26*amount-.018),
                (sign*face_y(upper), middle+.44),
                (sign*(face_y(upper)-.44*amount), middle+.16),
                (sign*(face_y(lower)-.44*amount), middle-.16),
                (sign*face_y(lower), middle-.44),
                (sign*face_y(lower), .26*amount+.018)]

    right = side(lower_right, upper_right, top[-1][1], 1)
    left = side(lower_left, upper_left, top[0][1], -1)
    return top + right + bottom + left[::-1]


def cut_crossings(obj, target, upper):
    half_notch = NOTCH_WIDTH / 2
    through = WIDTH/2 + 1
    peak = JOINT_WALL_HEIGHT + half_notch * JOINT_ROOF_SLOPE
    for center in (-PITCH/2, PITCH/2):
        if upper:
            # The underside closes as a pointed arch. Each layer moves in
            # less than it rises, so the notch has no horizontal ceiling.
            outline = [(-half_notch, -1), (half_notch, -1),
                       (half_notch, JOINT_WALL_HEIGHT), (0, peak),
                       (-half_notch, JOINT_WALL_HEIGHT)]
            cutter = helpers.prism("Pointed notch cutter", outline, -through, through, target)
            for vertex in cutter.data.vertices:
                across, z, span = vertex.co
                vertex.co = (center + across, -span, z)
        else:
            # Cut a matching saddle around the peaked tongue. Trim the
            # tongue vertically to leave room for the approximated layers.
            edge_z = JOINT_WALL_HEIGHT - JOINT_VERTICAL_CLEARANCE
            outline = [(-through, edge_z), (-half_notch, edge_z),
                       (0, peak - JOINT_VERTICAL_CLEARANCE), (half_notch, edge_z),
                       (through, edge_z), (through, HEIGHT+1), (-through, HEIGHT+1)]
            cutter = helpers.prism("Peaked saddle cutter", outline,
                                   center-half_notch, center+half_notch, target)
            for vertex in cutter.data.vertices:
                across, z, span = vertex.co
                vertex.co = (span, across, z)
        cutter.data.update()
        helpers.exact_boolean(obj, cutter, "DIFFERENCE")
        helpers.discard(cutter)


def rail_mesh(target, materials, *, upper):
    pattern = ((31, 10.8), (47, 6.4), (52, 11.7), (69, 8.4)) if upper else (
        (7, 5.3), (10, 10.0), (12, 7.5), (26, 12.1))
    courses = [StoneCourse(seed, width) for seed, width in pattern]
    special = {edge + delta for c in courses for edge in c.edges[1:-1]
               for delta in (-.63, -.31, 0, .31, .63)}
    shoulders = {(center + side * (NOTCH_WIDTH/2 + .40)) * SOURCE_LENGTH / LENGTH
                 for center in (-PITCH/2, PITCH/2) for side in (-1, 1)}
    stations = []
    for x in sorted({-70.,70.} | special | shoulders | {-70+i*.35 for i in range(1,400)}):
        if x < -70 or x > 70 or (keepout(x) == 0 and x not in shoulders):
            continue
        if not stations or x-stations[-1] >= .049:
            stations.append(x)
    if stations[-1] < 69.951:
        stations.append(70.)
    else:
        stations[-1] = 70.
    rings = [sample_profile(x, courses) for x in stations]
    count = len(rings[0])
    vertices = [(x * LENGTH / SOURCE_LENGTH, y * WIDTH / 8, z * HEIGHT / 8)
                for x, ring in zip(stations, rings) for y, z in ring]
    faces = [tuple(reversed(range(count)))]
    t = len(CROWN_ROWS)
    for row in range(len(rings)-1):
        for i in range(count):
            j = (i+1) % count
            faces.append((row*count+i,row*count+j,(row+1)*count+j,(row+1)*count+i))
    faces.append(tuple(range(len(vertices)-count,len(vertices))))
    name = "stone_board_upper_slots_down" if upper else "stone_board_lower_slots_up"
    obj = helpers.mesh_object(name, vertices, faces, target)
    for mat in materials:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons[1:-1]:
        row, i = divmod(poly.index-1,count)
        x = (stations[row]+stations[row+1])/2
        if i < t-1:
            course = courses[1] if i < (t-1)/2 else courses[3]
        elif i < t+6:
            course = courses[3] if i < t+2 else courses[2]
        elif i < 2*t+5:
            course = courses[2] if i < 1.5*t+5 else courses[0]
        else:
            course = courses[0] if i < 2*t+9 else courses[1]
        _, _, seam, tone = course.at(x)
        poly.material_index = 5 if keepout(x)>.7 and (seam>.55 or i in (
            t+2, 2*t+8)) else tone

    cut_crossings(obj, target, upper)
    helpers.recalculate(obj)
    obj["Cell pitch (mm)"] = PITCH
    obj["Notch width (mm)"] = NOTCH_WIDTH
    obj["Notch roof angle (degrees)"] = round(degrees(atan(JOINT_ROOF_SLOPE)), 1)
    obj["Joint vertical clearance (mm)"] = JOINT_VERTICAL_CLEARANCE
    obj["Rail length (mm)"] = LENGTH
    return obj


def place_board(assembly, rails, lower, upper):
    for i, obj in enumerate(sorted(rails.objects, key=lambda rail: rail.name)):
        slots_down = "slots down" in obj.name
        obj.data = upper.data if slots_down else lower.data
        offset = -PITCH / 2 if i % 2 == 0 else PITCH / 2
        obj.location = (offset, 0, 0) if slots_down else (0, offset, 0)
        # Rotate the second rail of each pair end for end around its vertical
        # axis so the tooling stays on the mating face.
        obj.rotation_euler.z = (pi/2 if slots_down else 0) + (i % 2)*pi
        for slot in obj.material_slots:
            slot.link = "DATA"
    bpy.context.window.scene = assembly


def reframe_game(assembly):
    for color in ("Ocean", "Paprika"):
        for piece in bpy.data.collections[color].objects:
            x, y, _ = piece.location
            if abs(x) <= SOURCE_PITCH:
                piece.location.x = x * PITCH / SOURCE_PITCH
                piece.location.y = y * PITCH / SOURCE_PITCH
            else:
                reserve_shift = (LENGTH - SOURCE_LENGTH) / 2
                piece.location.x += -reserve_shift if x < 0 else reserve_shift
    bpy.context.view_layer.update()
    game = bpy.data.collections["Assembled Preview"].all_objects
    corners = [obj.matrix_world @ Vector(corner) for obj in game for corner in obj.bound_box]
    for camera in assembly.objects:
        if camera.type != "CAMERA" or camera.name == "Kid POV • Board Detail":
            continue
        projected = [world_to_camera_view(assembly, camera, corner) for corner in corners]
        scale = max(1, max(abs(point.x - .5) / .44 for point in projected),
                    max(abs(point.y - .5) / .42 for point in projected))
        if camera.data.type == "ORTHO":
            camera.data.ortho_scale *= scale
        else:
            camera.data.lens /= scale


def closeup_scene(lower, upper, assembly):
    scene = bpy.data.scenes.new("Stone Rail Detail")
    helpers.units(scene)
    target = helpers.collection(scene.collection, "Mating stone rails")
    helpers.instance(lower, "Lower rail • slots up", target, (0,-16,0))
    upper_detail = helpers.instance(upper, "Upper rail • slots down", target, (0,16,0))
    upper_detail.rotation_euler.z = pi
    ground = helpers.mesh_object("Pale sweep", [(-500,-500,-.03),(500,-500,-.03),
                                               (500,500,-.03),(-500,500,-.03)],
                                 [(0,1,2,3)], target)
    ground.data.materials.append(helpers.material("Warm studio floor", (.69,.65,.57), .9))
    camera = helpers.camera("Stone masonry detail", target, (63,-195,98), (2,0,5), LENGTH * 1.13)
    scene.camera = camera
    helpers.light("Grazing key", target, (-32,-74,72), (0,0,1), 248000, 68, (1,.94,.86))
    helpers.light("Soft fill", target, (55,-18,68), (0,0,1), 74000, 67, (1,1,1))
    scene.world = assembly.world
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 22
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x, scene.render.resolution_y = 1180, 665
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = "//stone-board-detail.png"
    return scene


def stage_board(output):
    helpers.OUTPUT = output
    (output/"STL").mkdir(parents=True, exist_ok=True)
    assembly = bpy.data.scenes["Assembled Preview"]
    plates = bpy.data.scenes["Print Plates"]
    bpy.context.window.scene = plates
    board = bpy.data.collections["plate_4_board_sticks"]
    for obj in list(board.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    materials = stone_materials()
    lower = rail_mesh(board, materials, upper=False)
    upper = rail_mesh(board, materials, upper=True)
    for rail in (lower, upper):
        helpers.export_stl(rail.name, [rail])
    lower.location.y = -1.5 * PLATE_ROW_SPACING
    upper.location.y = .5 * PLATE_ROW_SPACING
    lower_copy = helpers.instance(lower, f"{lower.name}_02", board, (0,-.5 * PLATE_ROW_SPACING,0))
    upper_copy = helpers.instance(upper, f"{upper.name}_02", board, (0,1.5 * PLATE_ROW_SPACING,0))
    lower_copy.rotation_euler.z = upper_copy.rotation_euler.z = pi
    helpers.export_stl("plate_2_lower_2_upper_stone_rails", board.objects)
    for obj in board.objects:
        obj.location.x += LENGTH / 2 + 98
    bpy.context.window.scene = assembly
    place_board(assembly, bpy.data.collections["Half-lap grid"], lower, upper)
    reframe_game(assembly)
    return closeup_scene(lower, upper, assembly)


def main():
    detail = stage_board(OUTPUT)
    assembly = bpy.data.scenes["Assembled Preview"]
    assembly.render.filepath = "//stone-board-midgame.png"
    assembly.cycles.samples = 20
    assembly.render.resolution_percentage = 75
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT/"roman-rows-stone-board.blend"),compress=True)
    if "--render" in sys.argv:
        bpy.ops.render.render(write_still=True)
        bpy.context.window.scene = detail
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
