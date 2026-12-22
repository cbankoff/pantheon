"""Render Roman Rows example frames and a rail assembly illustration in Blender."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "dist" / "example-turn-frames"
FRAME_START, FRAME_END = 10, 46
RESERVE_X = 148


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    return mat


def duplicate(scene, source, name, location, paint=None):
    original = bpy.data.objects[source]
    obj = bpy.data.objects.new(name, original.data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = original.rotation_euler
    for slot, source_slot in zip(obj.material_slots, original.material_slots):
        slot.link = "OBJECT"
        slot.material = paint or source_slot.material
    return obj


def camera(scene, name, position, aim, span):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = span
    data.clip_end = 2000
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(aim) - obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = obj
    return obj


def new_stage(name, width, height, floor_color):
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.fps = 14
    scene.display.render_aa = "16"
    shade = scene.display.shading
    shade.light = "STUDIO"
    shade.studio_light = "paint.sl"
    shade.color_type = "MATERIAL"
    shade.show_shadows = True
    shade.show_cavity = True
    shade.cavity_type = "BOTH"
    shade.cavity_ridge_factor = 1.1
    shade.cavity_valley_factor = 1.3
    scene.view_settings.view_transform = "Standard"
    mesh = bpy.data.meshes.new("Studio sweep")
    mesh.from_pydata([(-400, -400, -0.02), (400, -400, -0.02),
                      (400, 400, -0.02), (-400, 400, -0.02)], [], [(0, 1, 2, 3)])
    mesh.materials.append(material("Lavender sweep", floor_color))
    floor = bpy.data.objects.new("Studio sweep", mesh)
    scene.collection.objects.link(floor)
    return scene


def rails(scene, raised=0, base_paint=None, cross_paint=None):
    for source in bpy.data.collections["Half-lap grid"].objects:
        x, y, z = source.location
        upper = "slots down" in source.name
        duplicate(scene, source.name, source.name + " demo",
                  (x, y, z + raised if upper else z), cross_paint if upper else base_paint)


def ease(value):
    value = max(0, min(value, 1))
    return value * value * (3 - 2 * value)


def turn_position(frame):
    if frame <= 20:
        return (RESERVE_X, 0, 59 * ease((frame-10) / 10))
    if frame <= 33:
        return (RESERVE_X * (1-ease((frame-20) / 13)), 0, 59)
    return (0, 0, 59 * (1-ease((frame-33) / 13)))


def write_frame(scene, file):
    scene.render.filepath = str(file)
    bpy.ops.render.render(write_still=True)


def main():
    FRAMES.mkdir(parents=True, exist_ok=True)
    draft = "--draft" in sys.argv
    turn = new_stage("Roman Rows example turn", 640, 370, (0.59, 0.53, 0.83))
    rails(turn)
    red = duplicate(turn, "Paprika • medium 1", "Red Medium on the center square", (0, 0, 0))
    duplicate(turn, "Ocean • small 1", "Blue Small in play", (-97, 92, 0))
    duplicate(turn, "Paprika • small 1", "Red Small in play", (-94, -93, 0))
    blue = duplicate(turn, "Ocean • large 1", "Blue Large from the reserve", turn_position(FRAME_START))
    hero = camera(turn, "Readable board view", (45, -250, 395), (23, 4, 19), 378)
    side = camera(turn, "Side contact check", (140, -230, 130), (18, 0, 20), 335)
    turn.camera = hero
    turn.frame_start, turn.frame_end = FRAME_START, FRAME_END
    red_top = max(v.co.z for v in red.data.vertices)
    for frame in range(FRAME_START, FRAME_END+1):
        blue.location = turn_position(frame)
        blue.keyframe_insert(data_path="location", frame=frame)
        x, y, z = blue.location
        assert z >= 0 and y == 0
        if 0 < x < RESERVE_X:
            assert z > red_top + 4
    assert turn_position(FRAME_END) == (0, 0, 0)

    frames = (10, 20, 26, 33, 40, 46) if draft else range(FRAME_START, FRAME_END+1)
    for frame in frames:
        turn.frame_set(frame)
        write_frame(turn, FRAMES / f"turn-{frame:03d}.png")
    turn.camera = side
    for frame in (20, 33, 46):
        turn.frame_set(frame)
        write_frame(turn, FRAMES / f"contact-{frame:03d}.png")

    assembly = new_stage("Rail assembly diagram", 760, 430, (0.64, 0.57, 0.86))
    rails(assembly, raised=32, base_paint=material("Slots up • violet", (0.12, 0.05, 0.42)),
          cross_paint=material("Slots down • cyan", (0.015, 0.52, 0.7)))
    camera(assembly, "Exploded rails", (140, -255, 190), (0, 0, 24), 335)
    write_frame(assembly, FRAMES / "rail-assembly.png")
    print("Rendered original Roman Rows geometry.", flush=True)


if __name__ == "__main__":
    main()
