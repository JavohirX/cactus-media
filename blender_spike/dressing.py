"""Set dressing for shot C: hills, clouds, trees, bushes, rocks, grass tufts and flowers.

Placement is the EXACT layout of not_yet/film.pov: dump_layout.pov replays film.pov's seeded loops and writes layout.csv
(POV-Ray's rand() cannot be reproduced in Python). Geometry, palette and sway formulas follow film.pov lines 213-376.

build(api) is called once by scene.py (api = the toon helpers of scene.py), update(dress, chans) once per frame.
Blender is right-handed z-up, POV-Ray left-handed y-up: every POV point goes through api.P (x, y, z) -> (x, z, y), and a POV
rotation by theta about x / y / z is a Blender rotation by -theta about x / z / y (see the derivation at the top of scene.py).
"""
import csv
import math
import os

import bmesh
import bpy
import mathutils
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))

# film.pov palette (the dressing colours), linear like Lin() in film.pov
def _palette(lin):
    return dict(
        bark=(lin((0.62, 0.44, 0.30)), lin((0.34, 0.22, 0.27)), lin((0.18, 0.10, 0.10))),
        leaf=(lin((0.42, 0.72, 0.26)), lin((0.13, 0.37, 0.32)), lin((0.07, 0.20, 0.16))),
        bush=(lin((0.46, 0.74, 0.30)), lin((0.16, 0.40, 0.34)), lin((0.07, 0.20, 0.16))),
        rock=(lin((0.80, 0.78, 0.82)), lin((0.48, 0.46, 0.60)), lin((0.25, 0.22, 0.32))),
        tuft=(lin((0.50, 0.76, 0.28)), lin((0.18, 0.44, 0.34)), lin((0.07, 0.20, 0.16))),
        stem=(lin((0.50, 0.78, 0.30)), lin((0.20, 0.45, 0.32)), lin((0.07, 0.20, 0.16))),
        gold=(lin((1.00, 0.86, 0.38)), lin((0.95, 0.55, 0.26))),
        cloud=(lin((1.0, 0.97, 0.92)), lin((0.74, 0.76, 0.92)), lin((0.62, 0.64, 0.82))),
        petals=[
            (lin((1.00, 0.98, 0.94)), lin((0.74, 0.72, 0.88))),
            (lin((1.00, 0.86, 0.32)), lin((0.86, 0.52, 0.30))),
            (lin((1.00, 0.62, 0.72)), lin((0.74, 0.34, 0.56))),
            (lin((0.74, 0.64, 1.00)), lin((0.48, 0.38, 0.78))),
        ],
    )


# POV outline fractions F (film.pov): ink band = F * local radius at grazing view angles
F_TREE = 0.16
F_LEAF = 0.022
F_BUSH = 0.05
F_ROCK = 0.06
F_TUFT = 0.22
F_STEM = 0.30
F_PETAL = 0.15
F_GOLD = 0.15
F_HILL = 0.006
F_CLOUD = 0.012

# (centre, radius) of the five cloud spheres, film.pov Cloud()
CLOUD_SPHERES = [((-1.6, 0.0, 0.0), 1.2), ((-0.4, 0.7, 0.0), 1.6), ((1.0, 0.45, 0.2), 1.35), ((2.2, 0.0, 0.0), 1.0), ((0.3, -0.2, -0.4), 1.2)]
CLOUDS = [((-38, 22, 120), 3.6), ((10, 26, 150), 4.6), ((48, 19, 110), 3.2), ((-12, 15, 95), 2.4), ((70, 30, 170), 5.0)]
# film.pov Hill(P, Sc, Lit, Shd)
HILLS = [
    ((-60, -18, 230), (90, 60, 40), (0.56, 0.66, 0.80), (0.40, 0.45, 0.66)),
    ((70, -25, 260), (110, 70, 40), (0.58, 0.66, 0.82), (0.42, 0.46, 0.68)),
    ((10, -20, 170), (80, 38, 30), (0.52, 0.68, 0.70), (0.34, 0.46, 0.58)),
    ((-32, -6, 58), (34, 11, 16), (0.50, 0.76, 0.36), (0.25, 0.48, 0.42)),
    ((26, -7, 46), (30, 10.5, 14), (0.54, 0.78, 0.34), (0.26, 0.50, 0.40)),
    ((2, -9, 80), (44, 13, 18), (0.52, 0.76, 0.42), (0.28, 0.50, 0.46)),
]
# film.pov Rock(P, Sc, Ry)
ROCKS = [((-3.4, 0, 1.4), (0.34, 0.22, 0.26), 20), ((-3.0, 0, 1.7), (0.16, 0.10, 0.14), 50),
         ((2.9, 0, 1.9), (0.28, 0.17, 0.22), -15), ((-6.8, 0, -1.9), (0.26, 0.16, 0.20), 70)]


