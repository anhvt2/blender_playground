"""Mesh construction and Blender collections, in metres."""

from math import cos, sin, pi
import bpy


def add_collection(name, parent=None):
    collection = bpy.data.collections.new(name)
    if parent is not False:
        (parent or bpy.context.scene.collection).children.link(collection)
    return collection


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.indices = []
        self.materials = []
        self.smooth = []

    def face(self, corners, material, smooth=False):
        start = len(self.vertices)
        self.vertices.extend(corners)
        self.polygon(range(start, len(self.vertices)), material, smooth)

    def polygon(self, indices, material, smooth=False):
        if material not in self.materials:
            self.materials.append(material)
        self.faces.append(tuple(indices))
        self.indices.append(self.materials.index(material))
        self.smooth.append(smooth)

    def box(self, x, y, z, w, d, h, material, angle=0):
        c, s = cos(angle), sin(angle)
        start = len(self.vertices)
        for height in (z, z + h):
            for dx, dy in (
                (-w / 2, -d / 2),
                (w / 2, -d / 2),
                (w / 2, d / 2),
                (-w / 2, d / 2),
            ):
                self.vertices.append((x + dx * c - dy * s, y + dx * s + dy * c, height))
        for f in (
            (3, 2, 1, 0),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ):
            self.polygon((start + i for i in f), material)

    def profile(self, x, y, rings, material, sides=32, smooth=False, angle=0):
        start = len(self.vertices)
        for z, rx, ry in rings:
            for i in range(sides):
                a = angle + 2 * pi * i / sides
                self.vertices.append((x + rx * cos(a), y + ry * sin(a), z))
        self.polygon((start + i for i in reversed(range(sides))), material)
        for k in range(len(rings) - 1):
            for i in range(sides):
                j = (i + 1) % sides
                lower, upper = start + k * sides, start + (k + 1) * sides
                self.polygon(
                    (lower + i, lower + j, upper + j, upper + i), material, smooth
                )
        last = start + (len(rings) - 1) * sides
        self.polygon((last + i for i in range(sides)), material)

    def cylinder(self, x, y, z, r, h, material, sides=24, smooth=False):
        self.profile(x, y, [(z, r, r), (z + h, r, r)], material, sides, smooth)

    def ellipsoid(self, x, y, z, rx, ry, rz, material, sides=9, bands=5):
        rings = [
            (
                z + rz * sin(-pi / 2 + pi * i / bands),
                max(0.001, rx * cos(-pi / 2 + pi * i / bands)),
                max(0.001, ry * cos(-pi / 2 + pi * i / bands)),
            )
            for i in range(bands + 1)
        ]
        self.profile(x, y, rings, material, sides, True)

    def object(self, name, collection):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.vertices, [], self.faces)
        for material in self.materials:
            data.materials.append(material)
        data.polygons.foreach_set("material_index", self.indices)
        data.polygons.foreach_set("use_smooth", self.smooth)
        data.update()
        obj = bpy.data.objects.new(name, data)
        collection.objects.link(obj)
        return obj


def box(name, collection, location, size, material):
    """A centered box with an independent transform for animation and physics."""
    mesh = Mesh()
    w, d, h = size
    mesh.box(0, 0, -h / 2, w, d, h, material)
    obj = mesh.object(name, collection)
    obj.location = location
    return obj


def ellipsoid(name, collection, location, radii, material):
    mesh = Mesh()
    mesh.ellipsoid(0, 0, 0, *radii, material, sides=32, bands=16)
    obj = mesh.object(name, collection)
    obj.location = location
    return obj


def bevel(obj, width):
    modifier = obj.modifiers.new("Rounded edges", "BEVEL")
    modifier.width = width
    modifier.segments = 3
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj
