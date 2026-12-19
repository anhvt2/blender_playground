"""Geometry Nodes instancing, tree assets and traffic prototypes."""

import bpy
from math import pi, cos, sin
from random import Random
from blender_playground.core.geometry import Mesh, add_collection


def instance_points(name, placements, assets, parent):
    mesh = bpy.data.meshes.new(name + " • points")
    mesh.from_pydata([p[0] for p in placements], [], [])
    for key, kind, field, values in [
        ("asset_index", "INT", "value", [p[1] for p in placements]),
        (
            "heading",
            "FLOAT_VECTOR",
            "vector",
            [v for p in placements for v in (0, 0, p[2])],
        ),
        (
            "instance_scale",
            "FLOAT_VECTOR",
            "vector",
            [v for p in placements for v in p[3]],
        ),
    ]:
        attr = mesh.attributes.new(key, kind, "POINT")
        attr.data.foreach_set(field, values)
    obj = bpy.data.objects.new(name, mesh)
    parent.objects.link(obj)
    group = bpy.data.node_groups.new(name + " • CityScatter", "GeometryNodeTree")
    group.interface.new_socket(
        name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"
    )
    asset_socket = group.interface.new_socket(
        name="Assets", in_out="INPUT", socket_type="NodeSocketCollection"
    )
    asset_socket.default_value = assets
    scale_socket = group.interface.new_socket(
        name="Size multiplier", in_out="INPUT", socket_type="NodeSocketFloat"
    )
    scale_socket.default_value = 1
    scale_socket.min_value = 0
    scale_socket.max_value = 5
    group.interface.new_socket(
        name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"
    )
    n, l = group.nodes, group.links
    inp = n.new("NodeGroupInput")
    inp.location = (-660, 220)
    out = n.new("NodeGroupOutput")
    out.location = (480, 220)
    collection = n.new("GeometryNodeCollectionInfo")
    collection.location = (-420, 100)
    collection.inputs["Separate Children"].default_value = True
    collection.inputs["Reset Children"].default_value = True
    l.new(inp.outputs["Assets"], collection.inputs["Collection"])
    inst = n.new("GeometryNodeInstanceOnPoints")
    inst.location = (190, 220)
    inst.inputs["Pick Instance"].default_value = True
    l.new(inp.outputs["Geometry"], inst.inputs["Points"])
    l.new(collection.outputs["Instances"], inst.inputs["Instance"])
    for key, kind, target, y in [
        ("asset_index", "INT", "Instance Index", -140),
        ("heading", "FLOAT_VECTOR", "Rotation", -320),
        ("instance_scale", "FLOAT_VECTOR", "Scale", -500),
    ]:
        node = n.new("GeometryNodeInputNamedAttribute")
        node.data_type = kind
        node.inputs["Name"].default_value = key
        node.location = (-420, y)
        if target == "Scale":
            mult = n.new("ShaderNodeVectorMath")
            mult.operation = "SCALE"
            mult.location = (-130, y)
            l.new(node.outputs["Attribute"], mult.inputs[0])
            l.new(inp.outputs["Size multiplier"], mult.inputs["Scale"])
            l.new(mult.outputs["Vector"], inst.inputs["Scale"])
        else:
            l.new(node.outputs["Attribute"], inst.inputs[target])
    l.new(inst.outputs["Instances"], out.inputs["Geometry"])
    modifier = obj.modifiers.new("City scatter • indexed assets", "NODES")
    modifier.node_group = group
    obj["point_count"] = len(placements)
    return obj


def generated_trees(m, collection, seed):
    rng = Random(seed + 71)
    for i in range(12):
        mesh = Mesh()
        height = rng.uniform(9, 15)
        radius = rng.uniform(4.1, 6.4)
        mesh.profile(
            0,
            0,
            [
                (0, 0.23, 0.23),
                (height * 0.55, 0.13, 0.13),
                (height * 0.8, 0.035, 0.035),
            ],
            m["bark"],
            9,
            True,
        )
        for j in range(18):
            a = rng.uniform(0, 2 * pi)
            r = radius * rng.random() ** 0.5 * 0.79
            z = height * 0.58 + rng.uniform(-0.7, height * 0.32)
            size = rng.uniform(1.15, 2.35)
            leaf = m["leaves"][min(4, max(0, i % 5 + rng.choice([-1, 0, 0, 0, 1])))]
            mesh.ellipsoid(
                cos(a) * r,
                sin(a) * r,
                z,
                size * 1.3,
                size * 1.15,
                size * 1.25,
                leaf,
                8,
                4,
            )
        mesh.object(f"{i:03d} Broadleaf", collection)
    return 12


