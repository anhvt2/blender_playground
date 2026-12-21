# Development and demos

## Setup

Install Blender 4.5 LTS and `uv`. The demos were verified with Blender 4.5.17 on Linux. Blender's embedded Python supplies `bpy`, including the legacy particle hair dynamics used in the bedroom. The package has no Python dependencies.

```sh
uv sync
uv run playground --help
uv run playground kitchen --help
```

Set `BLENDER` or pass `--blender` to use another Blender installation. Cycles on CPU is the default. Pass `--device auto` or `--device gpu` for supported Cycles GPU devices, or `--engine eevee` for real-time rendering. `--threads 2` limits CPU rendering threads.

## Generate and inspect scenes

| Scene | Inspection points in Blender |
| --- | --- |
| City | Named geometry collections, material nodes, Geometry Nodes scatter modifiers, flyover camera |
| Playground | Robot armature, hand IK target, blink keyframes, baked rigid bodies and animated impact ball |
| Kitchen | Liquid and gas domains, source and collision modifiers, baked fluid mesh and combustion volume |
| Bedroom | Cloth pins, wind force, dynamic hair particle system, cached deformation |
| Sky | Tracked camera, spinning rotors, motion blur and compositor nodes |
| Film | Storyboard, image strips, crossfades, timeline markers and sound strip |

Every scene saves an editable `.blend`. Open it in Blender and choose the appropriate workspace to inspect or modify the setup. Simulations start at frame 1; render or use `--bake` to calculate their full frame range. Release existing baked caches in Blender before changing simulation settings. Keep the external kitchen cache directory with its `.blend` and update the domain cache paths if you move the files.

## Short cinematic reel

These commands render independent, low-resolution clips using CPU Cycles. Each clip is 24 FPS. A city preview uses fewer districts and trees than the normal generator. Increase resolution, samples, frame count and fluid resolution for production-quality shots.

```sh
uv run playground city --output output/reel/garden_city.blend --frames 24 --resolution 320 --samples 4 --threads 2 --districts 7 --tree-density 0.2 --no-clouds --render animation
uv run playground playground --output output/reel/playground.blend --frames 48 --resolution 320 --samples 4 --threads 2 --render animation
uv run playground kitchen --output output/reel/kitchen.blend --frames 48 --resolution 320 --samples 4 --threads 2 --simulation-resolution 32 --render animation
uv run playground bedroom --output output/reel/bedroom.blend --frames 48 --resolution 320 --samples 4 --threads 2 --render animation
uv run playground sky --output output/reel/sky.blend --frames 48 --resolution 320 --samples 4 --threads 2 --render animation
```

Generate just one still with `--render still`. For physics, rendering automatically bakes the simulations first. Use `--frame 30` to preview a specific frame in the configured range. Existing city options `--render main`, `aerial`, `both` and the `garden-city` command remain supported.

The output is organized by blend filename. An animation writes `0001.png` onward and a `frames.json` manifest to the sibling `<stem>_frames/` directory. The manifest distinguishes complete and interrupted renders and records the exact frame order.

## Live-action VFX

Supply a local background video or image. For feature tracking, select a distinctive point in the first source video frame using normalized coordinates, with `(0, 0)` at the bottom left. Use footage at 24 FPS and a clip at least as long as the generated animation. The compositor scales the plate to the render dimensions, tracks its selected feature with Blender's Movie Clip tracker, and translates the CGI layer by the measured screen-space motion. If the feature is lost, the last valid offset is held.

```sh
uv run playground sky --footage refs/clouds_demo.mp4 --track-point 0.33 0.54 --frames 36 --render animation
```

The local example clip, if present, is a four-second downscaled and retimed extract of [Clouds (time lapse)](https://commons.wikimedia.org/wiki/File:Clouds_(time_lapse).webm) by [Editor](https://www.youtube.com/user/Editor), licensed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The source clip lives in ignored `refs/`. Any suitable personal footage can be used in its place.

The generated sky scene stores the source movie clip and tracking markers. In the Movie Clip Editor, select the source clip and inspect or refine the track. For a full 3D camera solve, track multiple static scene features from a video with camera parallax, solve camera motion in Blender, orient the scene and use the solved camera for the CGI render. The automated demo uses a two-dimensional feature track and an independently animated virtual camera.

## Edit and export

Pass the rendered directories in the desired shot order. The first shot sets the output resolution and frame rate. Crossfades overlap adjacent shots by up to the requested number of frames. The storyboard Markdown references a representative frame from each shot and lists its timeline position.

```sh
uv run playground film --output output/reel/film.blend --shots \
  output/reel/garden_city_frames output/reel/kitchen_frames \
  output/reel/bedroom_frames output/reel/playground_frames output/reel/sky_frames \
  --transition 4 --threads 2
```

Add `--audio refs/filmmaking_demo.wav` or your own soundtrack to synchronize audio with the timeline. The film command generates `film.blend`, `film_storyboard.md` and an H.264 `film.mp4` with AAC audio when supplied. `--render none` generates the editable timeline and storyboard for previsualization before the final export.

## Synthetic data

```sh
uv run playground playground --output output/robot_data.blend --dataset --frames 48 --frame 32 --resolution 320
uv run playground playground --output output/robot_sequence.blend --dataset --frames 24 --resolution 320 --render animation
```

Dataset rendering uses Cycles and writes multilayer 32-bit EXR files to `<stem>_dataset/` with combined RGB, depth, world-space normals and object-index segmentation. The metadata JSON maps IDs to object names and contains per-frame camera-to-world, camera projection and object-to-world matrices. The transforms follow Blender's world and camera conventions. ID zero represents background. Geometry Nodes instances can share their prototype's object ID. The depth and object-index passes use Blender's native visibility and transparency behavior. Dataset rendering disables motion blur, camera depth of field and compositing to keep the uncomposited labels aligned with the geometry.

## Agent workflow and verification

An agent can run existing scene commands with different seeds, assets, frame ranges and render settings. To create a new experiment, add a small scene generator using Blender and the existing shared tools, register the scene, and run the same CLI. The saved scene provides persistent editable geometry, animation and camera state.

Verify a change through the normal CLI, reopen the resulting `.blend`, and inspect representative frames. Check evaluated geometry or poses for motion, baked physics caches, the rendered PNG manifest, EXR channels and segmentation IDs, and the final movie's duration, resolution and audio track. Run `ruff check` against changed Python files and `git diff --check`; Blender itself validates the embedded Python and scene construction during execution.

### Verified local run

The example artifacts in `output/filmmaking_demo/` are generated locally and ignored by Git. The assembled preview contains five shots, four crossfades and an original procedural audio bed. It exports as a 320 × 180 H.264 movie with 146 frames at 24 FPS and AAC audio. The corresponding `film.blend` opens with the sequence editor, and `film_storyboard.md` links the shot previews.

Verification included reopening all five scene files, a moving city camera, robot IK and block displacement, baked cloth and hair with evaluated deformation, baked liquid and gas with changing liquid mesh geometry, and a native 36-frame feature track on the cloud footage. Both Cycles and EEVEE rendered previews. The single-frame and animation EXR outputs were generated, and the robot EXR was inspected for RGB, depth, normal and object-index channels with segmentation IDs matching its JSON metadata. The original `garden-city --render both` entry point also rendered both views.
