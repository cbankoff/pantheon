"""Configure the assembled set for a white-background product render in Blender."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def configure_palette(scene):
    palette = {
        "Ocean": ("Blue • player one", (0.009, 0.105, 0.418)),
        "Paprika": ("Red • player two", (0.558, 0.019, 0.033)),
        "Half-lap grid": ("Black PLA • board", (0.007, 0.007, 0.0085)),
    }
    assembly = scene.collection.children["Assembled Preview"]
    for collection_name, (name, color) in palette.items():
        materials = {slot.material for obj in assembly.children[collection_name].objects
                     for slot in obj.material_slots if slot.material and slot.material.use_nodes}
        for mat in materials:
            mat.name = name
            mat.diffuse_color = (*color, 1)
            mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)


def configure_printed_finish(scene):
    assembly = scene.collection.children["Assembled Preview"]
    materials = {slot.material for obj in assembly.all_objects for slot in obj.material_slots
                 if slot.material and slot.material.use_nodes}
    for mat in materials:
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        bsdf = nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        for node in list(nodes):
            if node.name.startswith("Printed finish • "):
                nodes.remove(node)

        base = bsdf.inputs["Base Color"]
        coords = nodes.new("ShaderNodeTexCoord")
        coords.name = "Printed finish • Millimeter coordinates"
        coords.location = (-800, -245)
        noise = nodes.new("ShaderNodeTexNoise")
        noise.name = "Printed finish • Polymer grain"
        noise.inputs["Scale"].default_value = 3.2
        noise.inputs["Detail"].default_value = 1.3
        noise.location = (-575, -245)
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        roughness = nodes.new("ShaderNodeMapRange")
        roughness.name = "Printed finish • Satin roughness"
        roughness.location = (-320, -140)
        black_pla = mat.name.startswith("Black PLA")
        roughness.inputs["To Min"].default_value = 0.32 if black_pla else 0.37
        roughness.inputs["To Max"].default_value = 0.43 if black_pla else 0.49
        links.new(noise.outputs["Fac"], roughness.inputs["Value"])
        links.new(roughness.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nodes.new("ShaderNodeBump")
        bump.name = "Printed finish • Fine surface grain"
        bump.location = (-320, -415)
        bump.inputs["Strength"].default_value = 0.19
        bump.inputs["Distance"].default_value = 0.045
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        ao = nodes.new("ShaderNodeAmbientOcclusion")
        ao.name = "Printed finish • Local occlusion"
        ao.location = (-575, 80)
        ao.samples = 4
        ao.inputs["Distance"].default_value = 2.5
        ao.inputs["Color"].default_value = base.default_value
        mix = nodes.new("ShaderNodeMixRGB")
        mix.name = "Printed finish • Occlusion amount"
        mix.location = (-320, 140)
        mix.inputs[0].default_value = 0.08
        mix.inputs[1].default_value = base.default_value
        links.new(ao.outputs["Color"], mix.inputs[2])
        links.new(mix.outputs["Color"], base)


def configure_product_studio(scene, keep_framing=False):
    studio = scene.collection.children["Studio • preview only"]
    if not keep_framing:
        camera = studio.objects["Product camera"]
        camera.location = (238, -337, 328)
        point_at(camera, (0, 0, 10))
        camera.data.type = "PERSP"
        camera.data.lens = 76
        camera.data.shift_x = -0.038
        camera.data.shift_y = -0.022
        camera.data.dof.use_dof = False
        camera.data.passepartout_alpha = 0.9
        scene.camera = camera

    lighting = (
        ("Key", (-145, -105, 196), "RECTANGLE", 125, 100, 915000, (1, 0.99, 0.985)),
        ("Fill", (180, -84, 145), "DISK", 225, 225, 108000, (0.985, 0.99, 1)),
        ("Rim", (35, 155, 190), "RECTANGLE", 190, 115, 250000, (1, 1, 1)),
    )
    # Step the softboxes back for the wider midgame layout, preserving their
    # apparent size and exposure at the center of the board.
    rig_scale = 2.8 if keep_framing else 1.0
    aim = Vector((0, 0, 6))
    for name, position, shape, width, height, energy, color in lighting:
        obj = studio.objects[name]
        obj.location = aim + (Vector(position) - aim) * rig_scale
        point_at(obj, aim)
        obj.data.shape = shape
        obj.data.size = width * rig_scale
        obj.data.size_y = height * rig_scale
        obj.data.energy = energy * rig_scale ** 2
        obj.data.color = color

    ground = studio.objects.get("White cyclorama") or studio.objects["Backdrop"]
    white = bpy.data.materials.get("White seamless") or bpy.data.materials.new("White seamless")
    white.use_nodes = True
    white.diffuse_color = (1, 1, 1, 1)
    bsdf = white.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.91, 0.91, 0.91, 1)
    bsdf.inputs["Roughness"].default_value = 1
    ground.data.materials[0] = white
    ground.is_shadow_catcher = True
    ground.hide_render = False

    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.68, 0.68, 0.68, 1)
    bg.inputs["Strength"].default_value = 0.08
    configure_palette(scene)
    configure_printed_finish(scene)

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 40
    scene.cycles.adaptive_threshold = 0.028
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    if not keep_framing:
        scene.render.resolution_x = 1800
        scene.render.resolution_y = 1580
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    output = Path(__file__).resolve().parents[1] / "dist" / "renders"
    name = "midgame.png" if keep_framing else "product-directional.png"
    scene.render.filepath = bpy.path.relpath(str(output / name))

    group_name = "White sweep with contact shadows"
    tree = scene.compositing_node_group
    if tree is not None and tree.name == group_name and tree.users == 1:
        tree.nodes.clear()
        tree.interface.clear()
    else:
        tree = bpy.data.node_groups.new(group_name, "CompositorNodeTree")
        scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers = tree.nodes.new("CompositorNodeRLayers")
    layers.location = (-300, 0)
    white_sweep = tree.nodes.new("CompositorNodeAlphaOver")
    white_sweep.label = "Product and contact shadows over white"
    white_sweep.location = (0, 0)
    white_sweep.inputs["Background"].default_value = (1, 1, 1, 1)
    tree.links.new(layers.outputs["Image"], white_sweep.inputs["Foreground"])
    output = tree.nodes.new("NodeGroupOutput")
    output.location = (280, 0)
    tree.links.new(white_sweep.outputs["Image"], output.inputs["Image"])


if __name__ == "__main__":
    scene = bpy.data.scenes["Assembled Preview"]
    bpy.context.window.scene = scene
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    configure_product_studio(scene, keep_framing="--keep-framing" in args)
    if "--draft" in args:
        scene.cycles.samples = 16
        scene.render.resolution_percentage = 44
        scene.render.filepath = "/tmp/nesting-red-blue-draft.png"
        bpy.ops.render.render(write_still=True)
    else:
        # Save the render setup before overriding anything for a background job.
        bpy.context.preferences.filepaths.save_version = 0
        Path(bpy.path.abspath(scene.render.filepath)).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, compress=True)
        bpy.ops.render.render(write_still=True)
