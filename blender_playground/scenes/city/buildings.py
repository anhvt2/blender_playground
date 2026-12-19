"""Seeded architecture assets: footprints, facade tiers, parapets and roof assembly."""

from math import cos, sin, pi
from random import Random
from blender_playground.core.geometry import Mesh, add_collection


def facade(mesh, m, x, y, z, w, d, floors, floor_height, glass, modern):
    h = floors * floor_height
    mesh.box(x, y, z, w, d, h, m["stone"] if not modern else glass)
    trim = m["metal"] if modern else m["trim"]
    for level in range(floors):
        base = z + floor_height * level
        # Continuous horizontal slab edges and recessed individual bays.
        mesh.box(x, y, base, w + 0.36, d + 0.36, 0.24 if modern else 0.38, trim)
        for side in (-1, 1):
            count = max(2, round(w / (3.0 if modern else 4.4)))
            spacing = w / count
            for i in range(count):
                px = x - w / 2 + spacing * (i + 0.5)
                mesh.box(
                    px,
                    y + side * (d / 2 + 0.035),
                    base + 0.52,
                    spacing * (0.81 if modern else 0.59),
                    0.12,
                    floor_height - 0.9,
                    glass,
                )
            count = max(2, round(d / (3.0 if modern else 4.4)))
            spacing = d / count
            for i in range(count):
                py = y - d / 2 + spacing * (i + 0.5)
                mesh.box(
                    x + side * (w / 2 + 0.035),
                    py,
                    base + 0.52,
                    0.12,
                    spacing * (0.81 if modern else 0.59),
                    floor_height - 0.9,
                    glass,
                )
    if modern:
        # Full-height mullions read as fine vertical ribs in aerial views.
        for side in (-1, 1):
            for i in range(round(w / 3) + 1):
                mesh.box(
                    x - w / 2 + w * i / max(1, round(w / 3)),
                    y + side * (d / 2 + 0.08),
                    z,
                    0.2,
                    0.35,
                    h,
                    trim,
                )
            for i in range(round(d / 3) + 1):
                mesh.box(
                    x + side * (w / 2 + 0.08),
                    y - d / 2 + d * i / max(1, round(d / 3)),
                    z,
                    0.35,
                    0.2,
                    h,
                    trim,
                )
    return z + h


def parapet(mesh, m, x, y, z, w, d, roof):
    mesh.box(x, y, z, w + 0.6, d + 0.6, 0.6, m["trim"])
    mesh.box(x, y, z + 0.6, w - 0.8, d - 0.8, 0.14, roof)
    for sign in (-1, 1):
        mesh.box(x, y + sign * d / 2, z + 0.6, w + 0.6, 0.48, 0.9, m["trim"])
        mesh.box(x + sign * w / 2, y, z + 0.6, 0.48, d, 0.9, m["trim"])


def pool(mesh, m, x, y, z, w, d):
    mesh.box(x, y, z, w + 2, d + 2, 0.35, m["wood"])
    mesh.box(x, y, z + 0.35, w, d, 0.09, m["water"])
    for sign in (-1, 1):
        mesh.box(x, y + sign * d / 2, z + 0.34, w + 0.5, 0.6, 0.35, m["trim"])
        mesh.box(x + sign * w / 2, y, z + 0.34, 0.6, d, 0.35, m["trim"])


def roof_assembly(mesh, m, rng, z, w, d):
    parapet(
        mesh,
        m,
        0,
        0,
        z,
        w,
        d,
        rng.choice([m["roof"], m["roof"], m["paving"], m["paving"], m["terracotta"]]),
    )
    if rng.random() < 0.38 and min(w, d) > 17:
        pool(mesh, m, -w * 0.18, 0, z + 0.76, w * 0.38, d * 0.60)
    for i in range(rng.randint(2, 5)):
        x = rng.uniform(-0.06, 0.3) * w
        y = rng.uniform(-0.32, 0.32) * d
        mesh.box(x, y, z + 0.76, w * 0.15, d * 0.12, rng.uniform(0.8, 2.2), m["metal"])
        mesh.box(x, y, z + 2.7, w * 0.13, d * 0.10, 0.12, m["dark"])


