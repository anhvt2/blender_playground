"""Command-line entry point for the scene playground."""

import argparse
from importlib import import_module

from blender_playground.scenes import SCENES


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate a procedural Blender scene.")
    subparsers = parser.add_subparsers(dest="scene", required=True)
    for name, description in SCENES.items():
        scene_cli = import_module(f"blender_playground.scenes.{name}.cli")
        scene_parser = subparsers.add_parser(name, help=description, description=description)
        scene_cli.add_arguments(scene_parser)
        scene_parser.set_defaults(run=scene_cli.run, scene_parser=scene_parser)
    args = parser.parse_args(argv)
    args.run(args.scene_parser, args)


if __name__ == "__main__":
    main()
