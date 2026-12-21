# Blender Playground

A Python playground for generating editable cinematic scenes, simulations, synthetic training data and movies in Blender. The garden city is joined by an articulated robot, kitchen fluid and gas simulations, bedroom cloth and hair dynamics, and aerial visual effects.

The city is an independent reconstruction of visual references. You can keep optional reference images and video in `refs/`. Both that folder and generated `output/` files are local and ignored by Git.

## Run

Install Blender 4.5 LTS (verified with 4.5.17) and `uv`. Blender's embedded Python runs the scene generator, so the `uv` environment does not need a separate `bpy` installation.

```sh
uv sync
uv run playground city
```

Open `output/garden_city.blend` in Blender. A `.blend` file is Blender's editable scene format. In the 3D viewport, orbit with the middle mouse button, zoom with the scroll wheel, and use the Outliner (the object list) to explore the scene's named collections. Press Numpad 0 to switch to the active camera.

To render both city viewpoints at 1920 × 1080:

```sh
uv run playground city --render both --resolution 1920 --samples 48
```

For a quicker preview:

```sh
uv run playground city --render main --resolution 960 --samples 12 --tree-density 0.8
```

To generate a different city or use a different Blender executable:

```sh
uv run playground city --seed 73 --districts 10 --output output/alternate.blend
uv run playground city --blender /Applications/Blender.app/Contents/MacOS/Blender --device cpu
```

CPU rendering is the default. `--device auto` selects an available Cycles GPU. Use `--no-clouds` to omit the volumetric clouds. `uv run playground city --help` lists all options.

## Filmmaking demos

| Command | Capabilities |
| --- | --- |
| `playground city` | Procedural environments, Geometry Nodes, animated flyover |
| `playground playground` | Armature, inverse kinematics, expressions, rigid-body collisions |
| `playground kitchen` | Mantaflow liquid, smoke and fire |
| `playground bedroom` | Cloth, hair dynamics, cinematic lighting |
| `playground sky` | Animated drone, tracking camera, footage and compositor |
| `playground film` | Shot previews, crossfades, soundtrack and MP4 export |

Generate an editable scene and render a short preview animation:

```sh
uv run playground playground --render animation --frames 48 --resolution 320 --samples 4
uv run playground kitchen --render still --simulation-resolution 32
uv run playground bedroom --bake
uv run playground sky --engine eevee --render still
```

Each scene uses the same render options. `--render none` saves the editable scene, `--render still` renders the preview frame, and `--render animation` produces numbered PNG frames in `<output-stem>_frames/`. Physics is baked automatically for renders. Use `--frame` to select a still or dataset frame, and `--bake` to prepare a saved simulation without rendering.

For the complete workflow, including footage tracking, film assembly, audio, EXR data passes and verification, see [Development and demos](docs/DEVELOPMENT.md) and [Architecture](docs/ARCHITECTURE.md).

## Project layout

```text
blender_playground/
  core/           # Shared Blender tools
  scenes/
    city/         # Working garden-city generator
    kitchen/      # Liquid, smoke and fire
    bedroom/      # Cloth and hair physics
    playground/   # Robot rig and rigid bodies
    sky/          # Aerial cinematography and VFX
    film/         # Video sequencer and export
  cli.py          # Scene selection
  blender_entry.py
output/           # Local .blend files and renders
refs/             # Optional local reference media
```

Run `uv run playground --help` to list implemented scenes. The original `uv run garden-city` command remains available with the same options. For a new experiment, implement a generator in its scene directory, register it in `blender_playground/scenes/__init__.py`, and add scene-specific arguments to the shared CLI only as needed. Keep shared mesh, shader, camera and render tools in `core/`.

## Garden city implementation

| Source | Implementation |
| --- | --- |
| `blender_playground/core/geometry.py` | Reusable mesh primitives and collections |
| `blender_playground/core/materials.py` | Reusable material and shader construction |
| `blender_playground/core/cameras.py` | Camera creation and aiming |
| `blender_playground/core/rendering.py` | Cycles configuration, saving scenes and rendering views |
| `blender_playground/scenes/city/geometry.py` | Coordinate-based terrain height, Voronoi polygon clipping, inset plots and strip meshes |
| `blender_playground/scenes/city/layout.py` | Shared roads, sidewalks, markings, zoning, building setbacks and oriented footprint collision tests, forest and park scattering, lakes, civic garden |
| `blender_playground/scenes/city/buildings.py` | Randomized footprints, podiums, rectangular and round towers, stepped facade tiers, crowns, rooftop pools, mechanical equipment, courtyard blocks, villas, and a symmetric domed parliament |
| `blender_playground/scenes/city/materials.py` | Procedural noise, bump and wave textures for grass, stone, metal, glass, asphalt, foliage and water |
| `blender_playground/scenes/city/scatter.py` | Geometry Nodes groups that instance indexed collections at points carrying scale and heading attributes, tree prototypes, imported trees and vehicles |
| `blender_playground/scenes/city/generate.py` | Scene assembly, sun and sky, cloud volumes, two aerial cameras and animated flyover |
| `blender_playground/cli.py` | Shared generation and rendering options |
| `blender_playground/scenes/city/cli.py` | Original `garden-city` command alias |
| `blender_playground/core/launcher.py` | Launch Blender with a registered scene |

The tower generator follows the reference graph's footprint and parameters, facade tiers and crown, and roof assembly structure through Python functions. The rooftop pool is built from a deck, water basin and trim. The `CityScatter` modifiers in the saved file expose the asset library and size multiplier. The point meshes store `asset_index`, `heading`, and `instance_scale` attributes. Prototypes are stored in collections referenced by the node groups. They can be inspected from Blender's Outliner in Blender File mode and regenerated from the Python source.

The main and aerial cameras are ready to render. The reference images are 4K; use `--resolution 3840 --samples 96` for a comparable output size. Use `--render animation` to render the 350-frame, 24 FPS flyover, or specify `--frames` for a shorter preview.

## Trees

The original artist used imported trees. The visual references do not include the original tree models, so the default scene uses seeded procedural broadleaf prototypes. Supply your own tree files to use the imported-tree workflow:

```sh
uv run playground city --trees /path/to/oak.glb --trees /path/to/maple.obj --render main
```

Supported formats are `.blend`, `.glb`, `.gltf`, and `.obj`. Each input should contain a single complete tree. Its evaluated mesh geometry is combined and normalized to an 11-metre height, then scattered with varying heading and scale. Imported mesh materials are retained and external resources are packed into the saved blend when Blender supports packing them.
