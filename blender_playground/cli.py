"""Shared command-line options, parsed both outside and inside Blender."""

import argparse
import os
from pathlib import Path
import sys

from blender_playground.core.launcher import launch_blender
from blender_playground.scenes import SCENES


def parser_for(name, parser):
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
    stem = "garden_city" if name == "city" else name
    parser.add_argument("--output", type=Path, default=Path(f"output/{stem}.blend"))
    city = name == "city"
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--resolution", type=int, default=1920 if city else 640)
    parser.add_argument("--samples", type=int, default=48 if city else 16)
    parser.add_argument("--device", choices=("auto", "cpu", "gpu"), default="cpu")
    parser.add_argument("--render", choices=("main", "aerial", "both", "none"), default="none")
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


def validate(parser, args):
    if args.resolution < 64 or args.samples < 1:
        parser.error("Resolution >= 64 and samples >= 1 required")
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


def parse(argv):
    parser = argparse.ArgumentParser(
        description="Generate a procedural Blender scene."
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
    launch_blender(parser, args.blender, args.output, argv)


if __name__ == "__main__":
    main()
