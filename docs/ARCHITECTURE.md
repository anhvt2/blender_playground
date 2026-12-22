# Filmmaking playground

## Goal

Generate small, editable cinematic experiments with Blender's embedded Python. Each scene can be inspected, rendered independently and assembled into a short film. The project uses Blender's native geometry, animation, physics, render engines, compositor and video sequencer. Python dependencies remain empty.

## Approved scene plan

| Scene | Demonstration |
| --- | --- |
| City | Existing seeded procedural city, Geometry Nodes instancing, environment and animated flyover |
| Playground | Rigged articulated character, inverse kinematics, collisions and rigid-body destruction |
| Kitchen | Liquid, smoke and fire simulations, physical materials |
| Bedroom | Cloth, hair dynamics and cinematic lighting |
| Sky | Virtual cinematography, moving object, compositing with optional footage and motion tracking workflow |
| Film | Storyboard from shot previews, editing, audio and movie export |

Synthetic data uses the same scenes and cameras, with depth, normals, segmentation and camera metadata. An agent can use the same command-line entry points to regenerate scenes with different settings.

## Architecture

- The existing CLI selects a scene and launches Blender in background mode. Define scene options once and reuse the parser inside Blender. Keep the legacy `garden-city` command.
- `core/` holds the existing mesh, material, camera, launcher and render utilities. Expand render setup for EEVEE, Cycles, stills and frame sequences. Share only logic that is used by multiple generators.
- Each scene owns its setting, animation and simulation setup in one generator. The city retains its existing procedural modules.
- Save editable `.blend` files before rendering. Bake physics when rendering or explicitly requested, using a cache directory associated with the scene output.
- Use PNG frame sequences for editing and multilayer EXR for data passes. Keep generated media and external assets in ignored `output/` and `refs/` directories.
- Assemble existing frame sequences in Blender's video sequencer, with optional audio, transitions and H.264 movie export.

## Implementation and verification

1. Consolidate CLI argument definitions and extend the render workflow while preserving city commands.
2. Implement the playground rig and rigid bodies, kitchen fluid domains, bedroom cloth and hair, and sky compositing.
3. Implement synthetic-data rendering with camera and object metadata, and the film assembly command.
4. Generate, reopen and inspect every scene. Render low-resolution previews and short frame sequences, check evaluated motion and simulation caches, and export and inspect an assembled movie.
5. Document commands, preview settings and any version or footage constraints in the README and development guide.

The target is Blender 4.5 LTS. Both Cycles and EEVEE are available through the same CLI. Physics is intended for graphics demonstrations; numerical engineering validation has its own requirements. See the [development guide](DEVELOPMENT.md) for the commands, source footage and inspection steps.
