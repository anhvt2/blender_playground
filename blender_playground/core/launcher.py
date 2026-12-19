"""Launch a registered scene inside Blender's Python environment."""

from pathlib import Path
import shutil
import subprocess


def launch_blender(parser, blender, scene, output, arguments):
    binary = shutil.which(blender)
    if not binary:
        parser.error("Blender executable not found. Pass --blender or set BLENDER.")
    output.parent.mkdir(parents=True, exist_ok=True)
    entry = Path(__file__).resolve().parents[1] / "blender_entry.py"
    command = [
        binary,
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(entry),
        "--",
        scene,
        "--output",
        str(output),
        *arguments,
    ]
    raise SystemExit(subprocess.call(command))