def tower_asset(m, rng, floors, w, d, round_tower=False):
    mesh = Mesh()
    glass = rng.choice(m["glass"][:3])
    base = 0
    if rng.random() < 0.72:
        base = facade(
            mesh, m, 0, 0, 0, w + 7, d + 7, rng.randint(2, 4), 3.7, glass, False
        )
        parapet(mesh, m, 0, 0, base, w + 7, d + 7, m["roof"])
        base += 0.6
    fh = rng.uniform(3.4, 4.1)
    if round_tower:
        height = floors * fh
        mesh.profile(
            0, 0, [(base, w / 2, d / 2), (base + height, w / 2, d / 2)], glass, 40, True
        )
        for level in range(floors + 1):
            mesh.profile(
                0,
                0,
                [
                    (base + level * fh, w / 2 + 0.2, d / 2 + 0.2),
                    (base + level * fh + 0.28, w / 2 + 0.2, d / 2 + 0.2),
                ],
                m["metal"],
                40,
                True,
            )
        for i in range(32):
            a = 2 * pi * i / 32
            mesh.box(
                cos(a) * w / 2, sin(a) * d / 2, base, 0.25, 0.25, height, m["metal"]
            )
        top = base + height
        mesh.profile(
            0,
            0,
            [
                (top, w / 2 + 0.6, d / 2 + 0.6),
                (top + 0.8, w / 2 + 0.6, d / 2 + 0.6),
                (top + 1, w / 2 - 0.6, d / 2 - 0.6),
            ],
            m["trim"],
            40,
            True,
        )
        mesh.cylinder(0, 0, top + 1, min(w, d) * 0.19, 3, m["roof"])
    else:
        if rng.random() < 0.43:
            tiers = [max(3, int(floors * 0.68)), max(2, int(floors * 0.22))]
            tiers.append(max(2, floors - sum(tiers)))
        else:
            tiers = [floors]
        top = base
        for i, count in enumerate(tiers):
            top = facade(mesh, m, 0, 0, top, w, d, count, fh, glass, True)
            if i < len(tiers) - 1:
                parapet(mesh, m, 0, 0, top, w, d, m["roof"])
                w *= 0.78
                d *= 0.78
                top += 0.7
        roof_assembly(mesh, m, rng, top, w, d)
    if rng.random() < 0.25:
        mesh.cylinder(0, 0, top + 2, 0.7, 9, m["metal"], 12)
    return mesh


def midrise_asset(m, rng, w, d, floors, style):
    mesh = Mesh()
    glass = rng.choice(m["glass"])
    if style == "rotunda":
        h = floors * 3.6
        mesh.cylinder(0, 0, 0, w / 2, h, m["stone"], 40, True)
        for i in range(24):
            a = 2 * pi * i / 24
            mesh.box(
                cos(a) * w * 0.49, sin(a) * w * 0.49, 1, 1.25, 2.3, h - 1, glass, a
            )
            mesh.cylinder(
                cos(a) * w * 0.51,
                sin(a) * w * 0.51,
                0.6,
                0.45,
                h - 0.3,
                m["trim"],
                10,
                True,
            )
        mesh.cylinder(0, 0, h, w * 0.53, 1.1, m["trim"], 40, True)
        mesh.profile(
            0,
            0,
            [
                (h + 1, w * 0.49, w * 0.49),
                (h + 3, w * 0.42, w * 0.42),
                (h + 5, w * 0.23, w * 0.23),
                (h + 5.6, 0.1, 0.1),
            ],
            m["roof"],
            40,
            True,
        )
    elif style == "courtyard":
        width = w * 0.28
        depth = d * 0.28
        for sign in (-1, 1):
            x = sign * (w - width) / 2
            top = facade(mesh, m, x, 0, 0, width, d, floors, 3.4, glass, False)
            parapet(mesh, m, x, 0, top, width, d, m["roof"])
            y = sign * (d - depth) / 2
            top = facade(
                mesh, m, 0, y, 0, w - 2 * width, depth, floors, 3.4, glass, False
            )
            parapet(mesh, m, 0, y, top, w - 2 * width, depth, m["terracotta"])
        mesh.box(0, 0, 0, w * 0.47, d * 0.47, 0.32, m["lawn"])
    else:
        top = facade(mesh, m, 0, 0, 0, w, d, floors, 3.7, glass, False)
        roof_assembly(mesh, m, rng, top, w, d)
        if style == "stepped":
            top2 = facade(
                mesh, m, 0, 0, top + 0.7, w * 0.56, d * 0.55, 2, 3.4, glass, False
            )
            parapet(mesh, m, 0, 0, top2, w * 0.56, d * 0.55, m["roof"])
    return mesh


