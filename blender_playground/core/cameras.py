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
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )
    return obj
