"""Configure Cycles, save editable Blender scenes and render camera views."""

import bpy


def configure(scene, resolution, samples, device, *, exposure=0):
    scene.render.engine = "CYCLES"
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
    if device != "cpu":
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


def save_and_render(scene, output, cameras, views, *, default_view, clip_end=1000):
    scene.camera = cameras[default_view]
    # Open in the composed camera view, with a useful solid-mode material preview.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.color_type = "MATERIAL"
                area.spaces.active.clip_end = clip_end
    output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output.with_name(default_view + ".png"))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    for name in views:
        scene.camera = cameras[name]
        scene.render.filepath = str(output.with_name(name + ".png"))
        bpy.ops.render.render(write_still=True)