def imported_tree(path, collection, index, m):
    before = set(bpy.data.objects)
    if path.suffix.lower() == ".blend":
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            dst.objects = src.objects
        imported = [obj for obj in dst.objects if obj is not None]
        staging = add_collection("Tree import staging")
        for obj in imported:
            staging.objects.link(obj)
    else:
        if path.suffix.lower() in {".gltf", ".glb"}:
            bpy.ops.import_scene.gltf(filepath=str(path))
        else:
            bpy.ops.wm.obj_import(filepath=str(path))
        imported = list(set(bpy.data.objects) - before)
        staging = None
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = Mesh()
    uv_faces = []
    uv_names = set()
    for obj in imported:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        data = evaluated.to_mesh()
        verts = [tuple(evaluated.matrix_world @ v.co) for v in data.vertices]
        start = len(mesh.vertices)
        mesh.vertices.extend(verts)
        for poly in data.polygons:
            mat = (
                data.materials[poly.material_index]
                if poly.material_index < len(data.materials)
                else None
            )
            mesh.polygon(
                (start + i for i in poly.vertices),
                mat or m["leaves"][0],
                poly.use_smooth,
            )
            maps = {
                layer.name: [tuple(layer.data[i].uv) for i in poly.loop_indices]
                for layer in data.uv_layers
            }
            uv_names.update(maps)
            active = data.uv_layers.active
            uv_faces.append(
                (len(poly.loop_indices), maps, active.name if active else None)
            )
        evaluated.to_mesh_clear()
    if not mesh.vertices:
        raise ValueError(f"No mesh geometry in {path}")
    minx, miny, minz = (min(v[i] for v in mesh.vertices) for i in range(3))
    maxx, maxy, maxz = (max(v[i] for v in mesh.vertices) for i in range(3))
    scale = 11 / max(0.01, maxz - minz)
    mesh.vertices = [
        (
            (x - (minx + maxx) / 2) * scale,
            (y - (miny + maxy) / 2) * scale,
            (z - minz) * scale,
        )
        for x, y, z in mesh.vertices
    ]
    asset = mesh.object(f"{index:03d} {path.stem}", collection)
    for name in sorted(uv_names):
        layer = asset.data.uv_layers.new(name=name)
        coordinates = []
        for length, maps, active in uv_faces:
            coordinates.extend(maps.get(name, maps.get(active, [(0, 0)] * length)))
        layer.data.foreach_set(
            "uv", [value for coordinate in coordinates for value in coordinate]
        )
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    if staging:
        bpy.data.collections.remove(staging)


def tree_library(m, seed, paths):
    collection = add_collection("Vegetation • tree prototypes", False)
    if paths:
        for index, path in enumerate(paths):
            imported_tree(path, collection, index, m)
        return collection, len(paths)
    return collection, generated_trees(m, collection, seed)


def car_library(m):
    collection = add_collection("Traffic • prototypes", False)
    for i, paint in enumerate(m["car"]):
        mesh = Mesh()
        mesh.box(0, 0, 0.18, 4.5, 1.8, 0.68, paint)
        mesh.box(-0.25, 0, 0.85, 2.3, 1.58, 0.52, m["glass"][3])
        mesh.box(-0.25, 0, 1.37, 1.8, 1.45, 0.08, paint)
        for x in (-1.45, 1.45):
            for y in (-0.84, 0.84):
                mesh.box(x, y, 0, 0.65, 0.24, 0.55, m["dark"])
        mesh.object(f"{i:03d} Car", collection)
    return collection
