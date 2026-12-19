"""Blender entry point. Invoked through citygen.cli or Blender's Python runner."""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import Mesh, add_collection
from materials import palette
from layout import generate


def arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--districts", type=int, default=11)
    parser.add_argument("--tree-density", type=float, default=1)
    parser.add_argument("--trees", type=Path, action="append", default=[])
    parser.add_argument(
        "--render", choices=["none", "main", "aerial", "both"], default="none"
    )
    parser.add_argument("--resolution", type=int, default=1920)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--device", choices=["auto", "cpu", "gpu"], default="cpu")
    parser.add_argument("--no-clouds", action="store_true")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])


def camera(name, collection, position, target, lens):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_end = 12000
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )
    return obj


def cloud_material():
    mat = bpy.data.materials.new("Atmosphere • billowing cloud")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    coord = nodes.new("ShaderNodeTexCoord")
    coord.location = (-900, 0)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-660, 180)
    noise.inputs["Scale"].default_value = 5
    noise.inputs["Detail"].default_value = 4
    noise.inputs["Roughness"].default_value = 0.68
    links.new(coord.outputs["Generated"], noise.inputs["Vector"])
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.location = (-660, -110)
    distance.inputs[1].default_value = (0.5, 0.5, 0.5)
    links.new(coord.outputs["Generated"], distance.inputs[0])
    falloff = nodes.new("ShaderNodeMapRange")
    falloff.location = (-430, -120)
    falloff.inputs["From Min"].default_value = 0.12
    falloff.inputs["From Max"].default_value = 0.49
    falloff.inputs["To Min"].default_value = 0.7
    falloff.inputs["To Max"].default_value = -0.5
    links.new(distance.outputs["Value"], falloff.inputs["Value"])
    add = nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    add.location = (-210, 100)
    links.new(noise.outputs["Fac"], add.inputs[0])
    links.new(falloff.outputs[0], add.inputs[1])
    density = nodes.new("ShaderNodeMapRange")
    density.location = (0, 100)
    density.inputs["From Min"].default_value = 0.47
    density.inputs["From Max"].default_value = 1.1
    density.inputs["To Min"].default_value = 0
    density.inputs["To Max"].default_value = 0.024
    links.new(add.outputs[0], density.inputs["Value"])
    vol = nodes.new("ShaderNodeVolumePrincipled")
    vol.location = (240, 100)
    vol.inputs["Color"].default_value = (0.83, 0.91, 1, 1)
    vol.inputs["Anisotropy"].default_value = 0.15
    vol.inputs["Emission Color"].default_value = (0.72, 0.86, 1, 1)
    emission = nodes.new("ShaderNodeMath")
    emission.operation = "MULTIPLY"
    emission.location = (0, -180)
    emission.inputs[1].default_value = 0.6
    links.new(density.outputs[0], emission.inputs[0])
    links.new(emission.outputs[0], vol.inputs["Emission Strength"])
    links.new(density.outputs[0], vol.inputs["Density"])
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 100)
    links.new(vol.outputs[0], out.inputs["Volume"])
    return mat


