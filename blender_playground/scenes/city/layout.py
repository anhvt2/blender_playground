"""Voronoi road network, zoning, plot subdivision and landscape placement."""

from math import atan2, cos, sin, pi, hypot, exp
from random import Random
from blender_playground.core.geometry import Mesh, add_collection
from .geometry import (
    terrain_z,
    voronoi,
    inset,
    point_inside,
    center,
    area,
    surface,
    strip,
    rectangle,
)
from .buildings import civic_complex, civic_annex, building_library
from .scatter import instance_points, tree_library, car_library
from mathutils import Vector, noise


EXTENT = 1630


class Occupancy:
    def __init__(self):
        self.cells = {}

    def nearby(self, x, y, r):
        for i in range(int((x - r) // 40), int((x + r) // 40) + 1):
            for j in range(int((y - r) // 40), int((y + r) // 40) + 1):
                yield from self.cells.get((i, j), ())

    def add(self, x, y, w, d, angle):
        radius = hypot(w, d) / 2
        item = (x, y, w, d, angle)
        for i in range(int((x - radius) // 40), int((x + radius) // 40) + 1):
            for j in range(int((y - radius) // 40), int((y + radius) // 40) + 1):
                self.cells.setdefault((i, j), []).append(item)

    def clear(self, x, y, w, d, angle):
        # Separating-axis test for two oriented rectangles.
        for ox, oy, ow, od, oa in self.nearby(x, y, hypot(w, d) / 2):
            dx, dy = ox - x, oy - y
            for a in (angle, angle + pi / 2, oa, oa + pi / 2):
                distance = abs(dx * cos(a) + dy * sin(a))
                r1 = (w * abs(cos(a - angle)) + d * abs(sin(a - angle))) / 2
                r2 = (ow * abs(cos(a - oa)) + od * abs(sin(a - oa))) / 2
                if distance >= r1 + r2:
                    break
            else:
                return False
        return True


def terrain(m, collection):
    mesh = Mesh()
    size = 3000
    steps = 250
    for j in range(steps + 1):
        y = -size + 2 * size * j / steps
        for i in range(steps + 1):
            x = -size + 2 * size * i / steps
            mesh.vertices.append((x, y, terrain_z(x, y)))
    for j in range(steps):
        for i in range(steps):
            a = j * (steps + 1) + i
            mesh.polygon((a, a + 1, a + steps + 2, a + steps + 1), m["grass"], True)
    mesh.object("Graded terrain", collection)


def lake(mesh, m, occ, rng, x, y, rx, ry):
    if not occ.clear(x, y, rx * 2 + 6, ry * 2 + 6, 0):
        return
    occ.add(x, y, rx * 2 + 6, ry * 2 + 6, 0)
    z = terrain_z(x, y) + 1.1
    points = []
    for i in range(42):
        a = 2 * pi * i / 42
        k = 1 + 0.1 * sin(a * 3) + 0.07 * cos(a * 5)
        points.append((x + rx * k * cos(a), y + ry * k * sin(a)))
    mesh.face([(a, b, z) for a, b in points], m["lake"])
    for a, b in zip(points, points[1:] + points[:1]):
        strip(mesh, a, b, 2.3, m["earth"], 1.15)


def generate(m, seed, districts, density, tree_paths):
    rng = Random(seed)
    ground = add_collection("01 • Terrain and parks")
    roads = add_collection("02 • Street network")
    architecture = add_collection("03 • Architecture")
    vegetation = add_collection("04 • Vegetation")
    traffic = add_collection("05 • Traffic")
    detail = Mesh()
    road_mesh = Mesh()
    marking = Mesh()
    terrain(m, ground)
    library, assets = building_library(m, seed)
    tree_assets, tree_count = tree_library(m, seed, tree_paths)
    cars = car_library(m)
    building_points = []
    tree_points = []
    car_points = []
    occ = Occupancy()
    step = 2 * EXTENT / districts
    sites = [
        (
            -EXTENT + (i + 0.5) * step + rng.uniform(-0.34, 0.34) * step,
            -EXTENT + (j + 0.5) * step + rng.uniform(-0.34, 0.34) * step,
        )
        for j in range(districts)
        for i in range(districts)
    ]
    # Anchor the civic district and keep its neighbouring sites at a suitable distance.
    civic = (145, -430)
    sites = [
        s
        for s in sites
        if hypot(s[0] - civic[0], s[1] - civic[1]) > max(step * 0.8, 420)
    ]
    sites.append(civic)
    parcels = list(voronoi(sites, EXTENT))
    unique_edges = set()

    def place(index, x, y, angle, scale, polygon):
        kind, w, d = assets[index]
        w *= scale
        d *= scale
        if not all(
            point_inside(p, polygon, 2) for p in rectangle(x, y, w + 3, d + 3, angle)
        ):
            return False
        if not occ.clear(x, y, w + 5, d + 5, angle):
            return False
        occ.add(x, y, w + 5, d + 5, angle)
        building_points.append(
            ((x, y, terrain_z(x, y) + 0.85), index, angle, (scale, scale, scale))
        )
        # Small foundation packs up to the locally graded site.
        detail.box(
            x, y, terrain_z(x, y) - 0.15, w * 0.95, d * 0.95, 1.1, m["paving"], angle
        )
        return True

    for site, polygon in parcels:
        road_width = 19 if abs(site[0]) < 900 else 15
        plot = inset(polygon, road_width / 2 + 4)
        if len(plot) < 3 or area(plot) < 150:
            continue
        # Each street is created once; wide shoulders and sidewalk meet at junctions.
        for a, b in zip(polygon, polygon[1:] + polygon[:1]):
            key = tuple(
                sorted((tuple(round(v, 2) for v in a), tuple(round(v, 2) for v in b)))
            )
            if key in unique_edges:
                continue
            unique_edges.add(key)
            length = hypot(b[0] - a[0], b[1] - a[1])
            if length < 3:
                continue
            angle = atan2(b[1] - a[1], b[0] - a[0])
            dx, dy = cos(angle), sin(angle)
            strip(road_mesh, a, b, road_width + 8, m["paving"], 0.8)
            strip(road_mesh, a, b, road_width, m["asphalt"], 0.92)
            if length > 32:
                for pos in range(16, int(length) - 15, 15):
                    p = (a[0] + pos * dx, a[1] + pos * dy)
                    strip(
                        marking,
                        p,
                        (p[0] + 5 * dx, p[1] + 5 * dy),
                        0.22,
                        m["paint"],
                        1.02,
                    )
                for s in (-1, 1):
                    for pos in range(27, int(length) - 24, 23):
                        if rng.random() < 0.36:
                            x = a[0] + pos * dx - s * dy * road_width * 0.28
                            y = a[1] + pos * dy + s * dx * road_width * 0.28
                            car_points.append(
                                (
                                    (x, y, terrain_z(x, y) + 1.04),
                                    rng.randrange(len(m["car"])),
                                    angle + (pi if s == 1 else 0),
                                    (1, 1, 1),
                                )
                            )
        cx, cy = center(plot)
        if site == civic:
            surface(detail, plot, m["lawn"], 0.24)
            # The civic complex faces the lower foreground and has a formal garden behind it.
            x, y = civic
            parliament = civic_complex(
                m, architecture, x, y - 55, terrain_z(x, y - 55) + 0.75
            )
            parliament.scale = (1.65, 1.65, 1.65)
            occ.add(x, y - 55, 300, 115, 0)
            for yy in (-120, 15, 155):
                strip(detail, (x - 140, y + yy), (x + 140, y + yy), 8, m["paving"], 0.8)
                occ.add(x, y + yy, 280, 11, 0)
            strip(detail, (x, y - 145), (x, y + 155), 15, m["paving"], 0.85)
            occ.add(x, y + 30, 23, 240, 0)
            for sign in (-1, 1):
                xx = x + sign * 84
                civic_annex(m, architecture, xx, y + 56, terrain_z(xx, y + 56) + 0.8)
                occ.add(xx, y + 56, 59, 48, 0)
            lake(detail, m, occ, rng, x - 86, y + 119, 48, 26)
            lake(detail, m, occ, rng, x + 88, y + 119, 37, 23)
            occ.add(x, y + 21, 261, 271, 0)
            monument = Mesh()
            monument.box(x, y + 83, terrain_z(x, y + 83) + 0.8, 18, 18, 2, m["stone"])
            monument.profile(
                x,
                y + 83,
                [
                    (terrain_z(x, y + 83) + 2.8, 3.4, 3.4),
                    (terrain_z(x, y + 83) + 49, 1.8, 1.8),
                    (terrain_z(x, y + 83) + 56, 0.02, 0.02),
                ],
                m["trim"],
                4,
                False,
                pi / 4,
            )
            monument.object("Obelisk", architecture)
            zone = "civic"
        else:
            downtown = exp(-(((cx + 590) / 630) ** 2) - ((cy - 90) / 950) ** 2)
            second = exp(-(((cx - 650) / 600) ** 2) - ((cy - 1000) / 530) ** 2) * 0.35
            intensity = max(downtown, second)
            r = rng.random()
            zone = (
                "urban"
                if r < 0.20 + 0.68 * intensity
                else ("forest" if r < 0.70 else ("villa" if r < 0.83 else "park"))
            )
            if hypot(cx - civic[0], cy - civic[1]) < 380 and zone == "urban":
                intensity *= 0.35
            if zone in {"park", "villa"}:
                surface(detail, plot, m["lawn"], 0.24)
                for p in plot:
                    if rng.random() < 0.75:
                        strip(detail, p, (cx, cy), 2.5, m["earth"], 0.54)
            if (
                zone == "forest"
                and rng.random() < 0.27
                and point_inside((cx, cy), plot, 48)
            ):
                lake(
                    detail,
                    m,
                    occ,
                    rng,
                    cx,
                    cy,
                    rng.uniform(30, 49),
                    rng.uniform(20, 34),
                )
            # Road-facing rows inside the legal plot boundary, with mixed uses and heights.
            if zone != "park":
                for a, b in zip(plot, plot[1:] + plot[:1]):
                    length = hypot(b[0] - a[0], b[1] - a[1])
                    angle = atan2(b[1] - a[1], b[0] - a[0])
                    ux, uy = cos(angle), sin(angle)
                    pos = 12
                    while pos < length - 12:
                        if zone == "urban":
                            kind = (
                                "Tower"
                                if rng.random() < 0.035 + 0.48 * intensity
                                else "Midrise"
                            )
                        elif zone == "villa":
                            kind = "Villa"
                        else:
                            kind = "Midrise" if rng.random() < 0.38 else "Villa"
                        options = [
                            i for i, asset in enumerate(assets) if asset[0] == kind
                        ]
                        index = rng.choice(options)
                        _, w, d = assets[index]
                        scale = (
                            rng.uniform(0.78, 1.15)
                            if kind != "Tower"
                            else rng.uniform(0.77, 1.12)
                        )
                        pos += w * scale / 2
                        setback = d * scale / 2 + rng.uniform(4, 9)
                        x = a[0] + pos * ux - uy * setback
                        y = a[1] + pos * uy + ux * setback
                        probability = {"urban": 0.91, "villa": 0.72, "forest": 0.44}[
                            zone
                        ]
                        if rng.random() < probability:
                            place(index, x, y, angle, scale, plot)
                        pos += w * scale / 2 + rng.uniform(7, 14)
            if zone in {"urban", "villa", "park"}:
                for _ in range(18 if zone == "urban" else 10):
                    x = cx + rng.uniform(-step * 0.36, step * 0.36)
                    y = cy + rng.uniform(-step * 0.36, step * 0.36)
                    kind = (
                        "Villa"
                        if zone != "urban"
                        else ("Tower" if rng.random() < intensity * 0.3 else "Midrise")
                    )
                    if zone == "park" and rng.random() < 0.74:
                        continue
                    idx = rng.choice(
                        [i for i, asset in enumerate(assets) if asset[0] == kind]
                    )
                    place(idx, x, y, rng.uniform(-pi, pi), rng.uniform(0.7, 1.05), plot)
        # Spatially coherent wooded groves, with clear lawns and preserved footprints.
        minx, maxx = min(p[0] for p in plot), max(p[0] for p in plot)
        miny, maxy = min(p[1] for p in plot), max(p[1] for p in plot)
        count = int(
            area(plot)
            * density
            / ({"forest": 32, "urban": 54, "park": 105, "villa": 83, "civic": 40}[zone])
        )
        for _ in range(count):
            x = rng.uniform(minx, maxx)
            y = rng.uniform(miny, maxy)
            if not point_inside((x, y), plot, 3):
                continue
            if (
                zone in {"park", "villa"}
                and noise.noise(Vector((x / 38, y / 38, seed * 0.01))) < 0.05
            ):
                continue
            scale = rng.uniform(0.72, 1.43)
            if occ.clear(x, y, 4.6 * scale, 4.6 * scale, 0):
                tree_points.append(
                    (
                        (x, y, terrain_z(x, y) + 0.35),
                        rng.randrange(tree_count),
                        rng.uniform(0, 2 * pi),
                        (scale, scale, scale * rng.uniform(0.85, 1.18)),
                    )
                )
                occ.add(x, y, 3.2 * scale, 3.2 * scale, 0)
    # Forest beyond the developed plots prevents a hard city boundary in wide shots.
    for _ in range(int(9500 * density)):
        x, y = rng.uniform(-2600, 2600), rng.uniform(-2600, 2600)
        if max(abs(x), abs(y)) < EXTENT + 18:
            continue
        size = rng.uniform(0.7, 1.5)
        tree_points.append(
            (
                (x, y, terrain_z(x, y)),
                rng.randrange(tree_count),
                rng.uniform(0, 2 * pi),
                (size, size, size),
            )
        )
    detail.object("Park lawns, foundations, paths and lakes", ground)
    road_mesh.object("Voronoi streets and sidewalks", roads)
    marking.object("Dashed lane markings", roads)
    instance_points(
        "CityScatter • architecture", building_points, library, architecture
    )
    instance_points("CityScatter • vegetation", tree_points, tree_assets, vegetation)
    instance_points("CityScatter • vehicles", car_points, cars, traffic)
    print(
        f"Generated {len(parcels)} districts, {len(building_points)} buildings, {len(tree_points)} trees and {len(car_points)} vehicles",
        flush=True,
    )