def villa_asset(m, rng):
    mesh = Mesh()
    w, d = rng.uniform(13, 19), rng.uniform(10, 15)
    h = facade(
        mesh, m, 0, 0, 0, w, d, rng.randint(1, 2), 3.1, rng.choice(m["glass"]), False
    )
    parapet(mesh, m, 0, 0, h, w, d, m["roof"])
    mesh.box(w * 0.28, -d * 0.5, 0, 6, 5, 3, m["stone"])
    mesh.box(w * 0.28, -d * 0.5, 3, 6.2, 5.2, 0.4, m["trim"])
    return mesh, w + 2, d + 6


def building_library(m, seed):
    """The instance index matches alphabetical asset names in Collection Info."""
    rng = Random(seed + 217)
    collection = add_collection("Architecture • generated prototypes", False)
    assets = []

    def store(mesh, kind, w, d):
        i = len(assets)
        obj = mesh.object(f"{i:03d} {kind}", collection)
        obj["footprint_width"] = w
        obj["footprint_depth"] = d
        obj["category"] = kind
        assets.append((kind, w, d))

    for i in range(24):
        w, d = rng.uniform(23, 36), rng.uniform(22, 35)
        store(
            tower_asset(m, rng, rng.randint(24, 58), w, d, i % 6 == 0),
            "Tower",
            w + 8,
            d + 8,
        )
    for i in range(32):
        style = rng.choice(
            [
                "slab",
                "slab",
                "courtyard",
                "courtyard",
                "stepped",
                "stepped",
                "rotunda",
                "slab",
            ]
        )
        w, d = rng.uniform(25, 45), rng.uniform(22, 40)
        if style == "rotunda":
            d = w
        store(
            midrise_asset(m, rng, w, d, rng.randint(3, 9), style),
            "Midrise",
            w + 2,
            d + 2,
        )
    for i in range(12):
        mesh, w, d = villa_asset(m, rng)
        store(mesh, "Villa", w, d)
    return collection, assets