def environment(scene, clouds):
    collection = add_collection("06 • Cameras and atmosphere")
    sun = bpy.data.lights.new("Late afternoon sun", "SUN")
    sun.energy = 3.3
    sun.angle = radians(5)
    sun.color = (1, 0.97, 0.91)
    sun_obj = bpy.data.objects.new("Sun", sun)
    collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (
        Vector((0.65, 0.48, -0.78)).to_track_quat("-Z", "Y").to_euler()
    )
    world = bpy.data.worlds.new("Blue daylight")
    world.use_nodes = True
    scene.world = world
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    sky = nodes.new("ShaderNodeTexSky")
    # Supported across Blender 4.x and 5.x.
    try:
        sky.sky_type = "NISHITA"
        sky.sun_disc = False
        sky.sun_elevation = radians(42)
        sky.sun_rotation = radians(220)
    except (TypeError, AttributeError):
        sky.sky_type = "HOSEK_WILKIE"
        sky.sun_direction = (-0.6, -0.4, 0.8)
    bg = nodes.get("Background")
    bg.inputs["Strength"].default_value = 0.7
    links.new(sky.outputs[0], bg.inputs["Color"])
    haze = bpy.data.materials.new("Atmosphere • distance haze")
    haze.use_nodes = True
    haze.node_tree.nodes.clear()
    scattering = haze.node_tree.nodes.new("ShaderNodeVolumeScatter")
    scattering.inputs["Color"].default_value = (0.62, 0.78, 1, 1)
    scattering.inputs["Density"].default_value = 0.000025
    scattering.inputs["Anisotropy"].default_value = 0.25
    output = haze.node_tree.nodes.new("ShaderNodeOutputMaterial")
    haze.node_tree.links.new(scattering.outputs[0], output.inputs["Volume"])
    atmosphere = Mesh()
    atmosphere.box(0, 0, -80, 6200, 6200, 3000, haze)
    atmosphere.object("Aerial perspective", collection).display_type = "WIRE"
    if clouds:
        mat = cloud_material()
        for i, (x, y, z, w, d, h) in enumerate(
            [
                (-770, -900, 270, 570, 400, 170),
                (870, -890, 275, 600, 430, 180),
                (-1050, 660, 310, 590, 420, 150),
                (1280, 1030, 330, 660, 480, 200),
            ]
        ):
            mesh = Mesh()
            mesh.box(0, 0, -h / 2, w, d, h, mat)
            cloud = mesh.object(f"Cloud {i + 1}", collection)
            cloud.location = (x, y, z)
            cloud.display_type = "WIRE"
    main = camera(
        "Main • south aerial", collection, (100, -2040, 1700), (0, -185, 0), 39
    )
    aerial = camera(
        "Aerial A • north aerial", collection, (-500, 2080, 1760), (0, 225, 0), 38
    )
    fly = camera(
        "Flyover • animated camera", collection, (240, -680, 180), (140, -470, 32), 37
    )
    for frame, position, target, lens in [
        (1, (240, -680, 180), (145, -485, 32), 37),
        (120, (220, -1240, 640), (90, -235, 0), 38),
        (240, (100, -2040, 1700), (0, -185, 0), 39),
        (350, (-180, -2180, 1760), (-40, 120, 0), 39),
    ]:
        fly.location = position
        fly.rotation_euler = (
            (Vector(target) - fly.location).to_track_quat("-Z", "Y").to_euler()
        )
        fly.data.lens = lens
        fly.keyframe_insert(data_path="location", frame=frame)
        fly.keyframe_insert(data_path="rotation_euler", frame=frame)
        fly.data.keyframe_insert(data_path="lens", frame=frame)
    scene.frame_start = 1
    scene.frame_end = 350
    scene.render.fps = 24
    scene.frame_set(240)
    scene.camera = main
    return {"main": main, "aerial": aerial}


def configure(scene, args):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.volume_bounces = 1
    scene.render.resolution_x = args.resolution
    scene.render.resolution_y = round(args.resolution * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.45
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    if args.device != "cpu":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
                devices = [device for device in prefs.devices if device.type == backend]
                if devices:
                    for device in prefs.devices:
                        device.use = device.type == backend
                    scene.cycles.device = "GPU"
                    print(f"Using {backend} GPU", flush=True)
                    break
            except (TypeError, RuntimeError):
                continue
        else:
            if args.device == "gpu":
                raise RuntimeError("No supported Cycles GPU found")
    scene.unit_settings.system = "METRIC"


def main():
    args = arguments()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure(scene, args)
    materials = palette()
    generate(materials, args.seed, args.districts, args.tree_density, args.trees)
    cameras = environment(scene, not args.no_clouds)
    scene["generator_seed"] = args.seed
    scene["district_grid"] = args.districts
    scene["tree_density"] = args.tree_density
    scene["source"] = "Procedural garden city reconstruction from visual references"
    bpy.context.scene.camera = cameras["main"]
    # Open in the composed camera view, with a useful solid-mode material preview.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.color_type = "MATERIAL"
                area.spaces.active.clip_end = 12000
    args.output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(args.output.with_name("main.png"))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output))
    if args.render != "none":
        for name in ("main", "aerial") if args.render == "both" else (args.render,):
            scene.camera = cameras[name]
            scene.render.filepath = str(args.output.with_name(name + ".png"))
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
