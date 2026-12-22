"""Assemble shot image sequences in Blender's video sequencer."""

import json
import os
import bpy

from blender_playground.core.rendering import save


def shot_files(directory):
    manifest = directory / "frames.json"
    if manifest.is_file():
        data = json.loads(manifest.read_text())
        if not data.get("complete", True):
            raise ValueError(f"Shot render did not finish: {directory}")
        files = [directory / filename for filename in data["files"]]
        fps = data["fps"]
    else:
        files, fps = sorted(directory.glob("*.png")), 24
    if not files or any(not file.is_file() for file in files):
        raise ValueError(f"Incomplete PNG frame sequence: {directory}")
    return files, fps


def build(scene, args):
    editor = scene.sequence_editor_create()
    shots = [shot_files(path.resolve()) for path in args.shots]
    scene.render.fps = shots[0][1]
    first = bpy.data.images.load(str(shots[0][0][0]))
    scene.render.resolution_x, scene.render.resolution_y = first.size
    bpy.data.images.remove(first)
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    previous = None
    start = 1
    storyboard = [
        "# Film storyboard",
        "",
        "| Shot | Start frame | Preview |",
        "| --- | --- | --- |",
    ]
    for index, (files, fps) in enumerate(shots):
        if fps != scene.render.fps:
            raise ValueError("All shots must have the same frame rate")
        overlap = (
            min(args.transition, len(files) // 2, previous.frame_duration // 2)
            if previous
            else 0
        )
        start -= overlap
        name = args.shots[index].name.removesuffix("_frames")
        strip = editor.strips.new_image(name, str(files[0]), 1 + index % 2, start)
        for frame in files[1:]:
            strip.elements.append(frame.name)
        strip.frame_final_duration = len(files)
        if overlap:
            editor.strips.new_effect(
                f"{previous.name} → {name}",
                "CROSS",
                3,
                frame_start=start,
                frame_end=start + overlap,
                input1=previous,
                input2=strip,
            )
        scene.timeline_markers.new(name, frame=start)
        preview = os.path.relpath(files[len(files) // 2], args.output.parent)
        storyboard.append(f"| {name} | {start} | ![]({preview}) |")
        previous = strip
        start += len(files)
    scene.frame_start, scene.frame_end = 1, start - 1
    if args.audio:
        sound = editor.strips.new_sound("Soundtrack", str(args.audio.resolve()), 4, 1)
        sound.frame_final_end = min(sound.frame_final_end, scene.frame_end + 1)
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.audio_codec = "AAC"
    scene.render.filepath = str(args.output.with_suffix(".mp4"))
    if args.threads:
        scene.render.threads_mode = "FIXED"
        scene.render.threads = args.threads
    scene.frame_set(1)
    area = next(area for area in bpy.context.screen.areas if area.type == "VIEW_3D")
    area.type = "SEQUENCE_EDITOR"
    area.spaces.active.view_type = "SEQUENCER_PREVIEW"
    (args.output.with_name(args.output.stem + "_storyboard.md")).write_text(
        "\n".join(storyboard) + "\n"
    )
    save(scene, args.output)
    if args.render == "movie":
        bpy.ops.render.render(animation=True)
