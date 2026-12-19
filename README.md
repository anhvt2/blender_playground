# Procedural Garden City

A Blender reconstruction of the garden-city aerial renders in `refs/`. It builds the entire scene from a seed, using editable mesh assets, procedural materials and Geometry Nodes instancing. The reference screenshots and video describe the appearance and generator structure but contain no original `.blend` file or node data, so this project is an independent reconstruction.

## Run

Install Blender (developed with Blender 5.3.1) and `uv`. Blender's embedded Python runs the scene generator, so the `uv` environment does not need a separate `bpy` installation.

```sh
uv sync
uv run garden-city
```

Open `output/garden_city.blend` in Blender. To render both reference viewpoints at 1920 × 1080:

```sh
uv run garden-city --render both --resolution 1920 --samples 48
```

For a quicker preview:

```sh
uv run garden-city --render main --resolution 960 --samples 12 --tree-density 0.8
```

To generate a different city or use a different Blender executable:

```sh
uv run garden-city --seed 73 --districts 10 --output output/alternate.blend
uv run garden-city --blender /Applications/Blender.app/Contents/MacOS/Blender --device cpu
```

CPU rendering is the default. `--device auto` selects an available Cycles GPU. Use `--no-clouds` to omit the volumetric clouds. `uv run garden-city --help` lists all options.

## Scene generators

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
| `blender_playground/scenes/city/cli.py` | `uv` entry point and Blender process invocation |

The tower generator follows the reference graph's footprint and parameters, facade tiers and crown, and roof assembly structure through Python functions. The rooftop pool is built from a deck, water basin and trim. The `CityScatter` modifiers in the saved file expose the asset library and size multiplier. The point meshes store `asset_index`, `heading`, and `instance_scale` attributes. Prototypes are stored in collections referenced by the node groups. They can be inspected from Blender's Outliner in Blender File mode and regenerated from the Python source.

The main and aerial cameras are ready to render. The reference images are 4K; use `--resolution 3840 --samples 96` for a comparable output size. Select `Flyover • animated camera` as the active scene camera to render the 350-frame, 24 FPS flyover.

## Trees

The original artist used imported trees. The visual references do not include the original tree models, so the default scene uses seeded procedural broadleaf prototypes. Supply your own tree files to use the imported-tree workflow:

```sh
uv run garden-city --trees /path/to/oak.glb --trees /path/to/maple.obj --render main
```

Supported formats are `.blend`, `.glb`, `.gltf`, and `.obj`. Each input should contain a single complete tree. Its evaluated mesh geometry is combined and normalized to an 11-metre height, then scattered with varying heading and scale. Imported mesh materials are retained and external resources are packed into the saved blend when Blender supports packing them.