TREES_A = {2, 3, 4}   # shots 1-8 only
TREES_B = {8, 9}      # shots 9-10 only
BUSHES_A = {2, 3}     # shots 1-8 only


def load_layout(path=None):
    path = path or os.path.join(HERE, "layout.csv")
    lay = dict(trees={}, leaves={}, bushes={}, bspheres={}, tufts=[], flowers=[], htufts=[], hflowers=[])
    with open(path, newline="") as fh:
        for row in csv.reader(fh):
            k = row[0]
            v = row[1:]
            if k == "TREE":
                lay["trees"][int(v[0])] = tuple(float(x) for x in v[1:])  # Px, Pz, H, Sz, Sd
            elif k == "LEAF":
                lay["leaves"].setdefault(int(v[0]), []).append(tuple(float(x) for x in v[1:]))  # x, y, z, r
            elif k == "BUSH":
                lay["bushes"][int(v[0])] = tuple(float(x) for x in v[1:])  # Px, Pz, Sz
            elif k == "BSPH":
                lay["bspheres"].setdefault(int(v[0]), []).append(tuple(float(x) for x in v[1:]))
            elif k == "TUFT":
                lay["tufts"].append(tuple(float(x) for x in v))  # X, Z, S, Ry, Ph
            elif k == "HTUFT":  # hero tufts: only in shot 3 (shot C)
                lay["htufts"].append(tuple(float(x) for x in v))
            elif k == "HFLOWER":
                lay["hflowers"].append((float(v[0]), float(v[1]), float(v[2]), int(v[3]), float(v[4])))
            elif k == "FLOWER":
                lay["flowers"].append((float(v[0]), float(v[1]), float(v[2]), int(v[3]), float(v[4])))  # X, Z, S, Ci, Ph
    return lay


def _link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _cone(bm, P, p0, r0, p1, r1, segs):
    """Cone/cylinder from POV point p0 (radius r0) to p1 (radius r1), added to bm in Blender coordinates."""
    a, b = P(p0), P(p1)
    d = b - a
    length = d.length
    m = Matrix.Translation((a + b) * 0.5) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    # No end caps: with smooth shading a cap drags the ring normals toward its own (downward) normal, which trips the aoi ink rule and
    # makes the whole base of a blade/stem dark. Ends are hidden anyway (base in the ground, top inside the flower head / a point).
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=segs, radius1=r0, radius2=max(r1, 0.002), depth=length, matrix=m)


