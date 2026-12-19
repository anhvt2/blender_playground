"""Entry script executed by Blender's bundled Python interpreter."""

from importlib import import_module
from pathlib import Path
import sys

# Blender runs this file directly, outside the uv Python environment.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from blender_playground.scenes import SCENES


def main():
    scene, *args = sys.argv[sys.argv.index("--") + 1 :]
    if scene not in SCENES:
        raise ValueError(f"Unknown or unavailable scene: {scene}")
    generator = import_module(f"blender_playground.scenes.{scene}.generate")
    generator.main(args)


if __name__ == "__main__":
    main()
