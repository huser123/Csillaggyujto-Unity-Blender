"""Csillagrév városának generálása Blenderben.

Futtatás (a Csillagrev-demo mappából):
    blender -b --python Blender/scripts/build_town.py

Kimenet:
    Blender/Csillagrev_Varos.blend                   – szerkeszthető forrás
    Unity/Assets/Csillagrev/Models/Csillagrev_Varos.fbx
    Unity/Assets/Csillagrev/Models/materials.json   – anyagparaméterek
"""
import os
import sys
import math
import random

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
import common  # noqa: E402
from common import MeshBuilder, empty, new_collection  # noqa: E402

ROOT_DIR = os.path.abspath(os.path.join(HERE, "..", ".."))
TEX_DIR = os.path.join(ROOT_DIR, "Unity", "Assets", "Csillagrev", "Textures")
MODEL_DIR = os.path.join(ROOT_DIR, "Unity", "Assets", "Csillagrev", "Models")

RND = random.Random(1848)

FACING = {"S": 0.0, "E": 90.0, "N": 180.0, "W": -90.0}

# Falkeretek egy w×d alaprajzú épülethez (helyi koordináták, homlokzat: -y)
def wall_frames(w, d):
    return {
        "front": (Vector((-w / 2, -d / 2, 0)), Vector((1, 0, 0)), Vector((0, -1, 0)), w),
        "back": (Vector((w / 2, d / 2, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), w),
        "left": (Vector((-w / 2, d / 2, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0)), d),
        "right": (Vector((w / 2, -d / 2, 0)), Vector((0, 1, 0)), Vector((1, 0, 0)), d),
    }


def F3(fr):
    return fr[0], fr[1], fr[2]


# ------------------------------------------------------------ díszítőelemek
def window_deco(deco, F, uc, v0, ww=0.9, wh=1.4, shutter="M_Shutter_Green",
                frame="M_WindowFrame", flowers=None, glass=True):
    deco.frame_box(F, uc - ww / 2 - 0.1, uc + ww / 2 + 0.1, v0 - 0.1, v0 + wh + 0.1, 0.0, 0.05, frame)
    if glass:
        deco.frame_box(F, uc - ww / 2, uc + ww / 2, v0, v0 + wh, 0.0, 0.065, "M_WindowGlass")
        # osztóléc (kereszt)
        deco.frame_box(F, uc - 0.025, uc + 0.025, v0, v0 + wh, 0.065, 0.085, frame)
        deco.frame_box(F, uc - ww / 2, uc + ww / 2, v0 + wh * 0.62, v0 + wh * 0.62 + 0.05, 0.065, 0.085, frame)
    # párkány és szemöldök
    deco.frame_box(F, uc - ww / 2 - 0.18, uc + ww / 2 + 0.18, v0 - 0.2, v0 - 0.1, 0.0, 0.16, frame)
    deco.frame_box(F, uc - ww / 2 - 0.15, uc + ww / 2 + 0.15, v0 + wh + 0.1, v0 + wh + 0.24, 0.0, 0.1, frame)
    if shutter:
        sw = ww / 2
        deco.frame_box(F, uc - ww / 2 - 0.1 - sw, uc - ww / 2 - 0.1, v0, v0 + wh, 0.0, 0.045, shutter)
        deco.frame_box(F, uc + ww / 2 + 0.1, uc + ww / 2 + 0.1 + sw, v0, v0 + wh, 0.0, 0.045, shutter)
    if flowers:
        deco.frame_box(F, uc - ww / 2 - 0.05, uc + ww / 2 + 0.05, v0 - 0.45, v0 - 0.2, 0.0, 0.28, "M_Wood")
        for i in range(5):
            fu = uc - ww / 2 + (i + 0.5) * ww / 5
            deco.frame_box(F, fu - 0.07, fu + 0.07, v0 - 0.2, v0 - 0.02 + 0.06 * (i % 2), 0.06, 0.24, flowers)


def door_deco(deco, F, uc, w=1.2, h=2.3, mat="M_WoodDark", frame="M_Stone"):
    deco.frame_box(F, uc - w / 2 - 0.18, uc + w / 2 + 0.18, 0.0, h + 0.2, 0.0, 0.06, frame)
    deco.frame_box(F, uc - w / 2, uc + w / 2, 0.0, h, 0.0, 0.09, mat)
    deco.frame_box(F, uc - w / 2 + 0.08, uc - 0.04, 0.15, h - 0.12, 0.09, 0.11, "M_Wood")
    deco.frame_box(F, uc + 0.04, uc + w / 2 - 0.08, 0.15, h - 0.12, 0.09, 0.11, "M_Wood")
    deco.frame_box(F, uc + w / 2 - 0.25, uc + w / 2 - 0.18, 1.0, 1.08, 0.11, 0.16, "M_Gold")
    deco.frame_box(F, uc - w / 2 - 0.3, uc + w / 2 + 0.3, 0.0, 0.16, 0.0, 0.5, "M_Stone")


def wall_lamp(deco, F, uc, v):
    deco.frame_box(F, uc - 0.04, uc + 0.04, v, v + 0.06, 0.0, 0.4, "M_Iron")
    deco.frame_box(F, uc - 0.12, uc + 0.12, v - 0.3, v, 0.28, 0.52, "M_LampGlass")
    deco.frame_box(F, uc - 0.15, uc + 0.15, v, v + 0.06, 0.25, 0.55, "M_Iron")


def shop_sign(deco, F, uc, v, mat="M_Cloth_Yellow"):
    deco.frame_box(F, uc - 0.03, uc + 0.03, v, v + 0.06, 0.0, 1.0, "M_Iron")
    deco.frame_box(F, uc - 0.02, uc + 0.02, v - 0.7, v - 0.05, 0.35, 0.95, mat)
    deco.frame_box(F, uc - 0.03, uc + 0.03, v - 0.75, v - 0.65, 0.3, 1.0, "M_WoodDark")


def disc_on_wall(b, F, uc, vc, r, w0, w1, mat, segs=16):
    o, U, N = F
    Z = Vector((0, 0, 1))
    front, back = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        p = o + U * (uc + r * math.cos(a)) + Z * (vc + r * math.sin(a))
        front.append(tuple(p + N * w1))
        back.append(tuple(p + N * w0))
    b.face(front, mat)
    for i in range(segs):
        j = (i + 1) % segs
        b.face([back[i], back[j], front[j], front[i]], mat)


def timber_frame(deco, F, L, z0, z1, beam="M_WoodDark"):
    """Favázas (Fachwerk) mintázat egy emeleten."""
    deco.frame_box(F, 0.05, L - 0.05, z0, z0 + 0.18, 0.0, 0.05, beam)
    deco.frame_box(F, 0.05, L - 0.05, z1 - 0.18, z1, 0.0, 0.05, beam)
    n = max(2, int(L / 1.15))
    for i in range(n + 1):
        u = 0.1 + i * (L - 0.2) / n
        deco.frame_box(F, u - 0.08, u + 0.08, z0, z1, 0.0, 0.05, beam)
    # átlós merevítők a sarkoknál
    o, U, N = F
    Z = Vector((0, 0, 1))
    for (ua, ub) in ((0.1, 0.1 + (L - 0.2) / n), (L - 0.1, L - 0.1 - (L - 0.2) / n)):
        a0 = o + U * ua + Z * (z0 + 0.18)
        a1 = o + U * ub + Z * (z1 - 0.18)
        side = (a1 - a0).normalized().cross(N).normalized() * 0.07
        p = [a0 - side, a0 + side, a1 + side, a1 - side]
        deco.hexa([tuple(p[0]), tuple(p[1]), tuple(p[1] + N * 0.04), tuple(p[0] + N * 0.04),
                   tuple(p[3]), tuple(p[2]), tuple(p[2] + N * 0.04), tuple(p[3] + N * 0.04)], beam)


# ------------------------------------------------------------ tető
def gable_roof(walls, roof, deco, w, d, H, pitch_deg=38.0, ov=0.45, gov=0.35,
               roof_mat="M_Roof_Red", wall_mat="M_Plaster_Cream", t=0.3, attic_window=True,
               shutter="M_Shutter_Green"):
    """Nyeregtető, gerinc a helyi x tengely mentén. Visszaad: ztop(y) függvény."""
    ta = math.tan(math.radians(pitch_deg))
    th = 0.2
    hd = d / 2
    dz = th / math.cos(math.radians(pitch_deg))

    def zb(y):
        return H + (hd - abs(y)) * ta

    def zt(y):
        return zb(y) + dz

    x0, x1 = -(w / 2 + gov), w / 2 + gov
    for s in (-1, 1):
        ye = s * (hd + ov)
        roof.hexa([(x0, ye, zb(ye)), (x1, ye, zb(ye)), (x1, 0, zb(0)), (x0, 0, zb(0)),
                   (x0, ye, zt(ye)), (x1, ye, zt(ye)), (x1, 0, zt(0)), (x0, 0, zt(0))], roof_mat)
    # gerinccserép
    roof.box(x0, -0.2, zt(0) - 0.12, x1, 0.2, zt(0) + 0.1, "M_Roof_Brown")
    # oromfalak
    for sx in (-1, 1):
        xa, xb_ = sx * w / 2, sx * (w / 2 - t)
        walls.prism([(-hd, H), (hd, H), (0, H + hd * ta)],
                    lambda a, b, xx=xa: (xx, a, b), lambda a, b, xx=xb_: (xx, a, b), wall_mat)
        if attic_window:
            fr = wall_frames(w, d)["right" if sx > 0 else "left"]
            window_deco(deco, F3(fr), d / 2, H + 0.5, 0.7, 1.0, shutter=shutter)
    return zt, ta


def chimney(walls, deco, cx, cy, ztop_fn, extra=1.3, size=0.75, mat="M_Plaster_White", H=0.0):
    top = ztop_fn(cy) + extra
    walls.box(cx - size / 2, cy - size / 2, H, cx + size / 2, cy + size / 2, top, mat)
    deco.box(cx - size / 2 - 0.08, cy - size / 2 - 0.08, top, cx + size / 2 + 0.08, cy + size / 2 + 0.08, top + 0.15, "M_StoneDark")
    return top + 0.15


# ------------------------------------------------------------ általános ház
def house(col, name, x, y, facing, w, d, floors, wall_mat, roof_mat="M_Roof_Red",
          shutter="M_Shutter_Green", door_side="front", timber=False, balcony=False,
          chimney_at=None, sign=None, flowers=None, pitch=38.0, attic=True, ground_h=3.4,
          floor_h=3.0, lamp=True, extra_chimney=1.3):
    """Nem bemehető lakóház. Visszaadja a gyökér-üres objektumot és a fontos
    magasságokat (gerinc, kémény)."""
    rot = FACING[facing] + (90.0 if door_side == "left" else 0.0)
    root = empty(f"B_{name}", (x, y, 0), collection=col, rot_z=math.radians(rot), size=1.0)
    walls, roof, deco = MeshBuilder(), MeshBuilder(), MeshBuilder()
    solid = MeshBuilder()
    t = 0.3
    H = ground_h + floor_h * (floors - 1)
    # falak (a sarkoknál nem fedik át egymást)
    walls.box(-w / 2, -d / 2, 0, w / 2, -d / 2 + t, H, wall_mat)
    walls.box(-w / 2, d / 2 - t, 0, w / 2, d / 2, H, wall_mat)
    walls.box(-w / 2, -d / 2 + t, 0, -w / 2 + t, d / 2 - t, H, wall_mat)
    walls.box(w / 2 - t, -d / 2 + t, 0, w / 2, d / 2 - t, H, wall_mat)
    # kőlábazat
    walls.box(-w / 2 - 0.06, -d / 2 - 0.06, 0, w / 2 + 0.06, d / 2 + 0.06, 0.6, "M_Stone", skip=("bottom",))
    frames = wall_frames(w, d)
    # párkányok
    for key, fr in frames.items():
        F = F3(fr)
        L = fr[3]
        deco.frame_box(F, -0.12, L + 0.12, H - 0.28, H, 0.0, 0.14, "M_WindowFrame")
        for k in range(1, floors):
            z = ground_h + floor_h * (k - 1)
            deco.frame_box(F, 0.0, L, z - 0.08, z + 0.06, 0.0, 0.06, "M_WindowFrame")
        if timber:
            for k in range(1, floors):
                z0 = ground_h + floor_h * (k - 1) + 0.06
                timber_frame(deco, F, L, z0, z0 + floor_h - 0.14)
    door_wall = "front" if door_side == "front" else "left"
    for key, fr in frames.items():
        F = F3(fr)
        L = fr[3]
        n = max(1, int((L - 0.8) / 2.3))
        us = [(i + 0.5) * L / n for i in range(n)]
        for k in range(floors):
            base = 0.0 if k == 0 else ground_h + floor_h * (k - 1)
            v0 = base + (1.1 if k == 0 else 0.85)
            for u in us:
                if k == 0 and key == door_wall and abs(u - L / 2) < 1.4:
                    continue
                if balcony and k == 1 and key == door_wall and abs(u - L / 2) < 1.6:
                    continue
                window_deco(deco, F, u, v0, shutter=shutter if not timber or k == 0 else None,
                            flowers=flowers if (flowers and k >= 1 and RND.random() < 0.6) else None)
        if key == door_wall:
            door_deco(deco, F, L / 2)
            if lamp:
                wall_lamp(deco, F, L / 2 + 1.0, 2.6)
            if sign:
                shop_sign(deco, F, L / 2 - 1.4, 3.1, sign)
            if balcony and floors >= 2:
                z = ground_h
                solid.frame_box(F, L / 2 - 1.3, L / 2 + 1.3, z - 0.15, z, 0.0, 1.0, "M_Wood")
                solid.frame_box(F, L / 2 - 1.3, L / 2 + 1.3, z + 0.9, z + 0.97, 0.92, 1.0, "M_WoodDark")
                for i in range(9):
                    pu = L / 2 - 1.25 + i * 2.5 / 8
                    deco.frame_box(F, pu - 0.03, pu + 0.03, z, z + 0.9, 0.93, 0.99, "M_WoodDark")
                deco.frame_box(F, L / 2 - 0.55, L / 2 + 0.55, z, z + 2.2, 0.0, 0.06, "M_WindowFrame")
                deco.frame_box(F, L / 2 - 0.45, L / 2 + 0.45, z, z + 2.1, 0.0, 0.08, "M_WindowGlass")
    zt, ta = gable_roof(walls, roof, deco, w, d, H, pitch_deg=pitch, roof_mat=roof_mat,
                        wall_mat=wall_mat, t=t, attic_window=attic, shutter=shutter)
    info = {"root": root, "H": H, "ridge": zt(0) + 0.1, "zt": zt}
    if chimney_at is not None:
        cx, cy = chimney_at
        info["chimney"] = (cx, cy, chimney(walls, deco, cx, cy, zt, extra=extra_chimney))
    walls.build(f"{name}_Walls", root, col)
    roof.build(f"{name}_Roof", root, col)
    deco.build(f"{name}_Deco_NC", root, col)
    solid.build(f"{name}_Solid", root, col)
    return info


# ------------------------------------------------------------ jelölők
def lantern(col, idx, parent, loc):
    mk = empty(f"MK_Lantern_{idx:02d}", loc, parent=parent, collection=col)
    b = MeshBuilder()
    b.box(-0.25, -0.25, 0, 0.25, 0.25, 0.1, "M_StoneDark")
    b.cylinder(0, 0, 0.1, 0.05, 1.2, "M_Iron", segs=6)
    b.box(-0.2, -0.2, 1.3, 0.2, 0.2, 1.36, "M_Iron")
    b.box(-0.16, -0.16, 1.36, 0.16, 0.16, 1.8, "M_BeaconGlass")
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(sx * 0.17 - 0.025, sy * 0.17 - 0.025, 1.36, sx * 0.17 + 0.025, sy * 0.17 + 0.025, 1.8, "M_Iron")
    b.cylinder(0, 0, 1.8, 0.28, 0.25, "M_Iron", segs=4, r_top=0.02)
    b.cylinder(0, 0, 2.05, 0.04, 0.12, "M_Iron", segs=6)
    b.build(f"Lantern_{idx:02d}_NC", mk, col)
    return mk


def shard(col, idx, parent, loc):
    mk = empty(f"MK_Shard_{idx:02d}", loc, parent=parent, collection=col)
    b = MeshBuilder()
    # nyújtott oktaéder
    top, bot = (0, 0, 0.75), (0, 0, 0.25)
    ring = [(0.13 * math.cos(a), 0.13 * math.sin(a), 0.5) for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
    for i in range(4):
        j = (i + 1) % 4
        b.face([ring[i], ring[j], top], "M_Shard")
        b.face([ring[j], ring[i], bot], "M_Shard")
    b.build(f"Shard_{idx:02d}_NC", mk, col)
    return mk


def street_lamp(lamps, solid, x, y):
    solid.cylinder(x, y, 0, 0.09, 3.3, "M_Iron", segs=6)
    lamps.cylinder(x, y, 0, 0.22, 0.3, "M_Iron", segs=6)
    lamps.box(x - 0.2, y - 0.2, 3.3, x + 0.2, y + 0.2, 3.36, "M_Iron")
    lamps.box(x - 0.16, y - 0.16, 3.36, x + 0.16, y + 0.16, 3.8, "M_LampGlass")
    lamps.cylinder(x, y, 3.8, 0.27, 0.22, "M_Iron", segs=4, r_top=0.02)


def hay_cart(col, idx, x, y, rot):
    root = empty(f"B_Szekér_{idx}".replace("é", "e"), (x, y, 0), collection=col, rot_z=math.radians(rot))
    cart, hay = MeshBuilder(), MeshBuilder()
    cart.box(-1.3, -0.8, 0.55, 1.3, 0.8, 0.7, "M_Wood")
    for sy in (-1, 1):
        cart.box(-1.3, sy * 0.8 - 0.05, 0.7, 1.3, sy * 0.8 + 0.05, 1.1, "M_Wood")
    for sx in (-1, 1):
        cart.box(sx * 1.3 - 0.05, -0.8, 0.7, sx * 1.3 + 0.05, 0.8, 1.1, "M_Wood")
    for sx in (-0.8, 0.8):
        for sy in (-0.92, 0.92):
            # kerék (függőleges korong): forgásteste helyett 8-szög hasáb
            pts = [(sx + 0.5 * math.cos(2 * math.pi * i / 10), 0.55 + 0.5 * math.sin(2 * math.pi * i / 10)) for i in range(10)]
            for i in range(10):
                j = (i + 1) % 10
                a, bb = pts[i], pts[j]
                cart.hexa([(a[0], sy - 0.06, a[1]), (bb[0], sy - 0.06, bb[1]), (bb[0], sy + 0.06, bb[1]), (a[0], sy + 0.06, a[1]),
                           (a[0] * 0.8 + sx * 0.2, sy - 0.06, a[1] * 0.8 + 0.55 * 0.2), (bb[0] * 0.8 + sx * 0.2, sy - 0.06, bb[1] * 0.8 + 0.55 * 0.2),
                           (bb[0] * 0.8 + sx * 0.2, sy + 0.06, bb[1] * 0.8 + 0.55 * 0.2), (a[0] * 0.8 + sx * 0.2, sy + 0.06, a[1] * 0.8 + 0.55 * 0.2)], "M_WoodDark")
    cart.box(1.3, -0.04, 0.6, 2.6, 0.04, 0.68, "M_Wood")
    hay.icosphere_ish(0, 0, 0.9, 1.0, "M_Hay", sx=1.35, sy=0.85, sz=0.75, segs=9, rings=4, seed=idx)
    cart.build(f"Cart_{idx}_NC", root, col)
    hay.build(f"Cart_{idx}_Hay", root, col)
    return root


def tree(b, x, y, z, kind, seed, s=1.0):
    r = random.Random(seed)
    if kind == "pine":
        b.cylinder(x, y, z - 0.3, 0.22 * s, 2.0 * s, "M_Bark", segs=5)
        h = z + 1.2 * s
        for k in range(3):
            rr = (2.2 - k * 0.6) * s
            b.cylinder(x, y, h + k * 1.5 * s, rr, 2.4 * s, "M_LeavesDark", segs=7, r_top=0.05, cap=False)
            b.face([(x + rr * math.cos(2 * math.pi * i / 7), y + rr * math.sin(2 * math.pi * i / 7), h + k * 1.5 * s) for i in range(7)][::-1], "M_LeavesDark")
    else:
        b.cylinder(x, y, z - 0.3, 0.25 * s, 2.6 * s, "M_Bark", segs=6, r_top=0.16 * s)
        b.icosphere_ish(x, y, z + 3.4 * s, 1.9 * s, "M_Leaves", sx=1.0, sy=1.0, sz=0.85, segs=8, rings=4, seed=seed)
        b.icosphere_ish(x + 0.8 * s, y + 0.4 * s, z + 2.8 * s, 1.2 * s, "M_Leaves", segs=7, rings=3, seed=seed + 1)


# ------------------------------------------------------------ harangtorony
def bell_tower(col, x, y):
    root = empty("B_Harangtorony", (x, y, 0), collection=col, size=1.5)
    walls, roof, deco, solid, stairs, ramps = (MeshBuilder() for _ in range(6))
    W = 7.0
    t = 0.7
    H = 24.6
    hw = W / 2
    inner = hw - t  # 2.8
    frames = wall_frames(W, W)
    # falak sávokban: (v0, v1, nyílások u-ban)
    arch = (2.3, 4.7)
    for key, fr in frames.items():
        F = F3(fr)
        L = fr[3]
        u0, u1 = (0.0, L) if key in ("front", "back") else (t, L - t)
        bands = [(0.0, 3.2, [(2.7, 4.3)] if key == "front" else []),
                 (3.2, 20.0, []), (20.0, 23.6, [arch]), (23.6, H, [])]
        for v0, v1, ops in bands:
            walls.wall_openings(F, u0, u1, v0, v1, t, [(a, b, v0, v1) for a, b in ops], "M_Plaster_Cream")
        # kő lábazat és sarokkváderek
        deco.frame_box(F, -0.1, L + 0.1, 0.0, 3.2, 0.0, 0.1, "M_Stone") if key != "front" else None
        if key == "front":
            deco.frame_box(F, -0.1, 2.7, 0.0, 3.2, 0.0, 0.1, "M_Stone")
            deco.frame_box(F, 4.3, L + 0.1, 0.0, 3.2, 0.0, 0.1, "M_Stone")
            deco.frame_box(F, 2.5, 4.5, 3.2, 3.6, 0.0, 0.12, "M_Stone")
            wall_lamp(deco, F, 1.8, 2.8)
            wall_lamp(deco, F, 5.2, 2.8)
        for z in range(4, 20, 2):
            deco.frame_box(F, -0.06, 0.55, z, z + 1.0, 0.0, 0.06, "M_Stone")
            deco.frame_box(F, L - 0.55, L + 0.06, z, z + 1.0, 0.0, 0.06, "M_Stone")
        for z in (3.25, 12.0, 19.6):
            deco.frame_box(F, -0.15, L + 0.15, z, z + 0.3, 0.0, 0.14, "M_WindowFrame")
        # résablakok
        for z in (6.0, 9.5, 14.0):
            deco.frame_box(F, L / 2 - 0.25, L / 2 + 0.25, z, z + 1.4, 0.0, 0.03, "M_WindowFrame")
            deco.frame_box(F, L / 2 - 0.18, L / 2 + 0.18, z + 0.07, z + 1.33, 0.0, 0.045, "M_WindowGlass")
        # óralap
        disc_on_wall(deco, F, L / 2, 17.4, 1.05, 0.0, 0.08, "M_StoneDark")
        disc_on_wall(deco, F, L / 2, 17.4, 0.9, 0.0, 0.12, "M_ClockFace")
        deco.frame_box(F, L / 2 - 0.04, L / 2 + 0.04, 17.4, 18.1, 0.12, 0.16, "M_Iron")
        deco.frame_box(F, L / 2 - 0.04, L / 2 + 0.5, 17.36, 17.44, 0.16, 0.2, "M_Iron")
        # harangablak keret
        deco.frame_box(F, arch[0] - 0.2, arch[1] + 0.2, 23.6, 23.9, 0.0, 0.12, "M_Stone")
        deco.frame_box(F, arch[0] - 0.2, arch[0], 20.0, 23.6, 0.0, 0.12, "M_Stone")
        deco.frame_box(F, arch[1], arch[1] + 0.2, 20.0, 23.6, 0.0, 0.12, "M_Stone")
    # párkány (körbejárható perem) + tetőterasz + mellvéd
    roof.box(-hw - 0.35, -hw - 0.35, H, hw + 0.35, hw + 0.35, H + 0.35, "M_Stone")
    for (a, b, c, d) in ((-hw - 0.35, -hw - 0.35, hw + 0.35, -hw + 0.05), (-hw - 0.35, hw - 0.05, hw + 0.35, hw + 0.35),
                         (-hw - 0.35, -hw + 0.05, -hw + 0.05, hw - 0.05), (hw - 0.05, -hw + 0.05, hw + 0.35, hw - 0.05)):
        walls.box(a, b, H + 0.35, c, d, H + 1.15, "M_Plaster_White")
    # kupola: dob + hagyma + lámpás + csúcs
    walls.cylinder(0, 0, H + 0.35, 2.2, 1.5, "M_Plaster_White", segs=12)
    walls.lathe([(2.35, H + 1.85), (2.75, H + 2.4), (2.88, H + 3.0), (2.65, H + 3.7), (2.05, H + 4.35),
                (1.25, H + 5.0), (0.7, H + 5.55), (0.5, H + 5.85), (0.62, H + 5.85), (0.62, H + 6.0), (0.0, H + 6.0)],
               0, 0, "M_Copper", segs=16)
    deco.cylinder(0, 0, H + 6.0, 0.1, 3.4, "M_Gold", segs=6, r_top=0.02)
    deco.icosphere_ish(0, 0, H + 6.9, 0.28, "M_Gold", segs=8, rings=4)
    # csillag a csúcson
    star = []
    for i in range(10):
        a = math.pi / 2 + 2 * math.pi * i / 10
        r = 0.55 if i % 2 == 0 else 0.22
        star.append((r * math.cos(a), r * math.sin(a)))
    zc = H + 9.2
    for k in range(10):
        a, b = star[k], star[(k + 1) % 10]
        deco.face([(a[0], -0.04, zc + a[1]), (b[0], -0.04, zc + b[1]), (0, -0.09, zc)], "M_Gold")
        deco.face([(b[0], 0.04, zc + b[1]), (a[0], 0.04, zc + a[1]), (0, 0.09, zc)], "M_Gold")
    # --- belső csigalépcső: 16 forduló, 4 kör, a harangpadlóig (19 m)
    floor_z = 19.0
    n_fl = 16
    rise = floor_z / n_fl
    s = 1.1  # lépcsősáv szélessége
    a = inner - s  # 1.7
    corners = {"SE": (a, -a), "NE": (a, a), "NW": (-a, a), "SW": (-a, -a)}
    order = ["SE", "NE", "NW", "SW"]

    def corner_rect(cn):
        cx, cy = corners[cn]
        x0 = a if cx > 0 else -inner
        y0 = a if cy > 0 else -inner
        return x0, y0, x0 + s, y0 + s

    solid.box(-inner, -inner, 0.0, inner, inner, 0.05, "M_Stone")
    for k in range(1, n_fl + 1):
        c0, c1 = order[(k - 1) % 4], order[k % 4]
        z0, z1 = (k - 1) * rise, k * rise
        # forduló sávja
        if c0 == "SE":
            rect = (a, -a, inner, a); axis = "y"; sign = 1
        elif c0 == "NE":
            rect = (-a, a, a, inner); axis = "x"; sign = -1
        elif c0 == "NW":
            rect = (-inner, -a, -a, a); axis = "y"; sign = -1
        else:
            rect = (-a, -inner, a, -a); axis = "x"; sign = 1
        x0, y0, x1, y1 = rect
        nsteps = 7
        for i in range(nsteps):
            f0, f1 = i / nsteps, (i + 1) / nsteps
            zt_ = z0 + (i + 1) * rise / nsteps
            if axis == "y":
                ya, yb = (y0 + f0 * (y1 - y0), y0 + f1 * (y1 - y0)) if sign > 0 else (y1 - f1 * (y1 - y0), y1 - f0 * (y1 - y0))
                stairs.box(x0, ya, zt_ - 0.35, x1, yb, zt_, "M_Wood")
            else:
                xa, xb = (x0 + f0 * (x1 - x0), x0 + f1 * (x1 - x0)) if sign > 0 else (x1 - f1 * (x1 - x0), x1 - f0 * (x1 - x0))
                stairs.box(xa, y0, zt_ - 0.35, xb, y1, zt_, "M_Wood")
        # rámpa-ütköző (lépcsőfok-élek síkja)
        def P(f, side, z):
            if axis == "y":
                yy = y0 + f * (y1 - y0) if sign > 0 else y1 - f * (y1 - y0)
                return (x0 if side == 0 else x1, yy, z)
            xx = x0 + f * (x1 - x0) if sign > 0 else x1 - f * (x1 - x0)
            return (xx, y0 if side == 0 else y1, z)
        za, zb_ = z0 + rise / nsteps * 0.5, z1
        ramps.hexa([P(0, 0, za - 0.15), P(0, 1, za - 0.15), P(1, 1, zb_ - 0.15), P(1, 0, zb_ - 0.15),
                    P(0, 0, za), P(0, 1, za), P(1, 1, zb_), P(1, 0, zb_)], "M_Invisible")
        # belső mellvéd a lépcső mentén (az akna felőli oldalon)
        if axis == "y":
            ix = x0 if x0 > 0 else x1
            px0, px1 = (ix - 0.06, ix) if x0 > 0 else (ix, ix + 0.06)
            ya, yb = (y0, y1)
            za0 = z0 if sign > 0 else z1
            zb0 = z1 if sign > 0 else z0
            solid.hexa([(px0, ya, za0), (px1, ya, za0), (px1, yb, zb0), (px0, yb, zb0),
                        (px0, ya, za0 + 0.95), (px1, ya, za0 + 0.95), (px1, yb, zb0 + 0.95), (px0, yb, zb0 + 0.95)], "M_WoodDark")
        else:
            iy = y0 if y0 > 0 else y1
            py0, py1 = (iy - 0.06, iy) if y0 > 0 else (iy, iy + 0.06)
            xa, xb = (x0, x1)
            za0 = z0 if sign > 0 else z1
            zb0 = z1 if sign > 0 else z0
            solid.hexa([(xa, py0, za0), (xb, py0, zb0), (xb, py1, zb0), (xa, py1, za0),
                        (xa, py0, za0 + 0.95), (xb, py0, zb0 + 0.95), (xb, py1, zb0 + 0.95), (xa, py1, za0 + 0.95)], "M_WoodDark")
        if k < n_fl:
            cx0, cy0, cx1, cy1 = corner_rect(c1)
            solid.box(cx0, cy0, z1 - 0.3, cx1, cy1, z1, "M_Wood")
    # harangpadló (nyitott a nyugati és déli lépcsősáv fölött)
    fz0 = floor_z - 0.3
    solid.box(-a, -a, fz0, inner, inner, floor_z, "M_Wood")
    solid.box(-inner, a, fz0, -a, inner, floor_z, "M_Wood")
    solid.box(a, -inner, fz0, inner, -a, floor_z, "M_Wood")
    solid.box(-a - 0.06, -a, floor_z, -a, a, floor_z + 0.95, "M_WoodDark")
    solid.box(-a, -a - 0.06, floor_z, a, -a, floor_z + 0.95, "M_WoodDark")
    # mennyezet a harangterem fölött + gerenda
    solid.box(-inner, -inner, 23.6, inner, inner, 23.9, "M_Wood")
    solid.box(-inner, -0.2, 23.2, inner, 0.2, 23.6, "M_WoodDark")
    walls.build("Harangtorony_Walls", root, col)
    roof.build("Harangtorony_Roof", root, col)
    deco.build("Harangtorony_Deco_NC", root, col)
    solid.build("Harangtorony_Solid", root, col)
    stairs.build("Harangtorony_Stairs_NC", root, col)
    ramps.build("Harangtorony_Ramp_INV", root, col)
    # harang (külön objektum a lengetéshez), kötél, jelölők
    bell_mk = empty("MK_Bell", (0, 0, 23.2), parent=root, collection=col)
    bell = MeshBuilder()
    bell.cylinder(0, 0, -0.25, 0.08, 0.25, "M_Iron", segs=6)
    bell.lathe([(0.0, -0.25), (0.3, -0.27), (0.42, -0.45), (0.47, -0.8), (0.55, -1.15), (0.72, -1.4), (0.74, -1.48), (0.6, -1.45), (0.0, -1.42)],
               0, 0, "M_Bronze", segs=16)
    bell.cylinder(0, 0, -1.65, 0.07, 0.3, "M_Iron", segs=6)
    bell.cylinder(0.0, 0.0, -3.6, 0.025, 2.0, "M_Cloth_White", segs=5)
    bell.build("Bell_NC", bell_mk, col)
    empty("MK_BellUse", (0, 0, floor_z + 0.9), parent=root, collection=col)
    empty("MK_Viewpoint", (0, 0, H + 6.0), parent=root, collection=col)
    return root


# ------------------------------------------------------------ fogadó
def tavern(col, x, y, facing):
    root = empty("B_Fogado", (x, y, 0), collection=col, rot_z=math.radians(FACING[facing]), size=1.5)
    walls, roof, deco, solid, stairs, ramps = (MeshBuilder() for _ in range(6))
    w, d, t = 12.0, 10.0, 0.35
    hw, hd = w / 2, d / 2
    H1, H2 = 3.6, 7.2
    top = H2 + 0.3
    frames = wall_frames(w, d)
    wm = "M_Plaster_Ochre"
    for key, fr in frames.items():
        F = F3(fr)
        L = fr[3]
        u0, u1 = (0.0, L) if key in ("front", "back") else (t, L - t)
        n = max(1, int((L - 0.8) / 2.4))
        us = [(i + 0.5) * L / n for i in range(n)]
        ops0, ops1 = [], []
        for u in us:
            if key in ("front", "right") and abs(u - L / 2) < 1.6:
                continue
            ops0.append((u - 0.55, u + 0.55, 1.0, 2.5))
        for u in us:
            ops1.append((u - 0.55, u + 0.55, H1 + 0.9, H1 + 2.5))
        if key == "front":
            ops0.append((L / 2 - 0.8, L / 2 + 0.8, 0.0, 2.7))
        walls.wall_openings(F, u0, u1, 0.0, H1, t, ops0, wm)
        walls.wall_openings(F, u0, u1, H1, H2, t, ops1, wm)
        walls.frame_box(F, u0, u1, H2, top + 1.0, -t, 0, wm)  # mellvéd
        deco.frame_box(F, -0.1, L + 0.1, top + 1.0, top + 1.12, -t - 0.05, 0.08, "M_Stone")
        deco.frame_box(F, -0.15, L + 0.15, H2 - 0.1, H2 + 0.2, 0.0, 0.14, "M_WindowFrame")
        deco.frame_box(F, -0.06, L + 0.06, 0.0, 0.7, 0.0, 0.06, "M_Stone")
        deco.frame_box(F, 0.0, L, H1 - 0.1, H1 + 0.05, 0.0, 0.06, "M_WindowFrame")
        for (a, b, c, dd) in ops0 + ops1:
            if c < 0.01:
                continue
            uc = (a + b) / 2
            deco.frame_box(F, a - 0.1, b + 0.1, c - 0.18, c, 0.0, 0.15, "M_WindowFrame")
            deco.frame_box(F, a - 0.12, b + 0.12, dd, dd + 0.15, 0.0, 0.1, "M_WindowFrame")
            deco.frame_box(F, a - 0.6, a - 0.08, c, dd, 0.0, 0.045, "M_Shutter_Red")
            deco.frame_box(F, b + 0.08, b + 0.6, c, dd, 0.0, 0.045, "M_Shutter_Red")
        if key == "front":
            deco.frame_box(F, L / 2 - 1.0, L / 2 + 1.0, 2.7, 2.95, 0.0, 0.14, "M_Stone")
            deco.frame_box(F, L / 2 - 1.0, L / 2 - 0.8, 0.0, 2.7, 0.0, 0.14, "M_Stone")
            deco.frame_box(F, L / 2 + 0.8, L / 2 + 1.0, 0.0, 2.7, 0.0, 0.14, "M_Stone")
            shop_sign(deco, F, L / 2 + 1.6, 3.2, "M_Cloth_Red")
            wall_lamp(deco, F, L / 2 - 1.5, 2.6)
            # ponyva a bejárat fölött
            roof.frame_box(F, L / 2 - 1.5, L / 2 + 1.5, 3.0, 3.1, 0.0, 1.4, "M_Cloth_Red")
    # padlók
    solid.box(-hw + t, -hd + t, 0.0, hw - t, hd - t, 0.08, "M_Wood")
    # első emeleti födém, lyuk a lépcső fölött (x -1.4..3.0, y 3.55..4.65)
    sy0, sy1 = hd - t - 1.1, hd - t
    for (a, b, c, dd) in ((-hw + t, -hd + t, hw - t, sy0), (-hw + t, sy0, -1.4, sy1), (3.0, sy0, hw - t, sy1)):
        solid.box(a, b, H1 - 0.25, c, dd, H1, "M_Wood")
    solid.box(-1.4, sy0 - 0.05, H1, 3.0, sy0, H1 + 0.95, "M_WoodDark")
    # tetőfödém, lejáró nyílás (x -5.65..-4.55, y -1.1..1.5)
    lx0, lx1 = -hw + t, -hw + t + 1.1
    for (a, b, c, dd) in ((-hw + t, -hd + t, hw - t, -1.1), (-hw + t, 1.5, hw - t, hd - t), (lx1, -1.1, hw - t, 1.5)):
        roof.box(a, b, H2, c, dd, top, "M_Stone")
    roof.box(lx1, -1.1, top, lx1 + 0.08, 1.5, top + 0.5, "M_WoodDark")
    # 1. lépcső: földszint → emelet, a hátsó fal mentén (x 4.6 → -1.4)
    def flight(x_a, x_b, y_a, y_b, z_a, z_b, along, n):
        for i in range(n):
            f0, f1 = i / n, (i + 1) / n
            zt_ = z_a + (i + 1) * (z_b - z_a) / n
            if along == "x":
                xa = x_a + f0 * (x_b - x_a); xb = x_a + f1 * (x_b - x_a)
                stairs.box(xa, y_a, zt_ - 0.4, xb, y_b, zt_, "M_Wood")
            else:
                ya = y_a + f0 * (y_b - y_a); yb = y_a + f1 * (y_b - y_a)
                stairs.box(x_a, ya, zt_ - 0.4, x_b, yb, zt_, "M_Wood")
        za = z_a + (z_b - z_a) / n * 0.5
        if along == "x":
            ramps.hexa([(x_a, y_a, za - 0.15), (x_b, y_a, z_b - 0.15), (x_b, y_b, z_b - 0.15), (x_a, y_b, za - 0.15),
                        (x_a, y_a, za), (x_b, y_a, z_b), (x_b, y_b, z_b), (x_a, y_b, za)], "M_Invisible")
        else:
            ramps.hexa([(x_a, y_a, za - 0.15), (x_b, y_a, za - 0.15), (x_b, y_b, z_b - 0.15), (x_a, y_b, z_b - 0.15),
                        (x_a, y_a, za), (x_b, y_a, za), (x_b, y_b, z_b), (x_a, y_b, z_b)], "M_Invisible")
    flight(4.6, -1.4, sy0, sy1, 0.08, H1, "x", 18)
    # 2. lépcső: emelet → tetőterasz, a bal fal mentén (y -3.0 → 1.5)
    flight(lx0, lx1, -3.0, 1.5, H1, top, "y", 18)
    # bútorok – földszint
    solid.box(-4.6, -4.2, 0.08, -3.8, 1.6, 1.1, "M_WoodDark")       # pult
    solid.box(-4.7, -4.3, 1.1, -3.7, 1.7, 1.18, "M_Wood")
    for i in range(4):
        solid.cylinder(-5.22, -3.6 + i * 1.4, 0.0, 0.35, 0.9, "M_Wood", segs=8)   # hordók a pult mögött
    for (tx, ty) in ((-1.5, -2.5), (1.5, -2.5), (1.5, 0.8), (-1.5, 0.8), (4.3, -2.8)):
        solid.box(tx - 0.7, ty - 0.45, 0.8, tx + 0.7, ty + 0.45, 0.88, "M_Wood")
        for sx in (-0.6, 0.6):
            for sy in (-0.35, 0.35):
                deco.box(tx + sx - 0.05, ty + sy - 0.05, 0.08, tx + sx + 0.05, ty + sy + 0.05, 0.8, "M_WoodDark")
        for sy in (-0.85, 0.85):
            solid.box(tx - 0.7, ty + sy - 0.18, 0.08, tx + 0.7, ty + sy + 0.18, 0.5, "M_WoodDark")
        deco.cylinder(tx + 0.2, ty, 0.88, 0.06, 0.14, "M_Bronze", segs=6)
    # kandalló a jobb falon
    solid.box(hw - t - 0.8, -1.2, 0.08, hw - t, 1.2, 1.3, "M_Stone")
    deco.box(hw - t - 0.7, -0.7, 0.1, hw - t - 0.1, 0.7, 0.35, "M_Coals")
    solid.box(hw - t - 1.0, -1.4, 1.3, hw - t, 1.4, 1.5, "M_StoneDark")
    solid.box(hw - t - 0.7, -0.9, 1.5, hw - t, 0.9, H1 - 0.25, "M_Stone")
    empty("MK_FireLight", (hw - t - 1.0, 0, 0.8), parent=root, collection=col)
    # emelet: ágyak, ládák
    for (bx, by) in ((3.5, -3.3), (0.6, -3.3)):
        solid.box(bx - 1.0, by - 0.6, H1, bx + 1.0, by + 0.6, H1 + 0.5, "M_Wood")
        deco.box(bx - 0.95, by - 0.55, H1 + 0.5, bx + 0.95, by + 0.55, H1 + 0.62, "M_Cloth_White")
        deco.box(bx + 0.5, by - 0.45, H1 + 0.62, bx + 0.9, by + 0.45, H1 + 0.75, "M_Cloth_White")
        deco.box(bx - 0.95, by - 0.56, H1 + 0.62, bx + 0.3, by + 0.56, H1 + 0.68, "M_Cloth_Blue")
    solid.box(4.5, 0.5, H1, 5.4, 2.6, H1 + 0.7, "M_WoodDark")
    solid.box(-2.5, 0.0, H1 + 0.75, -0.5, 1.2, H1 + 0.83, "M_Wood")
    # tetőterasz kellékei
    for (px, py) in ((3.0, -3.5), (-2.0, -3.5), (4.6, -1.5)):
        solid.cylinder(px, py, top, 0.35, 0.5, "M_Roof_Brown", segs=8)
        deco.icosphere_ish(px, py, top + 0.75, 0.45, "M_Leaves", seed=int(px * 10))
    walls.build("Fogado_Walls", root, col)
    roof.build("Fogado_Roof", root, col)
    deco.build("Fogado_Deco_NC", root, col)
    solid.build("Fogado_Solid", root, col)
    stairs.build("Fogado_Stairs_NC", root, col)
    ramps.build("Fogado_Ramp_INV", root, col)
    return root, top


# ------------------------------------------------------------ kovácsműhely
def forge(col, x, y, facing):
    root = empty("B_Kovacsmuhely", (x, y, 0), collection=col, rot_z=math.radians(FACING[facing]), size=1.5)
    walls, roof, deco, solid = (MeshBuilder() for _ in range(4))
    w, d, t = 10.0, 8.0, 0.4
    hw, hd = w / 2, d / 2
    H = 4.4
    frames = wall_frames(w, d)
    wm = "M_Stone"
    for key, fr in frames.items():
        F = F3(fr)
        L = fr[3]
        u0, u1 = (0.0, L) if key in ("front", "back") else (t, L - t)
        ops = []
        if key == "front":
            ops = [(3.4, 6.6, 0.0, 3.2), (1.0, 2.2, 1.4, 2.6), (7.8, 9.0, 1.4, 2.6)]
        elif key in ("left", "right"):
            ops = [(L / 2 - 0.6, L / 2 + 0.6, 1.4, 2.6)]
        walls.wall_openings(F, u0, u1, 0.0, H, t, ops, wm)
        for (a, b, c, dd) in ops:
            deco.frame_box(F, a - 0.15, b + 0.15, dd, dd + 0.3, 0.0, 0.12, "M_WoodDark")
            if c > 0:
                deco.frame_box(F, a - 0.1, b + 0.1, c - 0.15, c, 0.0, 0.15, "M_WoodDark")
        if key == "front":
            shop_sign(deco, F, 2.6, 3.9, "M_Iron")
            wall_lamp(deco, F, 7.3, 2.9)
            # nyitott kapuszárnyak
            deco.frame_box(F, 1.8, 3.35, 0.05, 3.1, 0.0, 0.12, "M_Wood")
    # döngölt kőpadló (különben a terep füve látszana bent)
    solid.box(-hw + t, -hd + t, 0.0, hw - t, hd - t, 0.06, "M_StoneDark")
    zt, ta = gable_roof(walls, roof, deco, w, d, H, pitch_deg=34.0, roof_mat="M_Roof_Brown",
                        wall_mat="M_Stone", t=t, attic_window=False)
    # tűzhely (kohó) a jobb hátsó sarokban + kürtő
    fx, fy = 2.9, 2.4
    solid.box(fx - 1.2, fy - 0.9, 0.0, fx + 1.2, fy + 0.9, 0.95, "M_StoneDark")
    deco.box(fx - 0.9, fy - 0.6, 0.95, fx + 0.9, fy + 0.5, 1.08, "M_Coals")
    walls.hexa([(fx - 1.2, fy - 0.9, 2.2), (fx + 1.2, fy - 0.9, 2.2), (fx + 1.2, fy + 0.9, 2.2), (fx - 1.2, fy + 0.9, 2.2),
                (fx - 0.45, fy - 0.1, 3.4), (fx + 0.45, fy - 0.1, 3.4), (fx + 0.45, fy + 0.8, 3.4), (fx - 0.45, fy + 0.8, 3.4)], "M_StoneDark")
    chimney(walls, deco, fx, fy + 0.35, zt, extra=1.2, size=0.9, mat="M_StoneDark", H=3.4)
    # fújtató, üllő, munkapad, szerszámok
    solid.box(fx - 2.6, fy - 0.4, 0.5, fx - 1.4, fy + 0.6, 0.9, "M_Wood")
    solid.box(0.2, -0.4, 0.0, 0.7, 0.4, 0.55, "M_WoodDark")
    solid.box(-0.1, -0.25, 0.55, 1.0, 0.25, 0.85, "M_Iron")
    solid.box(-0.6, -0.12, 0.62, -0.1, 0.12, 0.8, "M_Iron")
    solid.box(-hw + t, 1.6, 0.85, -hw + t + 0.9, hd - t, 0.95, "M_Wood")
    for i in range(6):
        deco.box(-hw + t, 1.9 + i * 0.32, 1.4, -hw + t + 0.06, 1.98 + i * 0.32, 2.4 - (i % 3) * 0.2, "M_Iron")
    # padlás a bal oldalon + ládák lépcsőnek
    solid.box(-hw + t, -hd + t, 2.75, -1.6, hd - t, 2.95, "M_Wood")
    solid.box(-1.5, -1.0, 0.0, -0.5, 0.0, 0.9, "M_Wood")
    solid.box(-1.5, 0.0, 0.0, -0.5, 1.0, 1.8, "M_Wood")
    solid.cylinder(-3.5, -2.8, 0.0, 0.38, 0.95, "M_Wood", segs=8)
    solid.cylinder(-2.6, -3.0, 0.0, 0.38, 0.95, "M_Wood", segs=8)
    deco.box(-hw + t + 0.2, 2.0, 2.95, -hw + t + 1.6, 3.4, 3.5, "M_Hay")
    walls.build("Kovacsmuhely_Walls", root, col)
    roof.build("Kovacsmuhely_Roof", root, col)
    deco.build("Kovacsmuhely_Deco_NC", root, col)
    solid.build("Kovacsmuhely_Solid", root, col)
    empty("MK_Forge", (fx, fy - 1.1, 1.0), parent=root, collection=col)
    empty("MK_ForgeLight", (fx, fy - 0.6, 1.6), parent=root, collection=col)
    return root


# ------------------------------------------------------------ városkapu és fal
def gate(col, x, y):
    root = empty("B_Kapu", (x, y, 0), collection=col, size=1.5)
    walls, roof, deco, solid = (MeshBuilder() for _ in range(4))
    w, d, H = 9.0, 6.0, 12.0
    hw, hd = w / 2, d / 2
    pw = 2.2  # átjáró fél-szélessége
    walls.box(-hw, -hd, 0, -pw, hd, H, "M_Stone")
    walls.box(pw, -hd, 0, hw, hd, H, "M_Stone")
    walls.box(-pw, -hd, 5.5, pw, hd, H, "M_Stone")
    roof.box(-hw, -hd, H, hw, hd, H + 0.05, "M_StoneDark")
    # pártázat
    for side in (-1, 1):
        for i in range(5):
            u = -hw + 0.2 + i * (w - 0.8) / 4
            walls.box(u, side * hd - (0.5 if side > 0 else 0), H, u + 0.6, side * hd + (0.5 if side < 0 else 0), H + 1.1, "M_Stone")
        for i in range(3):
            v = -hd + 0.6 + i * (d - 1.8) / 2
            walls.box(side * hw - (0.5 if side > 0 else 0), v, H, side * hw + (0.5 if side < 0 else 0), v + 0.6, H + 1.1, "M_Stone")
    # boltív-díszítés és címerpajzs
    for side in (-1, 1):
        F = (Vector((-hw, side * hd, 0)) if side < 0 else Vector((hw, hd, 0)),
             Vector((1, 0, 0)) if side < 0 else Vector((-1, 0, 0)), Vector((0, side, 0)))
        deco.frame_box(F, hw - pw - 0.3, hw + pw + 0.3, 5.5, 6.0, 0.0, 0.15, "M_StoneDark")
        deco.frame_box(F, hw - pw - 0.3, hw - pw, 0.0, 5.5, 0.0, 0.15, "M_StoneDark")
        deco.frame_box(F, hw + pw, hw + pw + 0.3, 0.0, 5.5, 0.0, 0.15, "M_StoneDark")
        deco.frame_box(F, hw - 0.6, hw + 0.6, 7.2, 8.6, 0.0, 0.12, "M_Cloth_Blue")
        deco.frame_box(F, hw - 0.25, hw + 0.25, 7.6, 8.2, 0.12, 0.16, "M_Gold")
        deco.frame_box(F, -0.1, w + 0.1, 10.8, 11.1, 0.0, 0.15, "M_StoneDark")
        for i in (1.5, w - 1.5):
            deco.frame_box(F, i - 0.15, i + 0.15, 8.5, 9.6, 0.0, 0.03, "M_WindowGlass")
    # belső lépcső helyett: külső falépcső a fal tetejére (a kapu hátsó oldalán)
    # városfal mindkét irányban
    for side in (-1, 1):
        xa, xb = side * hw, side * 34.0
        x0, x1 = min(xa, xb), max(xa, xb)
        walls.box(x0, -0.8, 0, x1, 0.8, 7.0, "M_Stone")
        n = int((x1 - x0) / 1.4)
        for i in range(n):
            u = x0 + 0.3 + i * 1.4
            walls.box(u, -0.8, 7.0, u + 0.7, -0.4, 7.9, "M_Stone")
        # saroktorony
        tx = side * 35.5
        walls.cylinder(tx, 0, 0, 2.4, 9.0, "M_Stone", segs=12)
        roof.cylinder(tx, 0, 9.0, 2.7, 3.2, "M_Roof_Red", segs=12, r_top=0.05)
    # fafeljáró a fal belső oldalán (a városból felfelé)
    for side in (-1, 1):
        sx = side * 8.0
        for i in range(20):
            z = 0.35 * (i + 1)
            solid.box(sx + side * i * 0.7 - 0.35, 0.8, z - 0.3, sx + side * i * 0.7 + 0.35, 2.0, z, "M_Wood")
    walls.build("Kapu_Walls", root, col)
    roof.build("Kapu_Roof", root, col)
    deco.build("Kapu_Deco_NC", root, col)
    solid.build("Kapu_Solid", root, col)
    return root, H


# ------------------------------------------------------------ malom (vízikerék)
def mill(col, x, y):
    info = house(col, "Malom", x, y, "S", 10.0, 8.0, 2, "M_Plaster_White", roof_mat="M_Roof_Brown",
                 shutter="M_Shutter_Red", timber=True, chimney_at=(3.0, 1.8), pitch=40.0)
    root = info["root"]
    # vízikerék a nyugati oldalon, tengely az x irányban
    wheel_mk = empty("Malom_Kerek_Spin", (-5.0 - 0.9, 0.0, 1.3), parent=root, collection=col)
    wb = MeshBuilder()
    R = 3.0
    n = 12
    for i in range(n):
        a = 2 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        # lapát
        wb.m = Matrix.Rotation(a, 4, "X")
        wb.box(-0.5, -0.06, R - 0.9, 0.5, 0.06, R + 0.1, "M_Wood")
        wb.box(-0.06, -0.05, 0.2, 0.06, 0.05, R - 0.5, "M_WoodDark")
        wb.box(-0.55, -0.4, R - 0.6, -0.45, 0.4, R - 0.5, "M_WoodDark")
        wb.box(0.45, -0.4, R - 0.6, 0.55, 0.4, R - 0.5, "M_WoodDark")
    wb.m = Matrix.Identity(4)
    wb.m = Matrix.Rotation(math.pi / 2, 4, "Y")
    wb.cylinder(0, 0, -0.7, 0.3, 1.4, "M_WoodDark", segs=8)
    wb.m = Matrix.Identity(4)
    wb.build("Malom_Kerek_NC", wheel_mk, col)
    return info


# ------------------------------------------------------------ híd
def bridge(col, x0, x1, y, wdt=6.0):
    root = empty("B_Hid", (0, 0, 0), collection=col)
    deck, walls, deco = MeshBuilder(), MeshBuilder(), MeshBuilder()
    xm = (x0 + x1) / 2
    zmid = 1.2
    hw = wdt / 2
    segs = 10
    def ztop(xx):
        f = 1 - abs(xx - xm) / ((x1 - x0) / 2)
        return 0.05 + (zmid - 0.05) * math.sin(f * math.pi / 2)
    a0, a1 = x0 + 2.5, x1 - 2.5
    for i in range(segs):
        xa = x0 + (x1 - x0) * i / segs
        xb = x0 + (x1 - x0) * (i + 1) / segs
        def zbot(xx):
            if xx <= a0 or xx >= a1:
                return -1.6
            f = (xx - a0) / (a1 - a0)
            return -1.6 + (zmid - 0.6 + 1.6) * math.sin(f * math.pi)
        deck.hexa([(xa, -hw, ztop(xa) - 0.25), (xb, -hw, ztop(xb) - 0.25), (xb, hw, ztop(xb) - 0.25), (xa, hw, ztop(xa) - 0.25),
                   (xa, -hw, ztop(xa)), (xb, -hw, ztop(xb)), (xb, hw, ztop(xb)), (xa, hw, ztop(xa))], "M_Cobble")
        for s in (-1, 1):
            ya, yb = (s * hw, s * (hw + 0.4)) if s > 0 else (s * (hw + 0.4), s * hw)
            walls.hexa([(xa, ya, zbot(xa)), (xb, ya, zbot(xb)), (xb, yb, zbot(xb)), (xa, yb, zbot(xa)),
                        (xa, ya, ztop(xa) + 0.9), (xb, ya, ztop(xb) + 0.9), (xb, yb, ztop(xb) + 0.9), (xa, yb, ztop(xa) + 0.9)], "M_Stone")
        deck.hexa([(xa, -hw, zbot(xa)), (xb, -hw, zbot(xb)), (xb, hw, zbot(xb)), (xa, hw, zbot(xa)),
                   (xa, -hw, ztop(xa) - 0.25), (xb, -hw, ztop(xb) - 0.25), (xb, hw, ztop(xb) - 0.25), (xa, hw, ztop(xa) - 0.25)], "M_Stone",
                  skip=("top",))
    for xx in (x0 + 0.3, x1 - 0.3):
        for s in (-1, 1):
            deco.cylinder(xx, s * (hw + 0.2), ztop(xx) + 0.9, 0.25, 0.3, "M_Stone", segs=8)
    deck.build("Hid_Solid", root, col)
    walls.build("Hid_Walls", root, col)
    deco.build("Hid_Deco_NC", root, col)
    root.location = (0, y, 0)
    return root


# ------------------------------------------------------------ terep
CX, CY = 15.0, 0.0
RX, RY = 95.0, 75.0
RIVER_X = 57.0


def terrain_h(x, y):
    e = math.sqrt(((x - CX) / RX) ** 2 + ((y - CY) / RY) ** 2)
    h = 0.0
    if e > 0.8:
        f = min(1.0, (e - 0.8) / 0.55)
        f = f * f * (3 - 2 * f)
        n = (math.sin(x * 0.07) * math.cos(y * 0.09) + math.sin(x * 0.023 + y * 0.031) * 1.5 + math.sin(y * 0.15 + 1.3) * 0.4)
        h = f * (24.0 + n * 6.0) + max(0.0, e - 1.35) * 25.0
    # folyómeder
    dx = abs(x - RIVER_X)
    bed = -1.5 + max(0.0, dx - 4.5) * 0.55
    if dx < 4.5:
        bed = -1.5
    return min(h, bed)


def build_terrain(col):
    import numpy as np  # noqa: F401
    step = 3.0
    xs = [(-205 + i * step) for i in range(int(450 / step) + 1)]
    ys = [(-210 + j * step) for j in range(int(420 / step) + 1)]
    verts = []
    for y in ys:
        for x in xs:
            verts.append((x, y, terrain_h(x, y)))
    nx = len(xs)
    faces = []
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    mesh = bpy.data.meshes.new("Terep")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(bpy.data.materials["M_Grass"])
    uv = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            p = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = (p.x / 6.0, p.y / 6.0)
    mesh.update()
    obj = bpy.data.objects.new("Terep_Solid", mesh)
    col.objects.link(obj)
    # víz
    wb = MeshBuilder()
    wb.box(RIVER_X - 7.5, -215, -1.1, RIVER_X + 7.5, 215, -0.65, "M_Water", skip=("bottom",))
    wb.build("Folyo_NC", None, col)
    # hegykoszorú: poláris rács, zajjal modulált gerincprofil
    mb = MeshBuilder()
    rr = random.Random(5)
    na = 144
    radii = [240, 285, 330, 375, 430, 500]
    base = [4, 28, 62, 80, 58, 30]
    ph = [rr.uniform(0, 6.28) for _ in range(4)]
    def mh(i, k):
        a = 2 * math.pi * i / na
        n = (0.55 + 0.25 * math.sin(3 * a + ph[0]) + 0.15 * math.sin(7 * a + ph[1]) + 0.1 * math.sin(13 * a + ph[2])
             + 0.06 * math.sin(29 * a + ph[3]))
        jit = random.Random(i * 31 + k).uniform(-0.12, 0.12)
        return base[k] * max(0.15, n + jit * (k > 0))
    grid = [[(CX + radii[k] * math.cos(2 * math.pi * i / na), CY + radii[k] * math.sin(2 * math.pi * i / na), mh(i, k))
             for k in range(len(radii))] for i in range(na)]
    for i in range(na):
        j = (i + 1) % na
        for k in range(len(radii) - 1):
            a0, a1, b0, b1 = grid[i][k], grid[j][k], grid[i][k + 1], grid[j][k + 1]
            mb.face([a0, b0, b1], "M_Mountain")
            mb.face([a0, b1, a1], "M_Mountain")
    mb.build("Hegyek_NC", None, col)
    # láthatatlan pályahatár
    inv = MeshBuilder()
    n = 64
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        e = 0.97
        p0 = (CX + RX * e * math.cos(a0), CY + RY * e * math.sin(a0))
        p1 = (CX + RX * e * math.cos(a1), CY + RY * e * math.sin(a1))
        nrm = Vector((p1[1] - p0[1], -(p1[0] - p0[0]), 0)).normalized() * 0.5
        inv.hexa([(p0[0], p0[1], -5), (p1[0], p1[1], -5), (p1[0] + nrm.x, p1[1] + nrm.y, -5), (p0[0] + nrm.x, p0[1] + nrm.y, -5),
                  (p0[0], p0[1], 80), (p1[0], p1[1], 80), (p1[0] + nrm.x, p1[1] + nrm.y, 80), (p0[0] + nrm.x, p0[1] + nrm.y, 80)], "M_Invisible")
    inv.build("Palyahatar_INV", None, col)


# ------------------------------------------------------------ utcák, kellékek
def streets(col):
    b = MeshBuilder()
    z = 0.04
    rects = [(-19, -16, 19, 16), (-10, 16, 10, 20.5), (19, -4, 50.5, 4), (-3, -52.0, 3, -16)]
    for r in rects:
        b.box(r[0], r[1], 0.0, r[2], r[3], z, "M_Cobble", skip=("bottom",))
    # járdaszegély a tér körül
    for (x0, y0, x1, y1) in ((-19, -16.2, 19, -16), (-19, 16, -10, 16.2), (10, 16, 19, 16.2)):
        b.box(x0, y0, 0, x1, y1, 0.12, "M_StoneDark")
    b.build("Utcak_Solid", None, col)
    d = MeshBuilder()
    for r in ((64, -3, 92, 3), (-3, -95, 3, -52), (66, 3, 70, 5.0)):
        d.box(r[0], r[1], 0.0, r[2], r[3], 0.03, "M_Dirt", skip=("bottom",))
    d.build("Foldut_Solid", None, col)


def square_props(col):
    solid, deco, water, lamps = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    # kút a tér közepén, oszloppal és aranycsillaggal
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
        c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
        solid.hexa([(2.7 * c0, 2.7 * s0, 0), (3.1 * c0, 3.1 * s0, 0), (3.1 * c1, 3.1 * s1, 0), (2.7 * c1, 2.7 * s1, 0),
                    (2.7 * c0, 2.7 * s0, 0.7), (3.1 * c0, 3.1 * s0, 0.7), (3.1 * c1, 3.1 * s1, 0.7), (2.7 * c1, 2.7 * s1, 0.7)], "M_Stone")
    solid.cylinder(0, 0, 0, 2.75, 0.1, "M_StoneDark", segs=12)
    water.cylinder(0, 0, 0.1, 2.72, 0.45, "M_Water", segs=12)
    solid.cylinder(0, 0, 0, 0.6, 1.2, "M_Stone", segs=8)
    solid.cylinder(0, 0, 1.2, 0.32, 3.4, "M_Stone", segs=8)
    deco.cylinder(0, 0, 4.6, 0.5, 0.25, "M_StoneDark", segs=8)
    star = []
    for i in range(10):
        a = math.pi / 2 + 2 * math.pi * i / 10
        r = 0.6 if i % 2 == 0 else 0.25
        star.append((r * math.cos(a), r * math.sin(a)))
    for k in range(10):
        a, b = star[k], star[(k + 1) % 10]
        deco.face([(a[0], -0.05, 5.5 + a[1]), (b[0], -0.05, 5.5 + b[1]), (0, -0.1, 5.5)], "M_Gold")
        deco.face([(b[0], 0.05, 5.5 + b[1]), (a[0], 0.05, 5.5 + a[1]), (0, 0.1, 5.5)], "M_Gold")
    # piaci standok
    for (sx, sy, rot, cloth) in ((-10, 8, 0, "M_Cloth_Red"), (10, -8, 0, "M_Cloth_Blue"), (-10, -8, 0, "M_Cloth_Yellow"),
                                 (11, 8, 0, "M_Cloth_White")):
        for px in (-1.4, 1.4):
            for py in (-0.9, 0.9):
                deco.box(sx + px - 0.06, sy + py - 0.06, 0, sx + px + 0.06, sy + py + 0.06, 2.3 + (0.4 if py > 0 else 0), "M_Wood")
        solid.box(sx - 1.4, sy - 0.8, 0.8, sx + 1.4, sy + 0.4, 0.9, "M_Wood")
        solid.hexa([(sx - 1.6, sy - 1.3, 2.25), (sx + 1.6, sy - 1.3, 2.25), (sx + 1.6, sy + 1.1, 2.75), (sx - 1.6, sy + 1.1, 2.75),
                    (sx - 1.6, sy - 1.3, 2.3), (sx + 1.6, sy - 1.3, 2.3), (sx + 1.6, sy + 1.1, 2.8), (sx - 1.6, sy + 1.1, 2.8)], cloth)
        for i in range(6):
            deco.icosphere_ish(sx - 1.1 + i * 0.44, sy - 0.3, 1.0, 0.16,
                               ["M_Cloth_Red", "M_FlowersYellow", "M_Leaves", "M_Bread"][i % 4], segs=6, rings=3, seed=i)
    # ládák, hordók – lépcsőnek is jók
    for (bx, by, h) in ((-17, -12, 1.0), (-17, -10.8, 1.0), (-17.2, -11.4, 2.0), (17, 12, 1.0), (16.0, 12, 1.0),
                        (6.5, 17.5, 1.0), (19.5, 5.0, 1.0), (28.6, 3.6, 1.0), (-19.6, 4.0, 1.0)):
        solid.box(bx - 0.5, by - 0.5, h - 1.0, bx + 0.5, by + 0.5, h, "M_Wood")
    for (bx, by) in ((-16, -13.5), (15.5, 13.5), (5.5, -16.5), (-7, -17), (36, 4.8)):
        solid.cylinder(bx, by, 0, 0.4, 1.0, "M_Wood", segs=8)
    # padok
    for (bx, by, rot) in ((-6, -4, 0), (6, 4, 0), (-6, 4, 0), (6, -4, 0)):
        solid.box(bx - 1.0, by - 0.25, 0.42, bx + 1.0, by + 0.25, 0.5, "M_Wood")
        for sx in (-0.8, 0.8):
            deco.box(bx + sx - 0.06, by - 0.2, 0, bx + sx + 0.06, by + 0.2, 0.42, "M_Iron")
    # utcai lámpák
    for (lx, ly) in ((-18, -15), (18, -15), (-18, 15), (18, 15), (-9, 15.5), (9, 15.5), (24, -3.6), (38, -3.6),
                     (30, 3.6), (45, 3.6), (-2.6, -30), (2.6, -38), (66, -3.5), (-2.6, -20)):
        street_lamp(lamps, solid, lx, ly)
    solid.build("Ter_Solid", None, col)
    deco.build("Ter_Deco_NC", None, col)
    water.build("Kut_Viz_NC", None, col)
    lamps.build("Utcalampak_NC", None, col)


def fences_and_trees(col):
    trees, trunks, deco = MeshBuilder(), MeshBuilder(), MeshBuilder()
    # fák a városban (törzs-ütközővel)
    for i, (x, y) in enumerate(((-6, 30), (8, 31), (26, 31), (-31, 22), (-34, -20), (-15, -32), (18, -31),
                                (50, 12), (49, -12), (75, -10), (80, 16), (-36, 8), (30, -18), (45, 21))):
        tree(trees, x, y, 0.0, "oak", i, s=1.0 + (i % 3) * 0.15)
        trunks.cylinder(x, y, 0, 0.3, 3.0, "M_Bark", segs=6)
    # fenyők a dombokon
    rr = random.Random(77)
    placed = 0
    tries = 0
    while placed < 170 and tries < 5000:
        tries += 1
        x = rr.uniform(-190, 220)
        y = rr.uniform(-200, 200)
        e = math.sqrt(((x - CX) / RX) ** 2 + ((y - CY) / RY) ** 2)
        if e < 0.92 or abs(x - RIVER_X) < 9:
            continue
        z = terrain_h(x, y)
        tree(trees, x, y, z, "pine" if rr.random() < 0.75 else "oak", 100 + placed, s=rr.uniform(1.0, 2.0))
        placed += 1
    # kerítések a kertekben
    for (x0, y0, x1, y1) in ((-30, 30, -18, 30), (20, -30, 30, -30), (48, 6, 48, 18), (-36, -10, -36, 6)):
        L = math.hypot(x1 - x0, y1 - y0)
        n = int(L / 1.2)
        for i in range(n + 1):
            px = x0 + (x1 - x0) * i / n
            py = y0 + (y1 - y0) * i / n
            deco.box(px - 0.06, py - 0.06, 0, px + 0.06, py + 0.06, 1.1, "M_Wood")
        if x0 == x1:
            deco.box(x0 - 0.04, y0, 0.45, x0 + 0.04, y1, 0.55, "M_Wood")
            deco.box(x0 - 0.04, y0, 0.85, x0 + 0.04, y1, 0.95, "M_Wood")
        else:
            deco.box(x0, y0 - 0.04, 0.45, x1, y0 + 0.04, 0.55, "M_Wood")
            deco.box(x0, y0 - 0.04, 0.85, x1, y0 + 0.04, 0.95, "M_Wood")
    trees.build("Fak_NC", None, col)
    trunks.build("Fatorzsek_INV", None, col)
    deco.build("Keritesek_NC", None, col)


def plank(col, name, p0, p1, width=0.7, z=None):
    """Tetők közötti pallóhíd (AC-szerű átjáró)."""
    b = MeshBuilder()
    a, c = Vector(p0), Vector(p1)
    dirv = (c - a)
    side = Vector((-dirv.y, dirv.x, 0)).normalized() * width / 2
    th = Vector((0, 0, 0.12))
    b.hexa([tuple(a - side - th), tuple(c - side - th), tuple(c + side - th), tuple(a + side - th),
            tuple(a - side), tuple(c - side), tuple(c + side), tuple(a + side)], "M_Wood")
    b.build(f"{name}_Solid", None, col)


# ------------------------------------------------------------ fő
def main():
    common.reset_scene()
    common.ensure_materials(TEX_DIR)
    scene = bpy.context.scene
    root_col = new_collection("Csillagrev")
    c_bld = new_collection("Epuletek", root_col)
    c_env = new_collection("Kornyezet", root_col)
    c_mk = new_collection("Jatekjelolok", root_col)

    world_root = empty("Csillagrev", (0, 0, 0), collection=root_col, size=3.0)

    # --- különleges épületek
    tower = bell_tower(c_bld, 0.0, 24.0)
    tav, tav_top = tavern(c_bld, -25.0, 0.0, "E")
    frg = forge(c_bld, 9.0, -22.0, "N")
    gate_root, gate_h = gate(c_bld, 0.0, -45.0)
    ml = mill(c_bld, 68.5, 9.0)
    br = bridge(c_bld, 50.5, 63.5, 0.0)

    # --- lakóházak: (név, x, y, homlokzat, w, d, szint, fal, tető, zsalu, egyéb)
    H = {}
    H["Varoshaza"] = house(c_bld, "Varoshaza", 15.5, 24.0, "S", 13.0, 9.0, 3, "M_Plaster_Lemon", "M_Roof_Slate",
                           "M_Shutter_Green", balcony=True, chimney_at=(-4.0, 2.0), flowers="M_Flowers")
    H["Pekseg"] = house(c_bld, "Pekseg", -9.0, -22.0, "N", 10.0, 8.0, 2, "M_Plaster_Cream", "M_Roof_Red",
                        "M_Shutter_Blue", sign="M_Bread", chimney_at=(-3.0, 1.6), extra_chimney=3.2, flowers="M_FlowersYellow")
    H["Haz_EN1"] = house(c_bld, "Haz_EN1", 24.0, 9.0, "S", 8.0, 9.0, 3, "M_Plaster_Salmon", "M_Roof_Red",
                         "M_Shutter_Green", chimney_at=(2.0, 1.5), flowers="M_Flowers")
    H["Haz_EN2"] = house(c_bld, "Haz_EN2", 33.75, 8.5, "S", 6.5, 8.0, 4, "M_Plaster_Sky", "M_Roof_Brown",
                         "M_Shutter_Red", timber=False, chimney_at=(-1.5, -1.4))
    H["Haz_EN3"] = house(c_bld, "Haz_EN3", 43.5, 9.0, "S", 8.0, 9.0, 2, "M_Plaster_Mint", "M_Roof_Red",
                         "M_Shutter_Green", timber=True, chimney_at=(2.5, 1.5))
    H["Haz_ES1"] = house(c_bld, "Haz_ES1", 23.0, -9.0, "N", 7.0, 9.0, 2, "M_Plaster_Rose", "M_Roof_Red",
                         "M_Shutter_Blue", flowers="M_FlowersYellow", sign="M_Cloth_Blue")
    H["Haz_ES2"] = house(c_bld, "Haz_ES2", 33.0, -8.5, "N", 8.0, 8.0, 3, "M_Plaster_Cream", "M_Roof_Brown",
                         "M_Shutter_Green", balcony=True, chimney_at=(-2.0, -1.0))
    H["Haz_ES3"] = house(c_bld, "Haz_ES3", 43.0, -9.0, "N", 9.0, 7.0, 3, "M_Plaster_Ochre", "M_Roof_Red",
                         "M_Shutter_Red", door_side="left", chimney_at=(1.5, 1.2))
    H["Haz_NW1"] = house(c_bld, "Haz_NW1", -13.0, 23.5, "S", 9.0, 8.0, 2, "M_Plaster_Mint", "M_Roof_Brown",
                         "M_Shutter_Red", timber=True, chimney_at=(2.5, 1.5), flowers="M_Flowers")
    H["Haz_NW2"] = house(c_bld, "Haz_NW2", -24.5, 22.5, "S", 8.0, 9.0, 3, "M_Plaster_White", "M_Roof_Red",
                         "M_Shutter_Blue", chimney_at=(-2.0, 1.5))
    H["Haz_W1"] = house(c_bld, "Haz_W1", -25.0, 11.5, "E", 8.0, 8.0, 2, "M_Plaster_Rose", "M_Roof_Red",
                        "M_Shutter_Green", flowers="M_FlowersYellow")
    H["Haz_W2"] = house(c_bld, "Haz_W2", -25.0, -14.0, "E", 10.0, 8.0, 3, "M_Plaster_Sky", "M_Roof_Slate",
                        "M_Shutter_Red", chimney_at=(3.0, 1.4), balcony=True)
    H["Haz_SW"] = house(c_bld, "Haz_SW", -23.0, -27.0, "N", 8.0, 8.0, 3, "M_Plaster_Ochre", "M_Roof_Brown",
                        "M_Shutter_Green", timber=True)
    H["Haz_SE"] = house(c_bld, "Haz_SE", 22.5, -24.0, "N", 9.0, 8.0, 2, "M_Plaster_White", "M_Roof_Red",
                        "M_Shutter_Blue", chimney_at=(-2.5, 1.4), flowers="M_Flowers")
    H["Haz_NE1"] = house(c_bld, "Haz_NE1", 28.5, 23.5, "S", 8.0, 8.0, 2, "M_Plaster_Ochre", "M_Roof_Red",
                         "M_Shutter_Green", chimney_at=(2.0, 1.4))
    H["Haz_NE2"] = house(c_bld, "Haz_NE2", 38.5, 22.5, "S", 7.0, 9.0, 3, "M_Plaster_Cream", "M_Roof_Brown",
                         "M_Shutter_Red", timber=True)


    # --- játékjelölők
    def at(root, lx, ly, lz):
        return root.matrix_world @ Vector((lx, ly, lz))

    bpy.context.view_layer.update()
    lanterns = [
        (H["Varoshaza"]["root"], (0.0, 0.0, H["Varoshaza"]["ridge"])),
        (tav, (3.6, 2.8, tav_top)),
        (H["Pekseg"]["root"], (H["Pekseg"]["chimney"][0], H["Pekseg"]["chimney"][1], H["Pekseg"]["chimney"][2])),
        (H["Haz_EN2"]["root"], (0.0, 0.0, H["Haz_EN2"]["ridge"])),
        (ml["root"], (0.0, 0.0, ml["ridge"])),
        (gate_root, (0.0, 0.0, gate_h + 0.05)),
    ]
    for i, (parent, loc) in enumerate(lanterns, start=1):
        lantern(c_mk, i, parent, loc)
    shards = [
        (H["Varoshaza"]["root"], (H["Varoshaza"]["chimney"][0], H["Varoshaza"]["chimney"][1], H["Varoshaza"]["chimney"][2])),
        (tav, (-2.0, 0.6, 3.6 + 0.85)),
        (frg, (-3.6, -2.0, 2.95)),
        (br, (57.0, 0.0, -1.45)),
        (gate_root, (-31.0, 0.2, 7.0)),
        (H["Haz_ES3"]["root"], (0.0, 0.0, H["Haz_ES3"]["ridge"])),
        (tower, (2.8, -2.8, 24.95)),
        (H["Haz_NW1"]["root"], (0.0, 0.0, H["Haz_NW1"]["ridge"])),
    ]
    for i, (parent, loc) in enumerate(shards, start=1):
        shard(c_mk, i, parent, loc)
    empty("MK_Spawn", (2.0, -9.0, 0.1), collection=c_mk, rot_z=0.0)
    carts = [(-6.4, 24.0, 90), (12.0, 17.8, 0), (31.0, 2.2, 0), (-17.5, -6.0, 90), (40.5, -2.6, 0)]
    for i, (x, y, r) in enumerate(carts, start=1):
        hay_cart(c_env, i, x, y, r)

    # --- környezet
    build_terrain(c_env)
    streets(c_env)
    square_props(c_env)
    fences_and_trees(c_env)

    # mindent a gyökér alá
    for o in bpy.data.objects:
        if o.parent is None and o is not world_root:
            o.parent = world_root

    # --- statisztika
    tris = 0
    for o in bpy.data.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
    print(f"[varos] objektumok: {len(bpy.data.objects)}, háromszögek: {tris}")

    # --- mentés és export
    os.makedirs(MODEL_DIR, exist_ok=True)
    common.write_material_json(os.path.join(MODEL_DIR, "materials.json"))
    # előbb export: így az FBX nem tárol helyi .blend-útvonalat
    common.export_fbx(os.path.join(MODEL_DIR, "Csillagrev_Varos.fbx"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT_DIR, "Blender", "Csillagrev_Varos.blend"),
                                relative_remap=True, compress=True)
    print("[varos] kész")


if __name__ == "__main__":
    main()
