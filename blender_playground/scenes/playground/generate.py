"""An articulated robot launches a ball into a wall of dynamic blocks."""

import bpy

from blender_playground.core.cameras import camera, studio
from blender_playground.core.geometry import add_collection, bevel, box, ellipsoid
from blender_playground.core.materials import material


def rigid(obj, body_type="ACTIVE", shape="BOX"):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.rigidbody.object_add()
    obj.rigid_body.type = body_type
    obj.rigid_body.collision_shape = shape
    obj.rigid_body.friction = 0.65
    obj.rigid_body.collision_margin = 0.005
    return obj.rigid_body


def robot(collection, scene, paint, dark, eye):
    skeleton = bpy.data.armatures.new("Robot skeleton")
    rig = bpy.data.objects.new("Robot rig", skeleton)
    collection.objects.link(rig)
    rig.show_in_front = True
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bones = {}
    for name, head, tail, parent in [
        ("Body", (-1.9, 0, 0.65), (-1.9, 0, 1.65), None),
        ("Head", (-1.9, 0, 1.65), (-1.9, 0, 2.2), "Body"),
        ("Upper arm", (-1.48, 0, 1.58), (-1.03, 0, 1.22), "Body"),
        ("Forearm", (-1.03, 0, 1.22), (-0.58, 0, 1.52), "Upper arm"),
    ]:
        bone = skeleton.edit_bones.new(name)
        bone.head, bone.tail = head, tail
        if parent:
            bone.parent = bones[parent]
            bone.use_connect = name == "Forearm"
        bones[name] = bone
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    def attach(obj, bone):
        bpy.context.view_layer.update()
        world = obj.matrix_world.copy()
        obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", bone
        obj.matrix_world = world
        return obj

    attach(
        bevel(
            box("Torso", collection, (-1.9, 0, 1.18), (0.78, 0.53, 0.9), paint), 0.11
        ),
        "Body",
    )
    attach(
        bevel(
            box("Helmet", collection, (-1.9, 0, 1.98), (0.86, 0.66, 0.62), paint), 0.14
        ),
        "Head",
    )
    attach(
        bevel(
            box("Visor", collection, (-1.9, -0.34, 1.98), (0.67, 0.10, 0.31), dark),
            0.045,
        ),
        "Head",
    )
    for x in (-2.08, -1.72):
        pupil = attach(
            ellipsoid("Eye", collection, (x, -0.40, 1.98), (0.075, 0.025, 0.075), eye),
            "Head",
        )
        for frame, scale in [
            (1, 1),
            (max(1, scene.frame_end // 3), 0.08),
            (min(scene.frame_end, scene.frame_end // 3 + 2), 1),
        ]:
            pupil.scale.z = scale
            pupil.keyframe_insert(data_path="scale", frame=frame)
        attach(
            bevel(
                box("Leg", collection, (x, 0, 0.42), (0.22, 0.25, 0.62), dark), 0.045
            ),
            "Body",
        )
        attach(
            bevel(
                box("Foot", collection, (x, -0.10, 0.12), (0.34, 0.51, 0.22), paint),
                0.06,
            ),
            "Body",
        )
    for name in ("Upper arm", "Forearm"):
        bone = skeleton.bones[name]
        start, end = bone.head_local, bone.tail_local
        segment = ellipsoid(
            name + " shell",
            collection,
            (start + end) / 2,
            (0.14, 0.14, (end - start).length / 2 + 0.08),
            paint,
        )
        segment.rotation_euler = (end - start).to_track_quat("Z", "Y").to_euler()
        attach(segment, name)
        attach(
            ellipsoid(name + " joint", collection, start, (0.17, 0.17, 0.17), dark),
            name,
        )
    attach(
        ellipsoid(
            "Gripper",
            collection,
            skeleton.bones["Forearm"].tail_local,
            (0.19, 0.17, 0.17),
            dark,
        ),
        "Forearm",
    )
    attach(
        ellipsoid(
            "Other shoulder", collection, (-2.37, 0, 1.48), (0.19, 0.19, 0.21), dark
        ),
        "Body",
    )
    attach(
        ellipsoid("Other arm", collection, (-2.39, 0, 1.13), (0.15, 0.15, 0.39), paint),
        "Body",
    )

    target = bpy.data.objects.new("Hand IK target", None)
    collection.objects.link(target)
    target.empty_display_size = 0.2
    target.location = (-0.67, 0, 1.45)
    constraint = rig.pose.bones["Forearm"].constraints.new("IK")
    constraint.target, constraint.chain_count = target, 2
    for fraction, position in [
        (0, (-0.80, 0, 1.18)),
        (0.25, (-1.05, 0, 1.85)),
        (0.45, (-0.42, 0, 1.55)),
        (1, (-0.8, 0, 1.25)),
    ]:
        target.location = position
        target.keyframe_insert(
            data_path="location", frame=1 + round(fraction * (scene.frame_end - 1))
        )


def build(scene, args):
    collection = add_collection("Robot training yard")
    studio(scene, collection)
    ground = material("Slate court", "364B54", variation="58707A", scale=2, bump=0.025)
    paint = material("Enamel teal", "18B5AC", roughness=0.28, metallic=0.48)
    dark = material("Graphite joints", "263139", roughness=0.42, metallic=0.4)
    eye = material("Amber display", "FFD27F", roughness=0.2)
    shader = eye.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = eye.diffuse_color
    shader.inputs["Emission Strength"].default_value = 3
    clay = material(
        "Terracotta foam blocks", "E19353", roughness=0.8, variation="A84F38", scale=3
    )
    floor = box("Court", collection, (0, 0, -0.11), (9, 7, 0.2), ground)
    rigid(floor, "PASSIVE")
    robot(collection, scene, paint, dark, eye)
    for row in range(4):
        for column in range(3):
            block = bevel(
                box(
                    f"Block {row + 1}.{column + 1}",
                    collection,
                    (1.6, (column - 1) * 0.54, 0.22 + row * 0.44),
                    (0.48, 0.52, 0.43),
                    clay,
                ),
                0.025,
            )
            rigid(block)
    ball = ellipsoid(
        "Animated impact ball", collection, (-0.4, 0, 1.45), (0.24, 0.24, 0.24), eye
    )
    rigid(ball, shape="SPHERE").kinematic = True
    for fraction, x, z in [
        (0, -0.72, 1.35),
        (0.3, -0.65, 1.55),
        (0.6, 2.35, 1.0),
        (1, 3.25, 0.45),
    ]:
        ball.location = (x, 0, z)
        ball.keyframe_insert(
            data_path="location", frame=1 + round(fraction * (args.frames - 1))
        )
    scene.rigidbody_world.point_cache.frame_end = args.frames
    scene.rigidbody_world.substeps_per_frame = 8
    return {
        "main": camera(
            "Training yard • wide shot", collection, (4.7, -8, 3.6), (0.25, 0, 1.15), 42
        )
    }
