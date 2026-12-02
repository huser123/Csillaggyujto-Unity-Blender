"""Csillagrév – közös Blender-segédek: anyagok, geometriaépítő, export.

A geometriát kódból építjük (nincs kézi modellezés), így a város bármikor
újragenerálható és paraméterezhető. Minden méter-alapú; az UV-k valós
méretarányúak (anyagonként megadott csempeméret), ezért a textúrák minden
felületen azonos sűrűségűek.

Elnevezési szabályok (a Unity-oldali építő ezekre épít):
  *_Walls   – külső fal: ütköző + mászható (Climbable réteg)
  *_Roof    – tető, járható ütköző
  *_Solid   – egyéb ütköző (padló, bútor, belső fal) – nem mászható
  *_NC      – csak látvány, nincs ütköző
  *_INV     – láthatatlan ütköző (rámpák, pályahatár)
  *_Hay     – szénakazal (puha érkezés, trigger)
  *_Spin    – forgó alkatrész (malomkerék)
  MK_*      – játékmenet-jelölő üres objektum (lámpás, szilánk, harang…)
"""
import math
import json
import bpy
from mathutils import Vector, Matrix

# ------------------------------------------------------------------ anyagok
# név: (szín, textúra, csempeméret m, simaság, fémesség, emisszió [r,g,b,erő] | None)
MATERIALS = {
    "M_Plaster_Cream":  ((0.93, 0.85, 0.68), "Plaster", 3.0, 0.15, 0.0, None),
    "M_Plaster_Ochre":  ((0.90, 0.68, 0.38), "Plaster", 3.0, 0.15, 0.0, None),
    "M_Plaster_Salmon": ((0.90, 0.60, 0.50), "Plaster", 3.0, 0.15, 0.0, None),
    "M_Plaster_Mint":   ((0.66, 0.80, 0.68), "Plaster", 3.0, 0.15, 0.0, None),
    "M_Plaster_Sky":    ((0.62, 0.73, 0.86), "Plaster", 3.0, 0.15, 0.0, None),
    "M_Plaster_White":  ((0.93, 0.92, 0.88), "Plaster", 3.0, 0.15, 0.0, None),
    "M_Plaster_Rose":   ((0.88, 0.62, 0.66), "Plaster", 3.0, 0.15, 0.0, None),
    "M_Plaster_Lemon":  ((0.95, 0.85, 0.50), "Plaster", 3.0, 0.15, 0.0, None),
    "M_Stone":          ((0.78, 0.74, 0.67), "Stone", 2.4, 0.1, 0.0, None),
    "M_StoneDark":      ((0.52, 0.50, 0.47), "Stone", 2.4, 0.1, 0.0, None),
    "M_Roof_Red":       ((0.74, 0.30, 0.19), "RoofTiles", 2.0, 0.25, 0.0, None),
    "M_Roof_Brown":     ((0.55, 0.31, 0.22), "RoofTiles", 2.0, 0.25, 0.0, None),
    "M_Roof_Slate":     ((0.34, 0.37, 0.43), "RoofTiles", 1.6, 0.35, 0.0, None),
    "M_Cobble":         ((0.66, 0.63, 0.58), "Cobble", 3.0, 0.2, 0.0, None),
    "M_Wood":           ((0.50, 0.34, 0.20), "Wood", 1.6, 0.2, 0.0, None),
    "M_WoodDark":       ((0.30, 0.20, 0.12), "Wood", 1.6, 0.2, 0.0, None),
    "M_Shutter_Green":  ((0.20, 0.44, 0.32), "Wood", 1.2, 0.3, 0.0, None),
    "M_Shutter_Blue":   ((0.22, 0.36, 0.58), "Wood", 1.2, 0.3, 0.0, None),
    "M_Shutter_Red":    ((0.62, 0.20, 0.17), "Wood", 1.2, 0.3, 0.0, None),
    "M_WindowFrame":    ((0.94, 0.92, 0.86), None, 1.0, 0.3, 0.0, None),
    # ablaküveg: a harangszó után kigyullad (Unity kapcsolja)
    "M_WindowGlass":    ((0.10, 0.13, 0.19), None, 1.0, 0.9, 0.0, None),
    "M_Grass":          ((0.40, 0.52, 0.25), "Grass", 6.0, 0.05, 0.0, None),
    "M_Dirt":           ((0.55, 0.45, 0.33), "Dirt", 4.0, 0.05, 0.0, None),
    "M_Copper":         ((0.36, 0.64, 0.54), "Copper", 3.0, 0.45, 0.25, None),
    "M_Gold":           ((0.98, 0.76, 0.32), None, 1.0, 0.75, 1.0, None),
    "M_Iron":           ((0.14, 0.14, 0.15), None, 1.0, 0.5, 0.8, None),
    "M_Bronze":         ((0.72, 0.50, 0.26), None, 1.0, 0.7, 1.0, None),
    "M_BeaconGlass":    ((0.30, 0.26, 0.20), None, 1.0, 0.9, 0.0, None),
    "M_LampGlass":      ((0.30, 0.28, 0.22), None, 1.0, 0.9, 0.0, None),
    "M_Coals":          ((0.25, 0.05, 0.02), None, 1.0, 0.2, 0.0, (1.0, 0.36, 0.08, 4.0)),
    "M_Water":          ((0.09, 0.22, 0.27), None, 1.0, 0.96, 0.0, None),
    "M_Hay":            ((0.88, 0.74, 0.38), "Grass", 2.0, 0.05, 0.0, None),
    "M_Cloth_Red":      ((0.72, 0.18, 0.15), None, 1.0, 0.1, 0.0, None),
    "M_Cloth_Blue":     ((0.20, 0.33, 0.62), None, 1.0, 0.1, 0.0, None),
    "M_Cloth_Yellow":   ((0.92, 0.74, 0.25), None, 1.0, 0.1, 0.0, None),
    "M_Cloth_White":    ((0.92, 0.90, 0.84), None, 1.0, 0.1, 0.0, None),
    "M_Leaves":         ((0.30, 0.47, 0.22), "Grass", 3.0, 0.1, 0.0, None),
    "M_LeavesDark":     ((0.17, 0.32, 0.20), "Grass", 3.0, 0.1, 0.0, None),
    "M_Bark":           ((0.33, 0.23, 0.16), "Wood", 1.5, 0.1, 0.0, None),
    "M_Mountain":       ((0.33, 0.39, 0.47), "Stone", 40.0, 0.05, 0.0, None),
    "M_Flowers":        ((0.88, 0.26, 0.36), None, 1.0, 0.2, 0.0, None),
    "M_FlowersYellow":  ((0.98, 0.82, 0.25), None, 1.0, 0.2, 0.0, None),
    "M_Shard":          ((0.55, 0.85, 1.00), None, 1.0, 0.9, 0.0, (0.45, 0.80, 1.0, 3.0)),
    "M_ClockFace":      ((0.95, 0.93, 0.85), None, 1.0, 0.4, 0.0, None),
    "M_Bread":          ((0.80, 0.55, 0.28), None, 1.0, 0.2, 0.0, None),
    "M_Invisible":      ((1.0, 0.0, 1.0), None, 1.0, 0.0, 0.0, None),
    # szereplő
    "M_Coat":           ((0.13, 0.17, 0.30), "Plaster", 1.0, 0.2, 0.0, None),
    "M_Scarf":          ((0.72, 0.16, 0.12), "Plaster", 1.0, 0.2, 0.0, None),
    "M_Skin":           ((0.86, 0.66, 0.52), None, 1.0, 0.3, 0.0, None),
    "M_Trousers":       ((0.32, 0.26, 0.19), "Plaster", 1.0, 0.2, 0.0, None),
    "M_Boots":          ((0.13, 0.09, 0.07), None, 1.0, 0.4, 0.0, None),
    "M_Belt":           ((0.36, 0.22, 0.10), None, 1.0, 0.4, 0.0, None),
    "M_PlayerLanternGlass": ((0.30, 0.26, 0.20), None, 1.0, 0.9, 0.0, None),
}


