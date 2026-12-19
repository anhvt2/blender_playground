"""Entry script executed by Blender's bundled Python interpreter."""

from pathlib import Path
import sys

# Blender runs this file directly, outside the uv Python environment.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from blender_playground.scenes.city.generate import main


if __name__ == "__main__":
    main()
