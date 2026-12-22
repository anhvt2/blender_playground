"""Entry script executed by Blender's bundled Python interpreter."""

from importlib import import_module
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bpy
from blender_playground.cli import parse
from blender_playground.core.rendering import configure, finish


def main():
    _, args = parse(sys.argv[sys.argv.index("--") + 1 :])
    args.output = args.output.resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    generator = import_module(f"blender_playground.scenes.{args.scene}.generate")
    if args.scene == "film":
        generator.build(scene, args)
        return
    configure(
        scene,
        args.resolution,
        args.samples,
        args.device,
        engine=args.engine,
        exposure=0.45 if args.scene == "city" else 0,
    )
    if args.threads:
        scene.render.threads_mode = "FIXED"
        scene.render.threads = args.threads
    scene.frame_start, scene.frame_end = 1, args.frames
    scene.render.fps = 24
    scene["generator_seed"] = args.seed
    cameras = generator.build(scene, args)
    finish(scene, args, cameras)


if __name__ == "__main__":
    main()