def civic_complex(m, collection, x, y, z):
    """A symmetric neoclassical parliament with a ribbed dome and colonnaded wings."""
    mesh = Mesh()
    # Build in local coordinates for easy repositioning.
    glass = m["glass"][3]
    mesh.box(0, 0, 0, 166, 62, 1.5, m["paving"])
    for sign in (-1, 1):
        wx = sign * 55
        top = facade(mesh, m, wx, 0, 1.5, 52, 46, 4, 3.9, glass, False)
        parapet(mesh, m, wx, 0, top, 52, 46, m["roof"])
        mesh.box(wx, 0, top + 0.8, 35, 29, 0.8, m["trim"])
        mesh.box(wx, 0, top + 1.6, 31, 25, 0.3, m["roof"])
        mesh.box(wx, 0, top + 1.9, 0.8, 25, 0.45, m["trim"])
        for i in range(10):
            xx = wx - 23 + i * 5.1
            for side in (-1, 1):
                mesh.cylinder(xx, side * 24, 1.5, 0.76, 15, m["trim"], 16, True)
                mesh.cylinder(xx, side * 24, 1.5, 1.08, 0.65, m["stone"], 16)
                mesh.cylinder(xx, side * 24, 16, 1.08, 0.7, m["trim"], 16)
        mesh.box(wx, 0, 16.8, 53, 50, 1, m["trim"])
        mesh.box(sign * 30, 0, 1.5, 20, 42, 14.7, m["stone"])
    top = facade(mesh, m, 0, 0, 1.5, 43, 51, 5, 3.8, glass, False)
    parapet(mesh, m, 0, 0, top, 43, 51, m["roof"])
    for side in (-1, 1):
        for i in range(9):
            xx = -18 + i * 4.5
            mesh.cylinder(xx, side * 30, 2, 0.92, 17.5, m["trim"], 18, True)
            mesh.cylinder(xx, side * 30, 2, 1.3, 0.7, m["stone"], 18)
        mesh.box(0, side * 29, 19.4, 42, 8, 1.2, m["trim"])
        # Triangular pediment, front and back.
        yy = side * 33.2
        mesh.face([(-21, yy, 20.6), (21, yy, 20.6), (0, yy, 27)], m["trim"])
        mesh.face(
            [(-21, yy, 20.6), (0, yy, 27), (0, side * 25, 27), (-21, side * 25, 20.6)],
            m["trim"],
        )
        mesh.face(
            [(21, yy, 20.6), (21, side * 25, 20.6), (0, side * 25, 27), (0, yy, 27)],
            m["trim"],
        )
        for step in range(6):
            mesh.box(
                0, side * (34 + step * 0.8), 0, 38, 2, 0.3 * (6 - step), m["paving"]
            )
    for bottom, r, h in [
        (21, 17, 2),
        (23, 15.7, 10),
        (33, 16.5, 1.7),
        (34.7, 13.5, 8),
        (42.7, 14.1, 1.5),
    ]:
        mesh.cylinder(0, 0, bottom, r, h, m["stone"], 64, True)
    for bottom, r, h in [(23, 15.8, 10), (35, 13.5, 7.7)]:
        for i in range(36):
            a = 2 * pi * i / 36
            mesh.cylinder(cos(a) * r, sin(a) * r, bottom, 0.59, h, m["trim"], 12, True)
            mesh.box(
                cos(a + 0.085) * (r - 0.13),
                sin(a + 0.085) * (r - 0.13),
                bottom + 1,
                0.18,
                1.3,
                h - 2,
                glass,
                a + 0.085,
            )
    radius = 13.3
    rings = [
        (
            44.2 + 19.2 * sin(pi * i / 28),
            max(0.03, radius * cos(pi * i / 28)),
            max(0.03, radius * cos(pi * i / 28)),
        )
        for i in range(15)
    ]
    mesh.profile(0, 0, rings, m["trim"], 72, True)
    for j in range(36):
        a = j * 2 * pi / 36
        for i in range(14):
            p, q = rings[i], rings[i + 1]
            mesh.face(
                [
                    (p[1] * cos(a - 0.014), p[1] * sin(a - 0.014), p[0]),
                    (p[1] * cos(a + 0.014), p[1] * sin(a + 0.014), p[0]),
                    (q[1] * cos(a + 0.014), q[1] * sin(a + 0.014), q[0]),
                    (q[1] * cos(a - 0.014), q[1] * sin(a - 0.014), q[0]),
                ],
                m["metal"],
            )
    mesh.cylinder(0, 0, 63.3, 2.8, 3.2, m["stone"], 32, True)
    mesh.profile(
        0, 0, [(66.5, 3.3, 3.3), (68.5, 1.6, 1.6), (70, 0.2, 0.2)], m["trim"], 32, True
    )
    mesh.cylinder(0, 0, 70, 0.3, 3, m["metal"], 12)
    obj = mesh.object("Parliament • porticos, wings and ribbed dome", collection)
    obj.location = (x, y, z)
    return obj


def civic_annex(m, collection, x, y, z):
    """Low stone pavilion with a shallow portico and raised roof courts."""
    mesh = Mesh()
    height = facade(mesh, m, 0, 0, 0, 52, 37, 3, 3.8, m["glass"][3], False)
    parapet(mesh, m, 0, 0, height, 52, 37, m["roof"])
    for side in (-1, 1):
        mesh.box(side * 13, 0, height + 0.75, 23, 28, 0.7, m["trim"])
        mesh.box(side * 13, 0, height + 1.45, 20, 25, 0.2, m["roof"])
        for i in range(5):
            mesh.cylinder(-20 + 10 * i, side * 21, 0, 0.7, height, m["trim"], 16, True)
        mesh.box(0, side * 21, height, 53, 6, 0.9, m["trim"])
    mesh.box(0, 0, -0.5, 56, 45, 0.5, m["paving"])
    obj = mesh.object("Civic garden pavilion", collection)
    obj.location = (x, y, z)
    return obj
