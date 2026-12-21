"""Entry script executed by Blender's bundled Python interpreter."""

from importlib import import_module
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from blender_playground.cli import parse


def main():
    _, args = parse(sys.argv[sys.argv.index("--") + 1 :])
    args.output = args.output.resolve()
    generator = import_module(f"blender_playground.scenes.{args.scene}.generate")
    generator.main(args)


if __name__ == "__main__":
    main()
