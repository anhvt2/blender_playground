"""Launch Blender with the generator from a uv-managed Python environment."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
    parser.add_argument("--output", type=Path, default=Path("output/garden_city.blend"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--districts",
        type=int,
        choices=range(7, 18),
        default=11,
        metavar="7-17",
        help="Number of Voronoi sites per axis",
    )
    parser.add_argument("--tree-density", type=float, default=1.0)
    parser.add_argument(
        "--trees",
        type=Path,
        action="append",
        default=[],
        help="Import tree assets (.blend, .glb, .gltf, .obj); repeatable",
    )
    parser.add_argument(
        "--render", choices=("main", "aerial", "both", "none"), default="none"
    )
    parser.add_argument(
        "--resolution", type=int, default=1920, help="Render width in pixels"
    )
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--device", choices=("auto", "cpu", "gpu"), default="cpu")
    parser.add_argument("--no-clouds", action="store_true")
    args = parser.parse_args()
    if args.tree_density < 0 or args.resolution < 64 or args.samples < 1:
        parser.error(
            "Tree density must be nonnegative, resolution >= 64 and samples >= 1"
        )
    for path in args.trees:
        if not path.is_file() or path.suffix.lower() not in {
            ".blend",
            ".gltf",
            ".glb",
            ".obj",
        }:
            parser.error(f"Unsupported or missing tree asset: {path}")
    binary = shutil.which(args.blender)
    if not binary:
        parser.error("Blender executable not found. Pass --blender or set BLENDER.")
    args.output = args.output.resolve()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        binary,
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(Path(__file__).resolve().parents[2] / "blender_entry.py"),
        "--",
        "--output",
        str(args.output),
        "--seed",
        str(args.seed),
        "--districts",
        str(args.districts),
        "--tree-density",
        str(args.tree_density),
        "--render",
        args.render,
        "--resolution",
        str(args.resolution),
        "--samples",
        str(args.samples),
        "--device",
        args.device,
    ]
    for asset in args.trees:
        command.extend(("--trees", str(asset.resolve())))
    if args.no_clouds:
        command.append("--no-clouds")
    raise SystemExit(subprocess.call(command))


if __name__ == "__main__":
    main()
