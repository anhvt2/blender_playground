"""Configure Blender, save editable scenes and render stills or sequences."""

import json

import bpy


def configure(scene, resolution, samples, device, *, exposure=0, engine="cycles"):
    scene.render.engine = "CYCLES" if engine == "cycles" else "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = samples
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.volume_bounces = 1
    scene.render.resolution_x = resolution
    scene.render.resolution_y = round(resolution * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = exposure
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    if engine == "cycles" and device != "cpu":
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
            if device == "gpu":
                raise RuntimeError("No supported Cycles GPU found")
    scene.unit_settings.system = "METRIC"


def save(scene, output):
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.color_type = "MATERIAL"
                if scene.camera:
                    area.spaces.active.clip_end = scene.camera.data.clip_end
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(output))


def bake(scene):
    scene.frame_set(scene.frame_start)
    if scene.rigidbody_world or any(
        obj.particle_systems or any(m.type == "CLOTH" for m in obj.modifiers)
        for obj in scene.objects
    ):
        bpy.ops.ptcache.bake_all(bake=True)
    for obj in scene.objects:
        for particles in obj.particle_systems:
            if particles.use_hair_dynamics and not particles.point_cache.is_baked:
                bpy.context.view_layer.objects.active = obj
                with bpy.context.temp_override(
                    object=obj, active_object=obj, point_cache=particles.point_cache
                ):
                    bpy.ops.ptcache.bake_from_cache()
        domains = [
            modifier
            for modifier in obj.modifiers
            if modifier.type == "FLUID" and modifier.fluid_type == "DOMAIN"
        ]
        if domains:
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            bpy.ops.fluid.bake_all()
            obj.select_set(False)


def configure_dataset(scene):
    layer = bpy.context.view_layer
    layer.use_pass_z = layer.use_pass_normal = layer.use_pass_object_index = True
    objects = sorted(
        (
            obj
            for obj in bpy.data.objects
            if obj.type in {"MESH", "CURVE", "CURVES", "SURFACE", "FONT", "META"}
        ),
        key=lambda obj: obj.name,
    )
    for index, obj in enumerate(objects, 1):
        obj.pass_index = index
    scene.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    scene.render.image_settings.color_depth = "32"
    scene.render.use_motion_blur = False
    scene.render.use_compositing = False
    scene.camera.data.dof.use_dof = False
    return objects


def dataset(scene, directory, frames, objects):
    directory.mkdir(parents=True, exist_ok=True)
    metadata = {
        "resolution": [scene.render.resolution_x, scene.render.resolution_y],
        "fps": scene.render.fps,
        "objects": {obj.pass_index: obj.name for obj in objects},
        "frames": [],
    }
    for frame in frames:
        scene.frame_set(frame)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        camera = scene.camera.evaluated_get(depsgraph)
        filename = f"{frame:04d}.exr"
        scene.render.filepath = str(directory / filename)
        metadata["frames"].append(
            {
                "frame": frame,
                "file": filename,
                "camera_to_world": [list(row) for row in camera.matrix_world],
                "projection": [
                    list(row)
                    for row in camera.calc_matrix_camera(
                        depsgraph,
                        x=scene.render.resolution_x,
                        y=scene.render.resolution_y,
                    )
                ],
                "object_to_world": {
                    obj.pass_index: [
                        list(row) for row in obj.evaluated_get(depsgraph).matrix_world
                    ]
                    for obj in objects
                    if obj.name in scene.objects
                },
            }
        )
        bpy.ops.render.render(write_still=True)
    (directory / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")


def finish(scene, args, cameras):
    output = args.output
    animated = args.render in {"animation", "flyover"}
    default_view = "flyover" if animated and "flyover" in cameras else "main"
    scene.camera = cameras[default_view]
    frame = args.frame or (
        1 + round((args.frames - 1) * 239 / 349)
        if args.scene == "city"
        else max(1, args.frames * 2 // 3)
    )
    sequence = output.with_name(output.stem + "_frames")
    physics = args.scene in {"kitchen", "bedroom", "playground"}
    needs_bake = physics and (args.bake or args.render != "none" or args.dataset)
    scene.frame_set(1 if physics else frame)
    filename = default_view if args.scene == "city" else output.stem
    scene.render.filepath = (
        str(sequence) + "/" if animated else str(output.with_name(filename + ".png"))
    )
    if args.dataset:
        if args.render == "aerial":
            scene.camera = cameras["aerial"]
        objects = configure_dataset(scene)
        scene.render.filepath = str(output.with_name(output.stem + "_dataset")) + "/"
    save(scene, output)
    if needs_bake:
        bake(scene)
        scene.frame_set(frame)
        save(scene, output)
    if args.dataset:
        frames = range(1, args.frames + 1) if animated else [frame]
        dataset(scene, output.with_name(output.stem + "_dataset"), frames, objects)
    elif animated:
        sequence.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(sequence) + "/"
        manifest_path = sequence / "frames.json"
        manifest_path.write_text(json.dumps({"complete": False}) + "\n")
        bpy.ops.render.render(animation=True)
        manifest = {
            "complete": True,
            "fps": scene.render.fps,
            "files": [f"{i:04d}.png" for i in range(1, args.frames + 1)],
        }
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    elif args.render != "none":
        scene.frame_set(frame)
        views = (
            ("main", "aerial")
            if args.render == "both"
            else ("main" if args.render == "still" else args.render,)
        )
        for view in views:
            scene.camera = cameras[view]
            filename = view if args.scene == "city" else output.stem
            scene.render.filepath = str(output.with_name(filename + ".png"))
            bpy.ops.render.render(write_still=True)