def tile_of(mat):
    return MATERIALS[mat][2]


def ensure_materials(tex_dir=None):
    """Blender-anyagok létrehozása (előnézethez; a Unity a JSON-ból dolgozik)."""
    for name, (col, tex, tile, smooth, metal, emis) in MATERIALS.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        m.diffuse_color = (*col, 1.0)
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
            bsdf.inputs["Roughness"].default_value = 1.0 - smooth
            bsdf.inputs["Metallic"].default_value = metal
            if emis:
                bsdf.inputs["Emission Color"].default_value = (*emis[:3], 1.0)
                bsdf.inputs["Emission Strength"].default_value = emis[3]
            if tex and tex_dir:
                path = f"{tex_dir}/T_{tex}.png"
                img = bpy.data.images.get(f"T_{tex}.png") or bpy.data.images.load(path, check_existing=True)
                nodes = m.node_tree.nodes
                it = nodes.new("ShaderNodeTexImage")
                it.image = img
                mul = nodes.new("ShaderNodeMix")
                mul.data_type = "RGBA"
                mul.blend_type = "MULTIPLY"
                mul.inputs["Factor"].default_value = 1.0
                mul.inputs[6].default_value = (*col, 1.0)
                m.node_tree.links.new(it.outputs["Color"], mul.inputs[7])
                m.node_tree.links.new(mul.outputs[2], bsdf.inputs["Base Color"])


