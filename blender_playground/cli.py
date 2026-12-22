"""Shared command-line options, parsed both outside and inside Blender."""

import argparse
import os
from pathlib import Path
import sys

from blender_playground.core.launcher import launch_blender
from blender_playground.scenes import SCENES


def parser_for(name, parser):
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
    parser.add_argument(
        "--threads", type=int, default=0, help="Render threads (0 = automatic)"
    )
    stem = "garden_city" if name == "city" else name
    parser.add_argument("--output", type=Path, default=Path(f"output/{stem}.blend"))
    if name == "film":
        parser.add_argument(
            "--shots",
            type=Path,
            nargs="+",
            required=True,
            help="Ordered PNG frame sequence directories",
        )
        parser.add_argument("--audio", type=Path, help="Optional soundtrack")
        parser.add_argument(
            "--transition", type=int, default=6, help="Crossfade length in frames"
        )
        parser.add_argument("--render", choices=("none", "movie"), default="movie")
        return
    city = name == "city"
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--resolution", type=int, default=1920 if city else 640)
    parser.add_argument("--samples", type=int, default=48 if city else 16)
    parser.add_argument("--device", choices=("auto", "cpu", "gpu"), default="cpu")
    parser.add_argument("--engine", choices=("cycles", "eevee"), default="cycles")
    parser.add_argument("--frames", type=int, default=350 if city else 72)
    parser.add_argument("--frame", type=int, help="Frame for still or dataset preview")
    modes = ("none", "still", "animation")
    if city:
        modes += ("main", "aerial", "both", "flyover")
    parser.add_argument("--render", choices=modes, default="none")
    parser.add_argument(
        "--dataset",
        action="store_true",
        help="Render EXR passes and camera/object metadata",
    )
    parser.add_argument(
        "--bake", action="store_true", help="Bake physics even without rendering"
    )
    if city:
        parser.add_argument(
            "--districts", type=int, choices=range(7, 18), default=11, metavar="7-17"
        )
        parser.add_argument("--tree-density", type=float, default=1.0)
        parser.add_argument(
            "--trees",
            type=Path,
            action="append",
            default=[],
            help="Import tree assets (.blend, .glb, .gltf, .obj); repeatable",
        )
        parser.add_argument("--no-clouds", action="store_true")
    elif name == "kitchen":
        parser.add_argument(
            "--simulation-resolution",
            type=int,
            default=32,
            help="Mantaflow domain resolution",
        )
    elif name == "sky":
        parser.add_argument(
            "--footage", type=Path, help="Optional background movie or still image"
        )
        parser.add_argument(
            "--track-point",
            nargs=2,
            type=float,
            metavar=("X", "Y"),
            help="Track a normalized footage feature from frame 1 (origin bottom-left)",
        )


def validate(parser, args):
    if args.threads < 0 or args.output.suffix.lower() != ".blend":
        parser.error("Threads must be nonnegative and output must be a .blend file")
    if args.scene == "film":
        if args.transition < 0 or any(not shot.is_dir() for shot in args.shots):
            parser.error(
                "Provide existing shot directories and a nonnegative transition length"
            )
        if args.audio and not args.audio.is_file():
            parser.error(f"Missing audio file: {args.audio}")
        return
    if args.resolution < 64 or args.samples < 1 or args.frames < 1:
        parser.error("Resolution >= 64, samples >= 1 and frames >= 1 required")
    if args.frame is not None and not 1 <= args.frame <= args.frames:
        parser.error("Still frame must fall within the animation range")
    if args.dataset and args.engine != "cycles":
        parser.error("Dataset rendering uses Cycles for object-index passes")
    if args.dataset and args.render == "both":
        parser.error("Choose main or aerial for a single-camera dataset")
    if args.scene == "city":
        if args.tree_density < 0:
            parser.error("Tree density must be nonnegative")
        for path in args.trees:
            if not path.is_file() or path.suffix.lower() not in {
                ".blend",
                ".gltf",
                ".glb",
                ".obj",
            }:
                parser.error(f"Unsupported or missing tree asset: {path}")
    elif args.scene == "kitchen" and args.simulation_resolution < 16:
        parser.error("Simulation resolution must be >= 16")
    elif args.scene == "sky":
        if args.footage and not args.footage.is_file():
            parser.error(f"Missing footage: {args.footage}")
        if args.track_point and (
            not args.footage or any(not 0 < p < 1 for p in args.track_point)
        ):
            parser.error(
                "Track point requires footage and normalized coordinates between 0 and 1"
            )


def parse(argv):
    parser = argparse.ArgumentParser(
        description="Generate, render and edit Blender scenes."
    )
    subparsers = parser.add_subparsers(dest="scene", required=True)
    for name, description in SCENES.items():
        subparser = subparsers.add_parser(
            name, help=description, description=description
        )
        parser_for(name, subparser)
    args = parser.parse_args(argv)
    validate(parser, args)
    return parser, args


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    parser, args = parse(argv)
    launch_blender(parser, args.blender, args.threads, args.output, argv)


if __name__ == "__main__":
    main()
