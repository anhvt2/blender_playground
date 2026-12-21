"""Mantaflow liquid pour and a gas domain with fire and smoke."""

import bpy
from blender_playground.core.cameras import camera, studio
from blender_playground.core.geometry import add_collection, bevel, box, ellipsoid
from blender_playground.core.materials import material


def fluid(obj, kind):
    modifier = obj.modifiers.new(kind.title(), "FLUID")
    modifier.fluid_type = kind
    return modifier


def domain(collection, args, name, location, size, kind, mat):
    obj = box(name, collection, location, size, mat)
    settings = fluid(obj, "DOMAIN").domain_settings
    settings.domain_type = kind
    settings.resolution_max = args.simulation_resolution
    settings.cache_type = "ALL"
    settings.cache_frame_start, settings.cache_frame_end = 1, args.frames
    settings.cache_directory = str(
        args.output.with_name(args.output.stem + "_cache") / kind.lower()
    )
    settings.cache_data_format = "UNI"
    if kind == "LIQUID":
        settings.use_mesh = True
        settings.mesh_scale = 2
    else:
        settings.use_adaptive_domain = True
    obj.display_type = "WIRE"
    return obj


def emitter(collection, name, location, radii, mat, kind):
    obj = ellipsoid(name, collection, location, radii, mat)
    settings = fluid(obj, "FLOW").flow_settings
    settings.flow_type = kind
    settings.flow_behavior = "INFLOW"
    obj.hide_render = True
    obj.display_type = "WIRE"
    return settings


def build(scene, args):
    collection = add_collection("Kitchen experiments")
    studio(scene, collection)
    wood = material("Walnut worktop", "7D5137", variation="B07B51", scale=3, bump=0.02)
    tile = material("Cream backsplash", "DCD5C6", roughness=0.8)
    metal = material("Brushed steel", "A5B8B8", roughness=0.25, metallic=0.8)
    glass = material("Thick glass", "E5F8FF", roughness=0.08)
    glass.node_tree.nodes["Principled BSDF"].inputs[
        "Transmission Weight"
    ].default_value = 1
    water = material("Water", "82C9E6", roughness=0.09)
    shader = water.node_tree.nodes["Principled BSDF"]
    shader.inputs["Transmission Weight"].default_value = 0.92
    shader.inputs["IOR"].default_value = 1.333
    volume = bpy.data.materials.new("Combustion volume")
    volume.use_nodes = True
    nodes, links = volume.node_tree.nodes, volume.node_tree.links
    nodes.clear()
    smoke = nodes.new("ShaderNodeVolumePrincipled")
    smoke.inputs["Density"].default_value = 4
    smoke.inputs["Blackbody Intensity"].default_value = 1
    smoke.inputs["Emission Color"].default_value = (1, 0.14, 0.015, 1)
    flame = nodes.new("ShaderNodeAttribute")
    flame.attribute_name = "flame"
    intensity = nodes.new("ShaderNodeMath")
    intensity.operation = "MULTIPLY"
    intensity.inputs[1].default_value = 6
    links.new(flame.outputs["Fac"], intensity.inputs[0])
    links.new(intensity.outputs[0], smoke.inputs["Emission Strength"])
    links.new(
        smoke.outputs["Volume"], nodes.new("ShaderNodeOutputMaterial").inputs["Volume"]
    )
    bevel(box("Worktop", collection, (0, 0, -0.12), (5.6, 2.9, 0.24), wood), 0.065)
    box("Backsplash", collection, (0, 1.49, 1.45), (5.6, 0.12, 3.0), tile)
    # An open glass vessel, with collision surfaces matching the visible walls.
    for name, loc, size in [
        ("Base", (-1.18, 0, 0.10), (1.12, 1.12, 0.16)),
        ("Left", (-1.70, 0, 0.49), (0.10, 1.12, 0.8)),
        ("Right", (-0.66, 0, 0.49), (0.10, 1.12, 0.8)),
        ("Front", (-1.18, -0.52, 0.49), (1.12, 0.10, 0.8)),
        ("Back", (-1.18, 0.52, 0.49), (1.12, 0.10, 0.8)),
    ]:
        wall = box("Glass " + name, collection, loc, size, glass)
        fluid(wall, "EFFECTOR")
    bevel(
        box("Water spout", collection, (-1.18, 0.15, 2.06), (0.35, 0.62, 0.23), metal),
        0.065,
    )
    box("Spout support", collection, (-1.18, 0.44, 1.75), (0.20, 0.20, 0.65), metal)
    domain(
        collection,
        args,
        "Liquid domain",
        (-1.18, 0, 1.07),
        (1.65, 1.65, 2.12),
        "LIQUID",
        water,
    )
    flow = emitter(
        collection,
        "Water inflow",
        (-1.18, -0.1, 1.86),
        (0.18, 0.18, 0.17),
        water,
        "LIQUID",
    )
    flow.use_initial_velocity = True
    flow.velocity_coord = (0, 0, -1.2)
    flow.use_inflow = True
    flow.keyframe_insert(data_path="use_inflow", frame=1)
    flow.use_inflow = False
    flow.keyframe_insert(data_path="use_inflow", frame=max(2, int(args.frames * 0.65)))
    bevel(box("Burner", collection, (1.25, 0, 0.13), (1.30, 1.2, 0.25), metal), 0.08)
    ellipsoid("Burner plate", collection, (1.25, 0, 0.28), (0.43, 0.43, 0.07), metal)
    domain(
        collection,
        args,
        "Gas domain",
        (1.25, 0, 1.32),
        (1.85, 1.85, 2.5),
        "GAS",
        volume,
    )
    gas = emitter(
        collection,
        "Fire and smoke source",
        (1.25, 0, 0.43),
        (0.29, 0.29, 0.18),
        metal,
        "BOTH",
    )
    gas.fuel_amount = 1.5
    gas.temperature = 1.7
    gas.smoke_color = (0.34, 0.34, 0.34)
    return {
        "main": camera(
            "Kitchen • simulation close-up",
            collection,
            (3.3, -6.5, 3.4),
            (0, 0, 1.05),
            48,
        )
    }
