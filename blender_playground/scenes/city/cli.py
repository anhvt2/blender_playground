"""Compatibility entry point for the original garden-city command."""

import sys
from blender_playground.cli import main as playground_main


def main(argv=None):
    playground_main(["city", *(sys.argv[1:] if argv is None else argv)])


if __name__ == "__main__":
    main()
