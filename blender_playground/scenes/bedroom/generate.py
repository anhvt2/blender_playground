"""A sunlit room with a pinned cloth curtain and dynamic hair rug."""

from math import sin, pi
import bpy

from blender_playground.core.cameras import area_light, camera, studio
from blender_playground.core.geometry import add_collection, bevel, box, ellipsoid, Mesh
from blender_playground.core.materials import material


def curtain(collection, scene, fabric):
    columns, rows = 24, 30
    mesh = Mesh()
    for row in range(rows + 1):
        for col in range(columns + 1):
            mesh.vertices.append(
                (
                    0.07 + 2.25 * col / columns,
                    1.37 + 0.065 * sin(col * pi / 3),
                    3.0 - 2.35 * row / rows,
                )
            )
    for row in range(rows):
        for col in range(columns):
            i = row * (columns + 1) + col
            mesh.polygon((i, i + 1, i + columns + 2, i + columns + 1), fabric, True)
    obj = mesh.object("Linen curtain", collection)
    pins = obj.vertex_groups.new(name="Curtain rod pins")
    pins.add(list(range(columns + 1)), 1, "REPLACE")
    modifier = obj.modifiers.new("Cloth simulation", "CLOTH")
    modifier.settings.vertex_group_mass = pins.name
    modifier.settings.quality = 6
    modifier.point_cache.frame_end = scene.frame_end
    modifier = obj.modifiers.new("Fabric smoothing", "SUBSURF")
    modifier.levels = modifier.render_levels = 1
    obj.modifiers.new("Fabric thickness", "SOLIDIFY").thickness = 0.012
    return obj


def build(scene, args):
    collection = add_collection("Bedroom")
    studio(scene, collection)
    wall = material(
        "Muted blue plaster", "7C9EA5", variation="A6B7B4", scale=2, bump=0.015
    )
    wood = material("Honey oak", "B5814C", variation="8A633E", scale=4, bump=0.02)
    white = material("Ivory cotton", "EEE6D7", roughness=0.87)
    teal = material(
        "Deep blue fabric", "315E65", roughness=0.87, variation="497C84", bump=0.03
    )
    gold = material("Golden rug fibers", "D7A260", roughness=0.9)
    floor = box("Oak floor", collection, (0, 0, -0.10), (6, 4, 0.2), wood)
    floor.modifiers.new("Floor collision", "COLLISION")
    for name, loc, size in [
        ("Left wall", (-2.96, 0, 1.7), (0.15, 4, 3.5)),
        ("Back left", (-1.5, 1.9, 1.7), (2.9, 0.15, 3.5)),
        ("Window sill wall", (1.47, 1.9, 0.35), (3, 0.15, 0.7)),
        ("Window header", (1.47, 1.9, 3.25), (3, 0.15, 0.5)),
    ]:
        box(name, collection, loc, size, wall)
    for x in (0.02, 1.48, 2.94):
        box("Window mullion", collection, (x, 1.87, 1.9), (0.08, 0.15, 2.4), white)
    area_light(
        "Window sunlight",
        collection,
        (1.5, 2.85, 2.1),
        (-0.8, -0.4, 0.7),
        900,
        2,
        (1, 0.87, 0.62),
    )
    bevel(
        box("Bed frame", collection, (-1.35, 0.45, 0.32), (2.2, 2.55, 0.52), wood), 0.08
    )
    bevel(
        box("Mattress", collection, (-1.35, 0.45, 0.69), (2.08, 2.4, 0.35), white), 0.12
    )
    bevel(
        box("Folded duvet", collection, (-1.35, -0.03, 0.93), (2.13, 1.48, 0.19), teal),
        0.08,
    )
    for x in (-1.88, -0.82):
        ellipsoid("Pillow", collection, (x, 1.15, 0.98), (0.47, 0.34, 0.16), white)
    box("Curtain rail", collection, (1.2, 1.37, 3.04), (2.43, 0.045, 0.045), wood)
    curtain(collection, scene, white)
    bpy.ops.object.effector_add(
        type="WIND", location=(1.2, 2.3, 1.6), rotation=(pi / 2, 0, 0)
    )
    wind = bpy.context.object
    wind.name = "Window breeze"
    wind.field.strength = 250
    wind.field.noise = 3
    bevel(
        box("Shag rug", collection, (1.15, -0.6, 0.04), (1.75, 1.75, 0.08), gold), 0.024
    )
    # Emit strands from an upward-facing mesh so the rug has physically simulated pile.
    mesh = Mesh()
    mesh.face([(-0.8, -0.8, 0), (0.8, -0.8, 0), (0.8, 0.8, 0), (-0.8, 0.8, 0)], gold)
    pile = mesh.object("Rug hair emitter", collection)
    pile.location = (1.15, -0.6, 0.081)
    bpy.context.view_layer.objects.active = pile
    bpy.ops.object.particle_system_add()
    particles = pile.particle_systems[-1]
    particles.settings.type = "HAIR"
    particles.settings.count = 1200
    particles.settings.hair_length = 0.25
    particles.settings.hair_step = 4
    particles.settings.root_radius = 0.8
    particles.settings.radius_scale = 0.015
    particles.settings.tip_radius = 0.12
    particles.seed = args.seed
    particles.use_hair_dynamics = True
    particles.settings.effector_weights.gravity = 0.2
    particles.settings.effector_weights.wind = 0.08
    particles.cloth.settings.bending_stiffness = 3
    particles.cloth.settings.mass = 0.1
    particles.point_cache.frame_end = scene.frame_end
    return {
        "main": camera(
            "Bedroom • window light", collection, (4.4, -6.5, 3.4), (0, 0.35, 1.1), 38
        )
    }
