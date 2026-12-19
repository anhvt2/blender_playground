"""Procedural surface shaders. All colors are specified in sRGB."""

import bpy


def color(hex_value):
    values = [int(hex_value[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(
        v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values
    ) + (1,)


def material(
    name, base, roughness=0.65, metallic=0, variation=None, scale=0.25, bump=0
):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color(base)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color(base)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    coord = nodes.new("ShaderNodeTexCoord")
    coord.location = (-900, 0)
    if variation:
        detail = nodes.new("ShaderNodeTexNoise")
        detail.location = (-680, 130)
        detail.inputs["Scale"].default_value = scale
        detail.inputs["Detail"].default_value = 4
        links.new(coord.outputs["Object"], detail.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-420, 130)
        ramp.color_ramp.elements[0].position = 0.18
        ramp.color_ramp.elements[0].color = color(base)
        ramp.color_ramp.elements[1].position = 0.82
        ramp.color_ramp.elements[1].color = color(variation)
        links.new(detail.outputs["Fac"], ramp.inputs[0])
        links.new(ramp.outputs[0], shader.inputs["Base Color"])
    if bump:
        grain = nodes.new("ShaderNodeTexNoise")
        grain.location = (-680, -160)
        grain.inputs["Scale"].default_value = 5
        grain.inputs["Detail"].default_value = 2
        links.new(coord.outputs["Object"], grain.inputs["Vector"])
        normal = nodes.new("ShaderNodeBump")
        normal.location = (-350, -160)
        normal.inputs["Strength"].default_value = 0.35
        normal.inputs["Distance"].default_value = bump
        links.new(grain.outputs["Fac"], normal.inputs["Height"])
        links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    shader.location = (0, 80)
    nodes.get("Material Output").location = (300, 80)
    return mat
