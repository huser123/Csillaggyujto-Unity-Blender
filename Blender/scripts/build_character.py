"""A lámpagyújtó (játékos) figurája.

Futtatás:  blender -b --python Blender/scripts/build_character.py

Merev testrészekből álló, ízületenként tagolt figura: minden rész külön
objektum, origója az ízület forgáspontja. A mozgást a Unity-oldali
`PlayerAnimator` procedurálisan számolja (futás, mászás, ugrás, kapaszkodás),
ezért nincs csontváz és nincs előre rögzített animáció.
Elöl: -Y (Blender) → +Z (Unity).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
import common  # noqa: E402
from common import MeshBuilder, empty  # noqa: E402

ROOT_DIR = os.path.abspath(os.path.join(HERE, "..", ".."))
TEX_DIR = os.path.join(ROOT_DIR, "Unity", "Assets", "Csillagrev", "Textures")
MODEL_DIR = os.path.join(ROOT_DIR, "Unity", "Assets", "Csillagrev", "Models")


def part(name, pivot, parent, parent_pivot, col, fill):
    b = MeshBuilder()
    b.m = Matrix.Translation(-Vector(pivot))
    fill(b)
    o = b.build(name, None, col)
    o.parent = parent
    o.location = Vector(pivot) - Vector(parent_pivot)
    return o


def limb(b, x, y, z_top, z_bot, r_top, r_bot, mat, segs=7):
    b.cylinder(x, y, z_bot, r_bot, z_top - z_bot, mat, segs=segs, r_top=r_top)


def main():
    common.reset_scene()
    common.ensure_materials(TEX_DIR)
    col = bpy.context.scene.collection
    root = empty("Lampagyujto", (0, 0, 0), collection=col, size=0.4)

    # --- csípő + kabátszárny
    hips_p = (0, 0, 0.95)
    def hips(b):
        b.box(-0.17, -0.11, 0.86, 0.17, 0.11, 1.02, "M_Trousers")
        b.lathe([(0.27, 0.58), (0.245, 0.8), (0.2, 1.0)], 0, 0, "M_Coat", segs=10, smooth=False)
        b.box(-0.205, -0.15, 0.97, 0.205, 0.15, 1.05, "M_Belt")
        b.box(-0.05, -0.16, 0.975, 0.05, -0.145, 1.045, "M_Gold")
        b.box(0.17, -0.06, 0.78, 0.27, 0.1, 0.96, "M_Belt")  # oldaltáska
    hips_o = part("Hips", hips_p, root, (0, 0, 0), col, hips)

    # --- törzs
    torso_p = (0, 0, 1.02)
    def torso(b):
        b.hexa([(-0.19, -0.12, 1.02), (0.19, -0.12, 1.02), (0.19, 0.12, 1.02), (-0.19, 0.12, 1.02),
                (-0.23, -0.13, 1.44), (0.23, -0.13, 1.44), (0.23, 0.13, 1.44), (-0.23, 0.13, 1.44)], "M_Coat")
        b.hexa([(-0.23, -0.13, 1.44), (0.23, -0.13, 1.44), (0.23, 0.13, 1.44), (-0.23, 0.13, 1.44),
                (-0.12, -0.09, 1.5), (0.12, -0.09, 1.5), (0.12, 0.09, 1.5), (-0.12, 0.09, 1.5)], "M_Coat")
        # gombsor és hajtóka
        for i in range(4):
            z = 1.1 + i * 0.09
            b.box(-0.02, -0.135, z, 0.02, -0.12, z + 0.03, "M_Gold")
        b.hexa([(-0.1, -0.135, 1.3), (0.0, -0.135, 1.2), (0.0, -0.125, 1.2), (-0.1, -0.125, 1.3),
                (-0.16, -0.14, 1.44), (0.0, -0.14, 1.3), (0.0, -0.13, 1.3), (-0.16, -0.13, 1.44)], "M_Coat")
        # sál
        b.lathe([(0.13, 1.42), (0.15, 1.47), (0.12, 1.55), (0.09, 1.56)], 0, 0, "M_Scarf", segs=10, smooth=False)
        b.box(0.03, -0.15, 1.18, 0.1, -0.11, 1.46, "M_Scarf")
        # gyújtórúd a háton, átlósan
        b.m = b.m @ Matrix.Translation((0, 0.16, 1.25)) @ Matrix.Rotation(math.radians(35), 4, "Y")
        b.cylinder(0, 0, -0.75, 0.018, 1.5, "M_Wood", segs=5)
        b.cylinder(0, 0, 0.75, 0.03, 0.08, "M_Bronze", segs=6)
        b.box(-0.02, -0.02, 0.8, 0.06, 0.02, 0.86, "M_Bronze")
        b.m = Matrix.Translation(-Vector(torso_p))
        b.box(-0.2, 0.13, 1.18, 0.2, 0.16, 1.24, "M_Belt")
    torso_o = part("Torso", torso_p, hips_o, hips_p, col, torso)

    # --- fej + csuklya
    head_p = (0, 0, 1.53)
    def head(b):
        b.icosphere_ish(0, -0.02, 1.66, 0.115, "M_Skin", segs=8, rings=5, sz=1.1, seed=3)
        b.box(-0.06, -0.14, 1.67, -0.03, -0.125, 1.69, "M_Boots")
        b.box(0.03, -0.14, 1.67, 0.06, -0.125, 1.69, "M_Boots")
        b.box(-0.015, -0.15, 1.63, 0.015, -0.12, 1.665, "M_Skin")
        # csuklya: kissé hátrébb ülő héj + hátrafelé futó csúcs
        b.icosphere_ish(0, 0.035, 1.695, 0.155, "M_Coat", sx=1.0, sy=1.05, sz=1.08, segs=9, rings=5, seed=4)
        b.hexa([(-0.07, 0.12, 1.66), (0.07, 0.12, 1.66), (0.07, 0.2, 1.66), (-0.07, 0.2, 1.66),
                (-0.02, 0.2, 1.8), (0.02, 0.2, 1.8), (0.02, 0.27, 1.74), (-0.02, 0.27, 1.74)], "M_Coat")
        b.lathe([(0.14, 1.53), (0.16, 1.58), (0.13, 1.6)], 0, 0.02, "M_Coat", segs=9, smooth=False)
    part("Head", head_p, torso_o, torso_p, col, head)

    # --- karok
    for side, sx in (("L", -1), ("R", 1)):
        sh_p = (sx * 0.25, 0, 1.42)
        el_p = (sx * 0.27, 0, 1.15)
        def upper(b, sx=sx):
            limb(b, sx * 0.25, 0, 1.46, 1.13, 0.075, 0.062, "M_Coat")
            b.icosphere_ish(sx * 0.25, 0, 1.43, 0.085, "M_Coat", segs=7, rings=4, seed=5)
        up = part(f"ArmUpper_{side}", sh_p, torso_o, torso_p, col, upper)
        def lower(b, sx=sx, side=side):
            limb(b, sx * 0.27, 0, 1.16, 0.92, 0.06, 0.052, "M_Coat")
            limb(b, sx * 0.27, 0, 0.95, 0.92, 0.065, 0.065, "M_Scarf" if side == "L" else "M_Coat")
            b.box(sx * 0.27 - 0.035, -0.045, 0.82, sx * 0.27 + 0.035, 0.045, 0.92, "M_Skin")
        lo = part(f"ArmLower_{side}", el_p, up, sh_p, col, lower)
        if side == "R":
            lamp_p = (0.27, 0, 0.84)
            def lamp(b):
                b.box(0.265, -0.01, 0.74, 0.275, 0.01, 0.85, "M_Iron")
                b.cylinder(0.27, 0, 0.7, 0.05, 0.04, "M_Iron", segs=6)
                b.box(0.21, -0.06, 0.55, 0.33, 0.06, 0.7, "M_PlayerLanternGlass")
                for ax in (-1, 1):
                    for ay in (-1, 1):
                        b.box(0.27 + ax * 0.06 - 0.012, ay * 0.06 - 0.012, 0.55, 0.27 + ax * 0.06 + 0.012, ay * 0.06 + 0.012, 0.7, "M_Iron")
                b.box(0.2, -0.07, 0.52, 0.34, 0.07, 0.55, "M_Iron")
            part("HandLamp", lamp_p, lo, el_p, col, lamp)

    # --- lábak
    for side, sx in (("L", -1), ("R", 1)):
        hip_p = (sx * 0.1, 0, 0.9)
        knee_p = (sx * 0.1, 0, 0.5)
        def upper(b, sx=sx):
            limb(b, sx * 0.1, 0, 0.92, 0.48, 0.085, 0.068, "M_Trousers")
        up = part(f"LegUpper_{side}", hip_p, hips_o, hips_p, col, upper)
        def lower(b, sx=sx):
            limb(b, sx * 0.1, 0, 0.5, 0.2, 0.066, 0.055, "M_Trousers")
            limb(b, sx * 0.1, 0, 0.26, 0.06, 0.068, 0.064, "M_Boots")
            b.box(sx * 0.1 - 0.06, -0.17, 0.0, sx * 0.1 + 0.06, 0.07, 0.09, "M_Boots")
            b.box(sx * 0.1 - 0.065, -0.07, 0.2, sx * 0.1 + 0.065, 0.07, 0.25, "M_Belt")
        part(f"LegLower_{side}", knee_p, up, hip_p, col, lower)

    # irányjelölő: a figura eleje (-Y); a Unity ebből igazítja a modellt +Z felé
    empty("MK_Front", (0, -0.6, 1.0), parent=root, collection=col, size=0.1)

    os.makedirs(MODEL_DIR, exist_ok=True)
    # előbb export: így az FBX nem tárol helyi .blend-útvonalat
    common.export_fbx(os.path.join(MODEL_DIR, "Lampagyujto.fbx"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT_DIR, "Blender", "Lampagyujto.blend"), compress=True)
    print("[szereplo] kész")


if __name__ == "__main__":
    main()