def write_material_json(path):
    """Anyaglista a Unity-építőnek ({"items": [...]}, JsonUtility-kompatibilis)."""
    items = []
    for name, (col, tex, tile, smooth, metal, emis) in MATERIALS.items():
        items.append({
            "name": name, "color": list(col), "texture": tex or "", "smoothness": smooth,
            "metallic": metal, "emission": list(emis) if emis else [],
        })
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"items": items}, f, indent=1, ensure_ascii=False)


# ------------------------------------------------------------------ építő
class MeshBuilder:
    """Lapokat gyűjt (anyaggal), majd egyetlen mesh-objektumot készít.

    Minden lap saját csúcsokat kap → éles élek (low-poly stílus), kivéve a
    `smooth=True` lapokat. Opcionális transzformáció (self.m) a helyi kerethez.
    """

    def __init__(self):
        self.verts = []
        self.faces = []
        self.mats = []
        self.smooth = []
        self.m = Matrix.Identity(4)

    # -- alap
    def face(self, pts, mat, smooth=False):
        base = len(self.verts)
        for p in pts:
            self.verts.append(self.m @ Vector(p))
        self.faces.append(tuple(range(base, base + len(pts))))
        self.mats.append(mat)
        self.smooth.append(smooth)

    def hexa(self, c, mat, skip=()):
        """8 sarokpontú test: c = [p000,p100,p110,p010,p001,p101,p111,p011]."""
        c = [Vector(p) for p in c]
        center = sum(c, Vector()) / 8
        quads = {
            "bottom": (0, 3, 2, 1), "top": (4, 5, 6, 7),
            "front": (0, 1, 5, 4), "back": (2, 3, 7, 6),
            "left": (3, 0, 4, 7), "right": (1, 2, 6, 5),
        }
        for key, q in quads.items():
            if key in skip:
                continue
            pts = [c[i] for i in q]
            n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if n.length < 1e-9:
                n = (pts[2] - pts[0]).cross(pts[3] - pts[0])
            fc = sum(pts, Vector()) / 4
            if n.dot(fc - center) < 0:
                pts = pts[::-1]
            self.face(pts, mat)

    def box(self, x0, y0, z0, x1, y1, z1, mat, skip=()):
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        self.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat, skip)

    def cbox(self, cx, cy, cz, sx, sy, sz, mat, skip=()):
        """Középpont + méret; cz az alj magassága."""
        self.box(cx - sx / 2, cy - sy / 2, cz, cx + sx / 2, cy + sy / 2, cz + sz, mat, skip)

    def prism(self, tri, axis_from, axis_to, mat):
        """Háromszög-hasáb: tri = 3 db (a,b) pont egy síkban, kihúzva.

        tri pontjai függvényekkel: axis_from(a,b) és axis_to(a,b) adja a két
        véglap 3D pontját.
        """
        A = [Vector(axis_from(*p)) for p in tri]
        B = [Vector(axis_to(*p)) for p in tri]
        center = (sum(A, Vector()) + sum(B, Vector())) / 6
        faces = [A, B[::-1]]
        for i in range(3):
            j = (i + 1) % 3
            faces.append([A[i], A[j], B[j], B[i]])
        for pts in faces:
            n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            fc = sum(pts, Vector()) / len(pts)
            if n.dot(fc - center) < 0:
                pts = pts[::-1]
            self.face(pts, mat)

    def cylinder(self, cx, cy, z0, r, h, mat, segs=8, r_top=None, cap=True, smooth=False):
        r_top = r if r_top is None else r_top
        ring0 = [(cx + r * math.cos(2 * math.pi * i / segs), cy + r * math.sin(2 * math.pi * i / segs), z0) for i in range(segs)]
        ring1 = [(cx + r_top * math.cos(2 * math.pi * i / segs), cy + r_top * math.sin(2 * math.pi * i / segs), z0 + h) for i in range(segs)]
        for i in range(segs):
            j = (i + 1) % segs
            self.face([ring0[i], ring0[j], ring1[j], ring1[i]], mat, smooth)
        if cap:
            self.face(ring1, mat)
            if r_top > 0:
                pass
            self.face(ring0[::-1], mat)

    def lathe(self, profile, cx, cy, mat, segs=16, smooth=True):
        """Forgástest: profile = [(r, z), …] alulról felfelé."""
        rings = []
        for r, z in profile:
            rings.append([(cx + r * math.cos(2 * math.pi * i / segs), cy + r * math.sin(2 * math.pi * i / segs), z) for i in range(segs)])
        for k in range(len(rings) - 1):
            a, b = rings[k], rings[k + 1]
            for i in range(segs):
                j = (i + 1) % segs
                if profile[k + 1][0] < 1e-4:
                    self.face([a[i], a[j], b[i]], mat, smooth)
                elif profile[k][0] < 1e-4:
                    self.face([a[i], b[j], b[i]], mat, smooth)
                else:
                    self.face([a[i], a[j], b[j], b[i]], mat, smooth)

    def icosphere_ish(self, cx, cy, cz, r, mat, sx=1.0, sy=1.0, sz=1.0, segs=7, rings=4, seed=0):
        """Szabálytalan, alacsony poligonszámú gömb (lombkorona, kő)."""
        import random
        rnd = random.Random(seed)
        pts = []
        for k in range(rings + 1):
            phi = math.pi * k / rings
            row = []
            for i in range(segs):
                th = 2 * math.pi * (i + 0.5 * (k % 2)) / segs
                jit = 1.0 + (rnd.random() - 0.5) * 0.25 if 0 < k < rings else 1.0
                row.append((cx + r * sx * jit * math.sin(phi) * math.cos(th),
                            cy + r * sy * jit * math.sin(phi) * math.sin(th),
                            cz + r * sz * math.cos(phi)))
            pts.append(row)
        for k in range(rings):
            for i in range(segs):
                j = (i + 1) % segs
                a, b, c, d = pts[k][i], pts[k][j], pts[k + 1][j], pts[k + 1][i]
                if k == 0:
                    self.face([a, d, c], mat)
                elif k == rings - 1:
                    self.face([a, d, b], mat)
                else:
                    self.face([a, d, c, b], mat)

    # -- falak helyi keretben
    def frame_box(self, F, u0, u1, v0, v1, w0, w1, mat, skip=()):
        """Doboz egy fal saját keretében: F=(origó, u-irány, kifelé-normális).
        u a fal mentén, v felfelé (z), w kifelé."""
        o, U, N = F
        Z = Vector((0, 0, 1))
        def P(u, v, w):
            return tuple(o + U * u + Z * v + N * w)
        self.hexa([P(u0, v0, w0), P(u1, v0, w0), P(u1, v0, w1), P(u0, v0, w1),
                   P(u0, v1, w0), P(u1, v1, w0), P(u1, v1, w1), P(u0, v1, w1)], mat, skip)

    def wall_openings(self, F, u0, u1, v0, v1, t, openings, mat):
        """Fal nyílásokkal: openings = [(ou0, ou1, ov0, ov1), …], u szerint nem
        átfedők. A fal w ∈ [-t, 0] (belső oldal a negatív)."""
        cur = u0
        for (a, b, c, d) in sorted(openings):
            if a > cur:
                self.frame_box(F, cur, a, v0, v1, -t, 0, mat)
            if c > v0:
                self.frame_box(F, a, b, v0, c, -t, 0, mat)
            if d < v1:
                self.frame_box(F, a, b, d, v1, -t, 0, mat)
            cur = b
        if cur < u1:
            self.frame_box(F, cur, u1, v0, v1, -t, 0, mat)

    # -- kész objektum
    def build(self, name, parent=None, collection=None):
        if not self.faces:
            return None
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        mat_names = sorted(set(self.mats))
        for mn in mat_names:
            mesh.materials.append(bpy.data.materials.get(mn))
        idx = {mn: i for i, mn in enumerate(mat_names)}
        uv = mesh.uv_layers.new(name="UVMap")
        Z = Vector((0, 0, 1))
        X = Vector((1, 0, 0))
        for poly, mn, sm in zip(mesh.polygons, self.mats, self.smooth):
            poly.material_index = idx[mn]
            poly.use_smooth = sm
            n = poly.normal
            tile = tile_of(mn)
            if abs(n.z) > 0.985:
                t, b = X, Vector((0, 1, 0))
            else:
                t = Z.cross(n).normalized()
                b = n.cross(t).normalized()
            for li in poly.loop_indices:
                p = mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv = (p.dot(t) / tile, p.dot(b) / tile)
        mesh.validate()
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        (collection or bpy.context.scene.collection).objects.link(obj)
        if parent:
            obj.parent = parent
        return obj


def empty(name, loc, parent=None, collection=None, size=0.5, rot_z=0.0):
    o = bpy.data.objects.new(name, None)
    o.empty_display_size = size
    o.empty_display_type = "PLAIN_AXES"
    o.location = loc
    o.rotation_euler = (0, 0, rot_z)
    (collection or bpy.context.scene.collection).objects.link(o)
    if parent:
        o.parent = parent
    return o


def new_collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


def export_fbx(path, objects=None):
    if objects is not None:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objects:
            o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=objects is not None,
        object_types={"EMPTY", "MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y",
        bake_space_transform=False,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
        add_leaf_bones=False,
        bake_anim=False,
        path_mode="STRIP",
        embed_textures=False,
        use_custom_props=False,
    )