def _ellipsoid(bm, centre_bl, radii_bl, rot=None, u=16, v=8):
    m = Matrix.Translation(centre_bl)
    if rot is not None:
        m = m @ rot.to_4x4()
    m = m @ Matrix.Diagonal((radii_bl[0], radii_bl[1], radii_bl[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0, matrix=m)


def _mesh(name, bm, smooth=True):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    return me


# ---------------------------------------------------------------------------------------------------------------------
# Fields: many copies of one small mesh merged into ONE object (one draw call instead of hundreds of objects, which made
# EEVEE spend 1+ s per frame). Each copy sways about its own base by vertex animation (numpy), with film.pov's formulas.
# ---------------------------------------------------------------------------------------------------------------------
def _make_field(name, bm, inst, y0):
    """bm: base mesh in Blender coordinates (relative to the plant base). inst: list of (X, Z, S, Ry, Ph) in POV coordinates."""
    # BMVert.index is STALE for vertices created by bmesh operators (until index_update()), so map the vertices explicitly.
    idx = {v: i for i, v in enumerate(bm.verts)}
    base = np.array([tuple(v.co) for v in bm.verts], dtype=np.float32)
    faces = [[idx[v] for v in f.verts] for f in bm.faces]
    midx = [f.material_index for f in bm.faces]
    bm.free()
    n, t = len(base), len(inst)
    all_faces = [[i + k * n for i in f] for k in range(t) for f in faces]
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.zeros((n * t, 3), dtype=np.float32).tolist(), [], all_faces)
    me.polygons.foreach_set('material_index', midx * t)
    me.polygons.foreach_set('use_smooth', [True] * len(all_faces))
    obj = _link(bpy.data.objects.new(name, me))
    arr = np.array(inst, dtype=np.float32).reshape(t, 5)
    return dict(obj=obj, mesh=me, base=base, X=arr[:, 0], Z=arr[:, 1], S=arr[:, 2], Ry=arr[:, 3], Ph=arr[:, 4], y0=y0)


def _pose_field(f, sway_deg):
    """Per copy: rotate about Blender Y by -sway (POV rotate z*sway), then about Blender Z by -Ry (POV rotate y*Ry), scale, translate."""
    b = f['base']
    bx, by, bz = b[:, 0][None, :], b[:, 1][None, :], b[:, 2][None, :]
    a = np.radians(-sway_deg).astype(np.float32)[:, None]
    ca, sa = np.cos(a), np.sin(a)
    x1 = bx * ca + bz * sa
    z1 = -bx * sa + bz * ca
    phi = np.radians(-f['Ry']).astype(np.float32)[:, None]
    cp, sp = np.cos(phi), np.sin(phi)
    x2 = x1 * cp - by * sp
    y2 = x1 * sp + by * cp
    sc = f['S'][:, None]
    co = np.stack([x2 * sc + f['X'][:, None], y2 * sc + f['Z'][:, None], z1 * sc + f['y0']], axis=-1)
    f['mesh'].vertices.foreach_set('co', co.astype(np.float32).ravel())
    f['mesh'].update()


def build(api):
    """Create everything once. Returns the dict update() needs."""
    P, lin = api.P, api.lin
    pal = _palette(lin)
    lay = load_layout()
    dress = dict(tufts=None, flowers=[], trees=[], clouds=[], var_a=[], var_b=[], hero=[])

    def toon(name, trio, ink_w, var=0.0, var_scale=(1.0, 1.0, 1.0)):
        lit, shd, ink = trio
        return api.make_toon(name, lit, shd, ink, ink_f=ink_w, var=var, var_scale=var_scale, haze=True)

    # ---------------- hills (far, no outline, no shadow) ----------------
    for i, (pos, sc, lit, shd) in enumerate(HILLS):
        o = api.create_uv_sphere(f"hill_{i}", radii=(sc[0], sc[2], sc[1]), segments=48, ring_count=24, lumpy=0.06)
        o.location = P(pos)
        mat = api.make_toon(f"hill_mat_{i}", lin(lit), lin(shd), tuple(c * 0.55 for c in lin(shd)), ink_f=F_HILL, var=0.22, var_scale=(6, 3, 6), haze=True)
        o.data.materials.append(mat)
        o.visible_shadow = False

    # ---------------- clouds (drift with CT, no shadow) ----------------
    cmat = toon("cloud_mat", pal["cloud"], F_CLOUD, var=0.06, var_scale=(2, 2, 2))
    for i, (pos, sc) in enumerate(CLOUDS):
        root = _link(bpy.data.objects.new(f"cloud_{i}", None))
        root.scale = (sc, sc, sc)
        for j, (c, r) in enumerate(CLOUD_SPHERES):
            s = api.create_uv_sphere(f"cloud_{i}_{j}", radius=r, segments=32, ring_count=16, lumpy=0.05)
            s.parent = root
            s.location = P(c)
            s.data.materials.append(cmat)
            s.visible_shadow = False
        dress["clouds"].append((root, pos))

    # ---------------- trees ----------------
    bark = toon("tree_bark_mat", pal["bark"], F_TREE, var=0.2, var_scale=(0.4, 0.4, 0.4))
    leaf = toon("tree_leaf_mat", pal["leaf"], F_LEAF, var=0.2, var_scale=(0.6, 0.6, 0.6))
    for tid, (px, pz, h, sz, sd) in sorted(lay["trees"].items()):
        root = _link(bpy.data.objects.new(f"tree_{tid}", None))
        root.location = P((px, 0.0, pz))
        bm = bmesh.new()
        _cone(bm, P, (0, -0.3, 0), 0.20 * sz, (0.08 * sz, h, 0), 0.11 * sz, 12)
        trunk = _link(bpy.data.objects.new(f"tree_{tid}_trunk", _mesh(f"tree_{tid}_trunk", bm)))
        trunk.parent = root
        api.assign_toon(trunk, bark)
        parts = [trunk]
        for k, (x, y, z, r) in enumerate(lay["leaves"][tid]):
            s = api.create_uv_sphere(f"tree_{tid}_leaf_{k}", radius=r, segments=64, ring_count=32, lumpy=0.04)
            s.parent = root
            s.location = P((x, y, z))
            api.assign_toon(s, leaf)
            parts.append(s)
        dress["trees"].append((root, sd))
        if tid in TREES_A:
            dress["var_a"].extend(parts)
        elif tid in TREES_B:
            dress["var_b"].extend(parts)

    # ---------------- bushes ----------------
    bush = toon("bush_mat", pal["bush"], F_BUSH, var=0.2, var_scale=(0.4, 0.4, 0.4))
    for bid, (px, pz, sz) in sorted(lay["bushes"].items()):
        root = _link(bpy.data.objects.new(f"bush_{bid}", None))
        root.location = P((px, 0.0, pz))
        for k, (x, y, z, r) in enumerate(lay["bspheres"][bid]):
            s = api.create_uv_sphere(f"bush_{bid}_{k}", radius=r, segments=64, ring_count=32, lumpy=0.05)
            s.parent = root
            s.location = P((x, y, z))
            api.assign_toon(s, bush)
            if bid in BUSHES_A:
                dress["var_a"].append(s)

    # ---------------- rocks ----------------
    rmat = toon("rock_mat", pal["rock"], F_ROCK)
    for i, (pos, sc, ry) in enumerate(ROCKS):
        o = api.create_uv_sphere(f"rock_{i}", radii=(sc[0], sc[2], sc[1]), segments=64, ring_count=32, lumpy=0.08)
        o.location = P(pos)
        o.rotation_euler = (0.0, 0.0, math.radians(-ry))
        api.assign_toon(o, rmat)

    skip = os.environ.get('DRESS_SKIP', '')

    # ---------------- grass tufts: three blades each, ALL tufts merged into one object ----------------
    if 'tufts' not in skip:
        bm = bmesh.new()
        for p0, r0, p1 in (((-0.05, 0, 0), 0.045, (-0.13, 0.24, 0)), ((0.0, 0, 0), 0.050, (0.01, 0.33, 0)), ((0.05, 0, 0), 0.045, (0.14, 0.22, 0))):
            _cone(bm, P, p0, r0, p1, 0.0, 12)
        field = _make_field("tufts", bm, [(x, z, s, ry, ph) for (x, z, s, ry, ph) in lay["tufts"]], -0.01)
        tmat = toon("tuft_mat", pal["tuft"], F_TUFT, var=0.15, var_scale=(0.3, 0.3, 0.3))
        api.assign_toon(field['obj'], tmat)
        dress["tufts"] = field
        if lay["htufts"]:
            bmh = bmesh.new()
            for p0, r0, p1 in (((-0.05, 0, 0), 0.045, (-0.13, 0.24, 0)), ((0.0, 0, 0), 0.050, (0.01, 0.33, 0)), ((0.05, 0, 0), 0.045, (0.14, 0.22, 0))):
                _cone(bmh, P, p0, r0, p1, 0.0, 12)
            hf = _make_field("tufts_hero", bmh, [(x, z, s, ry, ph) for (x, z, s, ry, ph) in lay["htufts"]], -0.01)
            api.assign_toon(hf['obj'], tmat)
            dress["hero"].append(('tuft', hf))

    # ---------------- flowers: one merged object per petal colour, 3 toon slots + 3 ink slots ----------------
    if 'flowers' not in skip:
        by_colour = {ci: [] for ci in range(4)}
        for (x, z, s, ci, ph) in lay["flowers"]:
            by_colour[ci].append((x, z, s, 0.0, ph))
        def flower_bm():
            bm = bmesh.new()
            seen = set()

            def tag(slot):
                # bmesh does NOT iterate faces in creation order (operators free temporary faces and later faces reuse the slots),
                # so label every primitive's faces right after creating it.
                for f in bm.faces:
                    if f not in seen:
                        f.material_index = slot
                        seen.add(f)

            _cone(bm, P, (0, 0, 0), 0.016, (0, 0.32, 0), 0.016, 12)
            tag(0)
            head = Matrix.Translation((0, 0, 0.33)) @ Matrix.Rotation(math.radians(15.0), 4, 'X')  # POV rotate x*-15, translate y*0.33
            for k in range(5):
                a_ = math.radians(k * 72.0)
                _ellipsoid(bm, (head @ Vector((0.065 * math.cos(a_), 0.0, 0.065 * math.sin(a_)))), (0.05, 0.0225, 0.05), rot=head.to_3x3())
            tag(1)
            _ellipsoid(bm, head @ Vector((0.0, -0.02, 0.0)), (0.04, 0.028, 0.04), rot=head.to_3x3())
            tag(2)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            return bm

        def add_materials(field, ci, pl, ps):
            me = field['mesh']
            for nm, lit, shd, ink, f in (("stem", pal["stem"][0], pal["stem"][1], pal["stem"][2], F_STEM),
                                         ("petal", pl, ps, tuple(c * 0.4 for c in ps), F_PETAL),
                                         ("gold", pal["gold"][0], pal["gold"][1], tuple(c * 0.4 for c in ps), F_GOLD)):
                me.materials.append(api.make_toon(f"flower_{nm}_{ci}", lit, shd, ink, ink_f=f, haze=True))

        for ci, (pl, ps) in enumerate(pal["petals"]):
            if by_colour[ci]:
                field = _make_field(f"flowers_{ci}", flower_bm(), by_colour[ci], 0.0)
                add_materials(field, ci, pl, ps)
                dress["flowers"].append(field)
            hero = [(x, z, s, 0.0, ph) for (x, z, s, c2, ph) in lay["hflowers"] if c2 == ci]
            if hero:
                hf = _make_field(f"flowers_hero_{ci}", flower_bm(), hero, 0.0)
                add_materials(hf, ci, pl, ps)
                dress["hero"].append(('flower', hf))
    return dress


def update(dress, chans):
    """Wind sway (film.pov formulas on CT) and cloud drift, per frame."""
    ct = chans.get('ctime', 0.0)
    cloudx = chans.get('cloudx', 0.0)
    rad = math.radians
    shot = int(round(chans.get('shot', 1)))
    late = shot in (9, 10)                      # film.pov: A_SHOT = 9 | A_SHOT = 10 open the vista (other trees, two bushes fewer)
    for o in dress["var_a"]:
        o.hide_render = late
    for o in dress["var_b"]:
        o.hide_render = not late
    for kind, hf in dress["hero"]:              # film.pov line 370: hero tufts / flower only while A_SHOT = 3
        hf['obj'].hide_render = shot != 3
        if shot == 3:
            _pose_field(hf, (5.0 * np.sin(ct * 2.1 + hf['X'] * 0.6 + hf['Ph']) + 3.0) if kind == 'tuft' else 6.0 * np.sin(ct * 1.8 + hf['X'] * 0.5 + hf['Ph']))
    f = dress["tufts"]
    if f is not None:
        _pose_field(f, 5.0 * np.sin(ct * 2.1 + f['X'] * 0.6 + f['Ph']) + 3.0)   # POV: rotate z*(5 sin(CT*2.1 + X*0.6 + Ph) + 3)
    for f in dress["flowers"]:
        _pose_field(f, 6.0 * np.sin(ct * 1.8 + f['X'] * 0.5 + f['Ph']))          # POV: rotate z*6 sin(CT*1.8 + X*0.5 + Ph)
    for root, sd in dress["trees"]:
        root.rotation_euler = (0.0, -rad(0.8 * math.sin(ct * 0.9 + sd)), 0.0)
    for root, pos in dress["clouds"]:
        d = ct * 0.08 + cloudx
        root.location = (pos[0] + d, pos[2], pos[1])  # POV translate P + x*d  ->  Blender (x, z, y)
