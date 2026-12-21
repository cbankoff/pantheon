"""Add a seamless cyclorama and three framed product cameras to the current .blend."""
from math import cos, radians, sin
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

CAMERAS = (
    ("Three-quarter • 42°", 42, 17, 690, 65, "02 - Three-Quarter"),
    ("High overview • 66°", 66, -7, 710, 70, "03 - High Overview"),
)


def make_cyclorama(studio):
    old_floor = studio.objects.get("Backdrop") or studio.objects["White cyclorama"]
    previous_mesh = old_floor.data
    white = previous_mesh.materials[0]
    # A flat floor turns up into the back wall through a 300 mm quarter circle.
    # The curve starts beyond the rear light, so the sweep does not block it.
    floor_z, curve_start, radius = -0.025, 545, 300
    section = [(-1500, floor_z), (curve_start, floor_z)]
    for i in range(1, 49):
        angle = radians(90 * i / 48)
        section.append((curve_start + radius * sin(angle), floor_z + radius * (1 - cos(angle))))
    section.append((curve_start + radius, 1050))
    width = 1820
    vertices = [(x, y, z) for y, z in section for x in (-width, width)]
    faces = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(section) - 1)]
    mesh = bpy.data.meshes.new("Seamless curved white sweep")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(white)
    for face in mesh.polygons:
        face.use_smooth = True
    old_floor.data = mesh
    old_floor.name = "White cyclorama"
    old_floor.is_shadow_catcher = True
    old_floor.hide_render = False
    if previous_mesh.users == 0:
        bpy.data.meshes.remove(previous_mesh)


def frame_product(scene, camera, corners):
    aspect = scene.render.resolution_x / scene.render.resolution_y

    def bounds():
        bpy.context.view_layer.update()
        screen = [world_to_camera_view(scene, camera, co) for co in corners]
        x, y = [p.x for p in screen], [p.y for p in screen]
        return min(x), max(x), min(y), max(y)

    left, right, bottom, top = bounds()
    camera.data.lens *= min(0.85 / (right - left), 0.79 / (top - bottom))
    left, right, bottom, top = bounds()
    camera.data.shift_x += (left + right) / 2 - 0.5
    camera.data.shift_y += ((bottom + top) / 2 - 0.5) / aspect
    left, right, bottom, top = bounds()
    assert 0.05 < left < right < 0.95 and 0.06 < bottom < top < 0.94
    print(f"{camera.name}: projected frame {left:.2f}–{right:.2f} x {bottom:.2f}–{top:.2f}",
          flush=True)


def add_camera(scene, target_collection, corners, spec):
    name, elevation, azimuth, distance, lens, _ = spec
    camera = target_collection.objects.get(name)
    if camera is None:
        camera = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        target_collection.objects.link(camera)
    elev, az = radians(elevation), radians(azimuth)
    aim = Vector((0, 0, 11))
    run = distance * cos(elev)
    camera.location = aim + Vector((run * sin(az), -run * cos(az), distance * sin(elev)))
    camera.rotation_euler = (aim - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "PERSP"
    camera.data.lens = lens
    camera.data.clip_end = 3000
    camera.data.shift_x = camera.data.shift_y = 0
    camera.data.dof.use_dof = False
    camera.data.passepartout_alpha = 0.9
    camera["Elevation above board (degrees)"] = elevation
    camera["Azimuth from front (degrees)"] = azimuth
    frame_product(scene, camera, corners)
    return camera


def add_kid_pov(scene, target_collection):
    name = "Kid POV • Board Detail"
    camera = target_collection.objects.get(name) or target_collection.objects.get("Low product • 23°")
    if camera is None:
        camera = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        target_collection.objects.link(camera)
    camera.name = camera.data.name = name
    camera.location = (78, -192, 74)
    aim = Vector((0, -3, 16))
    forward = (aim - camera.location).normalized()
    camera.rotation_euler = forward.to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "PERSP"
    camera.data.sensor_fit = "HORIZONTAL"
    camera.data.sensor_width = 36
    camera.data.lens = 52
    camera.data.clip_start = 2
    camera.data.clip_end = 3000
    camera.data.shift_x = camera.data.shift_y = 0
    camera.data.passepartout_alpha = 0.9
    camera.data.dof.use_dof = False
    for key in ("Elevation above board (degrees)", "Azimuth from front (degrees)",
                "Equivalent physical f-stop", "Focus target"):
        if key in camera:
            del camera[key]
    print(f"{camera.name}: 52 mm lens, depth of field off", flush=True)
    return camera


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    draft = "--draft" in args
    detail_only = "--detail-only" in args
    project = Path(bpy.data.filepath)
    scene = bpy.data.scenes["Assembled Preview"]
    bpy.context.window.scene = scene
    studio = scene.collection.children["Studio • preview only"]
    cameras = studio.children.get("Product Camera Options")
    if cameras is None:
        cameras = bpy.data.collections.new("Product Camera Options")
        studio.children.link(cameras)

    pieces = list(scene.collection.children["Assembled Preview"].all_objects)
    original = {obj.name: (obj.matrix_world.copy(), obj.data) for obj in pieces}
    assert len(pieces) == 22
    detail = (add_kid_pov(scene, cameras), "01 - Kid POV Detail")
    views = [detail]
    if not detail_only:
        make_cyclorama(studio)
        scene.render.resolution_x, scene.render.resolution_y = 1320, 760
        scene.render.resolution_percentage = 100
        corners = [obj.matrix_world @ Vector(co) for obj in pieces for co in obj.bound_box]
        views.extend((add_camera(scene, cameras, corners, spec), spec[-1]) for spec in CAMERAS)
        scene.camera = views[1][0]
    assert all(obj.matrix_world == original[obj.name][0] and obj.data == original[obj.name][1]
               for obj in pieces)
    folder = (Path("/tmp/nesting-camera-drafts") if draft else
              Path(__file__).resolve().parents[1] / "dist" / "camera-views")
    folder.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = bpy.path.relpath(str(folder / "02 - Three-Quarter.png"))
    if draft:
        scene.render.resolution_percentage = 44
        scene.cycles.samples = 12
    else:
        scene.cycles.samples = 28
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(project), compress=True)
    for camera, filename in views:
        scene.camera = camera
        scene.render.filepath = str(folder / (filename + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
