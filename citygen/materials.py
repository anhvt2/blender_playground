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


def palette():
    m = {}
    m["grass"] = material(
        "Ground • herbaceous landscape",
        "254d2c",
        variation="759646",
        scale=0.035,
        bump=0.16,
    )
    m["lawn"] = material(
        "Park • manicured lawn", "477b39", variation="8cae56", scale=0.16, bump=0.06
    )
    n = m["lawn"].node_tree.nodes
    l = m["lawn"].node_tree.links
    wave = n.new("ShaderNodeTexWave")
    wave.location = (-680, 380)
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 0.10
    l.new(n.get("Texture Coordinate").outputs["Object"], wave.inputs["Vector"])
    mix = n.new("ShaderNodeMixRGB")
    mix.location = (-160, 180)
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.24
    l.new(n.get("Color Ramp").outputs[0], mix.inputs[1])
    l.new(wave.outputs["Color"], mix.inputs[2])
    l.new(mix.outputs[0], n.get("Principled BSDF").inputs["Base Color"])
    m["asphalt"] = material(
        "Road • asphalt", "50585c", variation="747b79", scale=1.8, bump=0.02
    )
    m["paving"] = material(
        "Paving • pale limestone", "b9bbb0", variation="e0dcd0", scale=0.7, bump=0.025
    )
    m["stone"] = material(
        "Facade • ivory limestone", "c1c4bf", variation="f0eee1", scale=0.9, bump=0.018
    )
    m["trim"] = material(
        "Facade • white cornice", "e5e9e5", 0.52, variation="faf9f1", scale=0.33
    )
    m["roof"] = material(
        "Roof • lead gray membrane", "657572", variation="a3ada4", scale=0.45, bump=0.04
    )
    m["terracotta"] = material(
        "Roof • terracotta", "7f554b", variation="b58c77", scale=0.7, bump=0.03
    )
    m["metal"] = material("Facade • anodized aluminum", "9baeb3", 0.31, 0.6)
    m["dark"] = material("Roof • dark mullions", "34454c", 0.4, 0.4)
    m["glass"] = [
        material(f"Glazing • {name}", hexval, 0.21, 0.30, variation=var, scale=0.3)
        for name, hexval, var in [
            ("blue", "3a6f91", "9cc4d8"),
            ("teal", "32696d", "8ab6c3"),
            ("silver", "63889f", "c1d7df"),
            ("shadow", "293945", "526e7a"),
        ]
    ]
    m["wood"] = material(
        "Roof • timber deck", "8f6845", variation="b49770", scale=1, bump=0.025
    )
    m["water"] = material(
        "Pool • turquoise water",
        "008ba4",
        0.17,
        0.16,
        variation="23c8c5",
        scale=0.14,
        bump=0.025,
    )
    m["lake"] = material(
        "Lake • deep blue",
        "007f9a",
        0.18,
        0.1,
        variation="24c3bd",
        scale=0.045,
        bump=0.055,
    )
    m["paint"] = material("Road • lane paint", "e8e6d3", 0.7)
    m["earth"] = material(
        "Park • gravel paths", "b9ac83", variation="d5c7a2", scale=1, bump=0.05
    )
    m["bark"] = material(
        "Tree • bark", "59432a", variation="86744d", scale=0.7, bump=0.06
    )
    m["leaves"] = [
        material(f"Canopy • {name}", a, 0.83, variation=b, scale=1.6, bump=0.10)
        for name, a, b in [
            ("deep green", "18472d", "548746"),
            ("oak", "2a6036", "7c9a49"),
            ("lime", "457b33", "8ba548"),
            ("gold", "53612b", "b2a34b"),
            ("evergreen", "1c4538", "53794f"),
        ]
    ]
    m["car"] = [
        material(f"Vehicle • {i}", v, 0.26, 0.35)
        for i, v in enumerate(
            ["ecece1", "333d47", "8399a6", "b95031", "b3a996", "45716b"]
        )
    ]
    return m
