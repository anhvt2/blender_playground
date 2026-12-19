"""City terrain and planar layout utilities, in metres."""

from math import cos, sin, pi, hypot
from mathutils import noise, Vector


def terrain_z(x, y):
    # The central city is gently graded, with rolling ground at the outskirts.
    distance = max(abs(x), abs(y))
    outer = max(0, min(1, (distance - 1550) / 1200))
    return (
        0.65 * sin(x / 250) * cos(y / 290)
        + 0.35 * sin((x + y) / 185)
        + outer * 55 * noise.fractal(Vector((x / 800, y / 800, 0.3)), 1, 2, 3)
    )


def clip_polygon(polygon, nx, ny, limit):
    result = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        da, db = a[0] * nx + a[1] * ny - limit, b[0] * nx + b[1] * ny - limit
        if da <= 0:
            result.append(a)
        if (da <= 0) != (db <= 0):
            t = da / (da - db)
            result.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return result


def voronoi(sites, extent):
    bounds = [
        (-extent, -extent),
        (extent, -extent),
        (extent, extent),
        (-extent, extent),
    ]
    for x, y in sites:
        polygon = bounds[:]
        for u, v in sites:
            if (x, y) == (u, v):
                continue
            polygon = clip_polygon(
                polygon, u - x, v - y, (u * u + v * v - x * x - y * y) / 2
            )
            if not polygon:
                break
        if len(polygon) >= 3:
            yield (x, y), polygon


def inset(polygon, distance):
    result = polygon[:]
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = hypot(dx, dy)
        if length < 0.001:
            continue
        nx, ny = dy / length, -dx / length
        result = clip_polygon(result, nx, ny, a[0] * nx + a[1] * ny - distance)
    return result


def point_inside(point, polygon, margin=0):
    x, y = point
    return all(
        (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])
        >= margin * hypot(b[0] - a[0], b[1] - a[1])
        for a, b in zip(polygon, polygon[1:] + polygon[:1])
    )


def center(polygon):
    return (
        sum(p[0] for p in polygon) / len(polygon),
        sum(p[1] for p in polygon) / len(polygon),
    )


def area(polygon):
    return (
        abs(
            sum(
                a[0] * b[1] - b[0] * a[1]
                for a, b in zip(polygon, polygon[1:] + polygon[:1])
            )
        )
        / 2
    )


def surface(mesh, polygon, material, offset):
    if len(polygon) < 3:
        return
    c = center(polygon)
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        mesh.face([(x, y, terrain_z(x, y) + offset) for x, y in (a, b, c)], material)


def strip(mesh, a, b, width, material, offset=0.8):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    if length < 0.01:
        return
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    sections = max(1, int(length / 12))
    for i in range(sections):
        t, u = i / sections, (i + 1) / sections
        vertices = [
            (a[0] + dx * k + nx * sign, a[1] + dy * k + ny * sign)
            for k, sign in ((t, -1), (u, -1), (u, 1), (t, 1))
        ]
        mesh.face([(x, y, terrain_z(x, y) + offset) for x, y in vertices], material)


def rectangle(x, y, w, d, angle=0):
    c, s = cos(angle), sin(angle)
    return [
        (x + u * c - v * s, y + u * s + v * c)
        for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))
    ]
