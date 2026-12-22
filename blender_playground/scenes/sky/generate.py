"""A camera-tracked drone shot, with optional movie-clip compositing."""

from math import pi
import random
import bpy

from blender_playground.core.cameras import camera, studio
from blender_playground.core.geometry import add_collection, bevel, box, ellipsoid
from blender_playground.core.materials import material


def track_feature(scene, clip, point):
    """Track a user-selected feature using Blender's native movie clip tracker."""
    track = clip.tracking.tracks.new(name="Plate feature", frame=1)
    track.markers.find_frame(1).co = point
    track.select = track.select_anchor = track.select_pattern = track.select_search = (
        True
    )
    area = next(area for area in bpy.context.screen.areas if area.type == "VIEW_3D")
    area.type = "CLIP_EDITOR"
    area.spaces.active.clip = clip
    region = next(region for region in area.regions if region.type == "WINDOW")
    scene.frame_set(1)
    try:
        with bpy.context.temp_override(area=area, region=region):
            bpy.ops.clip.track_markers(sequence=True)
    finally:
        area.type = "VIEW_3D"
        scene.frame_set(1)
    markers = [
        marker
        for marker in track.markers
        if not marker.mute and 1 <= marker.frame <= scene.frame_end
    ]
    if len(markers) < 2 and scene.frame_end > 1:
        raise RuntimeError(
            "Feature tracking failed. Choose a distinct point in the first video frame."
        )
    print(
        f"Tracked {len(markers)} frames; the last valid offset is held if tracking ends early",
        flush=True,
    )
    return markers


def composite(scene, args):
    scene.use_nodes = True
    nodes, links = scene.node_tree.nodes, scene.node_tree.links
    nodes.clear()
    render = nodes.new("CompositorNodeRLayers")
    glow = nodes.new("CompositorNodeGlare")
    glow.glare_type = "FOG_GLOW"
    links.new(render.outputs["Image"], glow.inputs["Image"])
    image = glow.outputs["Image"]
    if args.footage:
        scene.render.film_transparent = True
        if args.footage.suffix.lower() in {
            ".mp4",
            ".mov",
            ".avi",
            ".mkv",
            ".webm",
            ".mpeg",
            ".mpg",
        }:
            background = nodes.new("CompositorNodeMovieClip")
            clip = bpy.data.movieclips.load(str(args.footage.resolve()))
            background.clip = clip
            scene.active_clip = clip
            if args.track_point:
                markers = track_feature(scene, clip, args.track_point)
                translate = nodes.new("CompositorNodeTranslate")
                translate.use_relative = True
                links.new(image, translate.inputs["Image"])
                for marker in markers:
                    for axis, coordinate in enumerate(("X", "Y")):
                        socket = translate.inputs[coordinate]
                        socket.default_value = marker.co[axis] - args.track_point[axis]
                        socket.keyframe_insert(
                            data_path="default_value", frame=marker.frame
                        )
                image = translate.outputs["Image"]
        else:
            if args.track_point:
                raise ValueError("Feature tracking requires a movie clip")
            background = nodes.new("CompositorNodeImage")
            background.image = bpy.data.images.load(str(args.footage.resolve()))
        scale = nodes.new("CompositorNodeScale")
        scale.space = "RENDER_SIZE"
        links.new(background.outputs["Image"], scale.inputs["Image"])
        over = nodes.new("CompositorNodeAlphaOver")
        links.new(scale.outputs["Image"], over.inputs[1])
        links.new(image, over.inputs[2])
        image = over.outputs["Image"]
    output = nodes.new("CompositorNodeComposite")
    links.new(image, output.inputs["Image"])
    for i, node in enumerate(nodes):
        node.location = (i * 220, 0)


def build(scene, args):
    collection = add_collection("Aerial cinematography")
    studio(scene, collection)
    body_mat = material("Pearl drone shell", "DCE2DC", roughness=0.24, metallic=0.5)
    dark = material("Rotor carbon fiber", "23333D", roughness=0.32, metallic=0.25)
    signal = material("Navigation light", "4AF6D1", roughness=0.22)
    shader = signal.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = signal.diffuse_color
    shader.inputs["Emission Strength"].default_value = 4
    drone = bevel(
        box("Drone fuselage", collection, (0, 0, 0), (1.05, 0.67, 0.33), body_mat), 0.14
    )
    ellipsoid(
        "Camera gimbal", collection, (0, -0.32, -0.16), (0.20, 0.20, 0.20), dark
    ).parent = drone
    ellipsoid(
        "Navigation sensor", collection, (0, -0.36, 0.10), (0.13, 0.035, 0.06), signal
    ).parent = drone
    for x in (-0.68, 0.68):
        for y in (-0.48, 0.48):
            arm = bevel(
                box(
                    "Rotor arm",
                    collection,
                    (x * 0.52, y * 0.52, 0.02),
                    (0.76, 0.12, 0.13),
                    body_mat,
                ),
                0.04,
            )
            arm.rotation_euler.z = (pi / 5) * (1 if x * y > 0 else -1)
            arm.parent = drone
            motor = ellipsoid(
                "Motor", collection, (x, y, 0.10), (0.15, 0.15, 0.12), dark
            )
            motor.parent = drone
            rotor = bevel(
                box(
                    "Spinning propeller",
                    collection,
                    (x, y, 0.22),
                    (0.76, 0.08, 0.035),
                    dark,
                ),
                0.018,
            )
            rotor.parent = drone
            rotor.rotation_euler.z = 0
            rotor.keyframe_insert(data_path="rotation_euler", frame=1)
            rotor.rotation_euler.z = (1 if x * y > 0 else -1) * 2 * pi * args.frames / 3
            rotor.keyframe_insert(data_path="rotation_euler", frame=args.frames)
            for curve in rotor.animation_data.action.fcurves:
                for key in curve.keyframe_points:
                    key.interpolation = "LINEAR"
    for fraction, location, bank in [
        (0, (-0.8, 0.2, -0.15), 0.13),
        (0.5, (0, 0, 0.2), -0.10),
        (1, (0.8, -0.15, 0), 0.08),
    ]:
        drone.location = location
        drone.rotation_euler.y = bank
        frame = 1 + round(fraction * (args.frames - 1))
        drone.keyframe_insert(data_path="location", frame=frame)
        drone.keyframe_insert(data_path="rotation_euler", frame=frame)
    cam = camera("Tracking camera", collection, (3.0, -5.8, 2.3), (0, 0, 0), 48)
    constraint = cam.constraints.new("TRACK_TO")
    constraint.target, constraint.track_axis, constraint.up_axis = (
        drone,
        "TRACK_NEGATIVE_Z",
        "UP_Y",
    )
    cam.keyframe_insert(data_path="location", frame=1)
    cam.location = (1.7, -6.0, 1.6)
    cam.keyframe_insert(data_path="location", frame=args.frames)
    scene.render.use_motion_blur = True
    if not args.footage:
        background = scene.world.node_tree.nodes["Background"]
        background.inputs[0].default_value = (0.18, 0.39, 0.72, 1)
        background.inputs[1].default_value = 0.7
        clouds = material("Cloud banks", "E1E8EE", roughness=0.95)
        rng = random.Random(args.seed)
        for i in range(9):
            ellipsoid(
                "Distant cloud",
                collection,
                (rng.uniform(-8, 8), 6 + rng.random() * 4, rng.uniform(-2.5, -1.2)),
                (rng.uniform(0.8, 2.4), 1.0, rng.uniform(0.28, 0.55)),
                clouds,
            )
    composite(scene, args)
    return {"main": cam}
