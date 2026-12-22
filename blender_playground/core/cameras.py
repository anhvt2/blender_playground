"""Create and aim Blender cameras."""

import bpy
from mathutils import Vector


def camera(name, collection, position, target, lens, *, clip_end=1000):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_end = clip_end
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = position
    aim(obj, target)
    return obj


def aim(obj, target):
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


def area_light(name, collection, position, target, power, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size, data.color = power, size, color
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = position
    aim(obj, target)
    return obj


def studio(scene, collection):
    scene.world = bpy.data.worlds.new("Studio ambient")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (
        0.19,
        0.23,
        0.3,
        1,
    )
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    area_light("Warm key", collection, (-3, -4, 6), (0, 0, 1), 1000, 4, (1, 0.87, 0.72))
    area_light("Cool rim", collection, (3, 3, 5), (0, 0, 1), 850, 3, (0.72, 0.84, 1))
