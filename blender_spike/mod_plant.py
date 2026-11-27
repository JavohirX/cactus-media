"""The plant of film.pov (lines 418-492): stem, leaves, bud / flower head with petals, and the pollen motes.

Plugin module for scene.py:  build(api) -> state  (once, after Bloop and the set dressing exist),  update(state, chans)  (once per frame).
The plant grows at SeedP = <1.5, 0, 0.8>; its channels are A_PLANT (height PH), A_LEAF, A_BUD, A_POPEN, A_GLOW (+ CT, M for the motes).

Blender is right-handed z-up, POV-Ray left-handed y-up: every POV point goes through api.P (x, y, z) -> (x, z, y); a POV rotation by
theta about x / y / z is a Blender rotation by -theta about x / z / y (see the derivation at the top of scene.py).

Everything is style-agnostic: materials only through api.make_toon / api.make_flat_mat (a STYLE switch re-skins them).
Per frame only transforms, vertex positions (numpy + foreach_set), hide_render and the glow material choice change.
"""
import math

import bpy
import mathutils
import numpy as np

# ---- film.pov constants ---------------------------------------------------------------------------------------------------
SEED_P = (1.5, 0.0, 0.8)        # SeedP; the plant base PB
N_LEAF_MAX = 5                  # NLeaf = min(5, 2 + floor(max(0, PH - 1.2) / 1.2))
N_PETAL = 9                     # #for (i, 0, 8)
F_STEM = 0.24                   # Toon(StemLit, StemShd, LeafInk, 0.24, 1, 0)
F_LEAF = 0.12                   # Toon(LeafLit, LeafShd, LeafInk, 0.12, 1, 0)
F_PETAL = 0.07                  # Toon(PetalLit, PetalShd, PetalInk, 0.07, 1, 0.6)
F_GOLD = 0.05                   # Toon(GoldLit*(1 + 1.4 G), GoldShd*(1 + 1.2 G), PetalInk, 0.05, 1, 1)
GLOW_LEVELS = 20                # the flower centre colour follows A_GLOW in steps of 1/20 (one pre-built toon material per step)

# pollen motes: film.pov seeds POV's own generator (seed(7)), which Python cannot reproduce, so these numbers were dumped by POV-Ray itself
# (work/plant/dump_motes.pov replays the loop verbatim; two dumps with different PH / FSc confirmed the rand() order).
# Per mote: Ph, dx, dyr, dz, r with  Bp = SeedP + <dx, PH*0.75 + dyr*FSc, dz>  and the sphere radius r.
MOTES = [
    (0.953933, 0.309306, -0.466296, -1.116319, 0.020872),
    (0.382976, -0.050318, 0.803433, 0.782870, 0.021545),
    (0.086509, -0.566774, 0.560244, -0.067982, 0.023881),
    (0.559032, -0.745161, -0.199475, 1.094850, 0.022128),
    (0.173368, -0.176648, 0.827357, 0.895670, 0.017885),
    (0.483968, 1.040192, 0.555777, 0.086892, 0.018221),
    (0.294985, 0.983165, -0.678799, 0.936861, 0.018643),
    (0.249077, 1.317630, 1.128008, -0.481793, 0.017273),
    (0.793219, -0.776304, -0.230518, -0.134970, 0.012923),
    (0.410515, -0.891740, 0.341596, -0.682267, 0.019573),
    (0.406329, -0.315812, 0.060828, 0.185022, 0.015791),
    (0.123120, 1.096991, -0.177278, -0.289324, 0.012708),
    (0.219445, -0.640959, -0.424927, 0.458063, 0.022094),
    (0.418120, -0.257811, 0.641461, 1.072830, 0.020477),
    (0.046569, -0.926553, -0.755466, -0.507194, 0.019486),
    (0.156317, -0.856027, -0.531304, -0.899351, 0.013800),
    (0.876804, 1.345085, 0.871423, 0.539186, 0.017361),
    (0.787026, -0.231931, -0.536613, 1.049919, 0.013444),
    (0.838779, -0.770235, 1.165985, -0.880419, 0.012227),
    (0.540062, -0.006373, -0.665675, -0.508061, 0.018891),
    (0.825741, -0.149903, -0.731193, 0.149694, 0.016131),
    (0.386119, -1.021968, -0.204168, 0.613494, 0.020238),
    (0.041928, 0.823066, 0.303911, 0.325836, 0.019477),
    (0.832312, -0.315548, 0.584158, -0.904524, 0.020366),
    (0.341183, -0.090221, 0.901856, 0.335735, 0.015698),
    (0.687024, -0.126271, 0.945472, 1.194858, 0.012468),
    (0.893843, -1.016255, -0.241002, -0.963295, 0.017566),
    (0.144054, 0.996222, 0.672336, -0.024165, 0.017212),
    (0.500121, 0.527686, 0.285401, -0.111988, 0.016100),
    (0.212778, -0.593704, 0.978479, 1.038258, 0.023949),
    (0.330139, 0.198191, -0.635394, 0.573460, 0.019896),
    (0.471273, 0.537404, -0.613591, 0.125115, 0.019392),
    (0.074866, 1.017436, -0.671495, 1.055696, 0.017960),
    (0.655443, -0.205945, -0.015924, 1.005629, 0.016656),
    (0.001002, 0.936748, -0.434934, -0.384523, 0.019553),
]


# ---- small mesh helpers ---------------------------------------------------------------------------------------------------
def _link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _orient_outward(verts, faces, centre):
    """Flip every face whose normal points toward `centre` (all bodies built here are convex)."""
    out = []
    c0 = np.asarray(centre, dtype=np.float64)
    for f in faces:
        p = np.array([verts[i] for i in f], dtype=np.float64)
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if float(np.dot(n, p.mean(axis=0) - c0)) < 0.0:
            f = tuple(reversed(f))
        out.append(tuple(f))
    return out


def _smooth_mesh(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(float(c) for c in v) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    me.update()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    return me


def _uv_sphere_arrays(u, v):
    """Unit UV sphere: (n, 3) vertices and outward-wound faces (u segments, v rings)."""
    verts = [(0.0, 0.0, 1.0)]
    for j in range(1, v):
        phi = math.pi * j / v
        for k in range(u):
            th = 2.0 * math.pi * k / u
            verts.append((math.sin(phi) * math.cos(th), math.sin(phi) * math.sin(th), math.cos(phi)))
    verts.append((0.0, 0.0, -1.0))
    faces = []
    for k in range(u):
        faces.append((0, 1 + k, 1 + (k + 1) % u))
    for j in range(1, v - 1):
        r0, r1 = 1 + (j - 1) * u, 1 + j * u
        for k in range(u):
            faces.append((r0 + k, r0 + (k + 1) % u, r1 + (k + 1) % u, r1 + k))
    last = len(verts) - 1
    for k in range(u):
        faces.append((last, last - u + (k + 1) % u, last - u + k))
    return np.array(verts, dtype=np.float64), _orient_outward(verts, faces, (0.0, 0.0, 0.0))


def _leaf_mesh(name, sides=32, rings=8):
    """film.pov leaf: intersection { sphere <0,0,-0.6> 0.75; sphere <0,0,0.6> 0.75; scale <0.5, 0.07, 1>; translate x*0.22 }.
    Two spherical caps meeting in a sharp rim (rim vertices are NOT shared, so the crease keeps its own normals). The squash is baked
    into the vertices and the POV axes are mapped to Blender's (x, z, y): the blade is thin along POV y (Blender z)."""
    r, c = 0.75, 0.6
    phimax = math.asin(math.sqrt(r * r - c * c) / r)

    def pt(phi, th, s):
        x = r * math.sin(phi) * math.cos(th)
        y = r * math.sin(phi) * math.sin(th)
        z = s * (-c + r * math.cos(phi))
        return (0.5 * x + 0.22, z, 0.07 * y)      # POV (x, y, z) after scale <0.5, 0.07, 1> + translate x*0.22 -> Blender (x, z, y)

    verts, faces = [], []
    for s in (1.0, -1.0):
        base = len(verts)
        verts.append(pt(0.0, 0.0, s))
        for j in range(1, rings + 1):
            for k in range(sides):
                verts.append(pt(phimax * j / rings, 2.0 * math.pi * k / sides, s))
        for k in range(sides):
            faces.append((base, base + 1 + k, base + 1 + (k + 1) % sides))
        for j in range(1, rings):
            r0, r1 = base + 1 + (j - 1) * sides, base + 1 + j * sides
            for k in range(sides):
                faces.append((r0 + k, r0 + (k + 1) % sides, r1 + (k + 1) % sides, r1 + k))
    faces = _orient_outward(verts, faces, (0.22, 0.0, 0.0))
    return _smooth_mesh(name, verts, faces)


# ---- Catmull-Rom (POV sphere_sweep cubic_spline) ----------------------------------------------------------------------------
def _cr(pts, u, deriv=False):
    """Uniform Catmull-Rom through pts (m, k) at parameters u in [0, m-1] (end points reflected, like scene._catmull_rom).
    POV's cubic_spline sphere_sweep only draws the span from the 2nd to the 2nd-to-last point; the outer two just steer the ends."""
    m = len(pts)
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    i = np.clip(np.floor(u).astype(int), 0, m - 2)
    t = (u - i)[:, None]
    p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
    a, b, cc, d = 2 * p1, -p0 + p2, 2 * p0 - 5 * p1 + 4 * p2 - p3, -p0 + 3 * p1 - 3 * p2 + p3
    val = 0.5 * (a + b * t + cc * t ** 2 + d * t ** 3)
    if not deriv:
        return val
    return val, 0.5 * (b + 2 * cc * t + 3 * d * t ** 2)


# ---- build ------------------------------------------------------------------------------------------------------------------
def build(api):
    P, lin = api.P, api.lin
    st = dict(api=api)
    pb = P(SEED_P)
    st['pb'] = (pb.x, pb.y, pb.z)           # Blender coordinates of the plant base; the height PH is Blender z

    # palette (film.pov 142-154, all through Lin())
    leaf_ink = lin((0.07, 0.20, 0.16))
    petal_ink = lin((0.45, 0.12, 0.25))
    stem_mat = api.make_toon("plant_stem_mat", lin((0.50, 0.78, 0.30)), lin((0.20, 0.45, 0.32)), leaf_ink, ink_f=F_STEM, rim=1.0, haze=True)
    leaf_mat = api.make_toon("plant_leaf_mat", lin((0.42, 0.72, 0.26)), lin((0.13, 0.37, 0.32)), leaf_ink, ink_f=F_LEAF, rim=1.0, haze=True)
    petal_mat = api.make_toon("plant_petal_mat", lin((1.00, 0.70, 0.76)), lin((0.78, 0.40, 0.60)), petal_ink, ink_f=F_PETAL, rim=1.0, hi=0.6, haze=True)
    gold_lit, gold_shd = lin((1.00, 0.86, 0.38)), lin((0.95, 0.55, 0.26))
    # the flower centre's lit / shade colour is boosted by A_GLOW (GoldLit*(1 + 1.4 G), GoldShd*(1 + 1.2 G)); a material's colours are baked at
    # creation, so one material per glow step is built up front and the object swaps between them (no node poking: style-agnostic)
    st['gold_mats'] = []
    for i in range(GLOW_LEVELS + 1):
        g = i / GLOW_LEVELS
        st['gold_mats'].append(api.make_toon(
            f"plant_gold_mat_{i:02d}", tuple(c * (1.0 + 1.4 * g) for c in gold_lit), tuple(c * (1.0 + 1.2 * g) for c in gold_shd),
            petal_ink, ink_f=F_GOLD, rim=1.0, hi=1.0, haze=True))
    st['gold_level'] = -1

    # ---- stem: sphere_sweep cubic_spline 6 -> an open tube (make_tube topology) whose rings I place myself, so that the swept span is the
    #      real POV one (2nd .. 2nd-to-last point) and the free end is a round cap like POV's sphere ends
    stem = api.make_tube("plant_stem", 7)
    api.assign_toon(stem, stem_mat)
    nv, nf = len(stem.data.vertices), len(stem.data.polygons)
    sides = nv - nf                         # V = R*S, F = (R-1)*S
    st.update(stem=stem, stem_sides=sides, stem_rings=nv // sides)

    # ---- leaves: thin lens blades, NLeaf of the 5 are shown
    leaf_me = _leaf_mesh("plant_leaf_mesh")
    st['leaves'] = []
    for k in range(N_LEAF_MAX):
        o = _link(bpy.data.objects.new(f"plant_leaf_{k}", leaf_me))
        api.assign_toon(o, leaf_mat)
        o.hide_render = True
        st['leaves'].append(o)

    # ---- flower: an empty carries POV's union transform (scale FS*FSc, translate Top + y*0.15*FSc); 9 petals + the centre are its children
    flower = _link(bpy.data.objects.new("plant_flower", None))
    st['flower'] = flower
    st['petals'] = []
    for i in range(N_PETAL):
        # sphere { 0,1 scale <0.14, 0.045, 0.42> translate z*0.34 }: ellipsoid baked in Blender axis order (x, z->y, y->z), pivot at the origin
        o = api.create_uv_sphere(f"plant_petal_{i}", radii=(0.14, 0.42, 0.045), segments=32, ring_count=16)
        o.data.transform(mathutils.Matrix.Translation((0.0, 0.34, 0.0)))
        o.parent = flower
        api.assign_toon(o, petal_mat)
        o.hide_render = True
        st['petals'].append(o)
    centre = api.create_uv_sphere("plant_centre", radii=(0.27, 0.27, 0.09), segments=32, ring_count=16)
    centre.parent = flower
    centre.location = (0.0, 0.0, 0.07)                        # translate y*0.07 (not scaled by the SStep factor)
    centre.data.materials.append(st['gold_mats'][0])
    centre.hide_render = True
    st['centre'] = centre

    # ---- pollen motes: 35 emissive spheres merged into ONE mesh, vertices rewritten per frame
    base, faces = _uv_sphere_arrays(12, 8)
    n, nm = len(base), len(MOTES)
    all_faces = [[i + k * n for i in f] for k in range(nm) for f in faces]
    me = bpy.data.meshes.new("plant_motes")
    me.from_pydata(np.zeros((n * nm, 3)).tolist(), [], all_faces)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    motes = _link(bpy.data.objects.new("plant_motes", me))
    motes.data.materials.append(api.make_flat_mat("plant_mote_mat", (2.2, 1.6, 0.7)))
    motes.visible_shadow = False                              # POV no_shadow
    motes.hide_render = True
    arr = np.array(MOTES, dtype=np.float64)
    st.update(motes=motes, mote_base=base, mote_ph=arr[:, 0], mote_dx=arr[:, 1], mote_dyr=arr[:, 2], mote_dz=arr[:, 3], mote_r=arr[:, 4])
    st['shown'] = None
    update(st, dict(plant=0.0))                               # start hidden
    return st


# ---- per-frame update -------------------------------------------------------------------------------------------------------
def _pose_stem(st, ph, ct):
    """Rings of the sphere_sweep:  [3 buried rings] + [main span p1..p4] + [6 dome rings = POV's spherical end]."""
    pbx, pby, pbz = st['pb']
    str_ = 0.045 + 0.065 * min(1.0, ph / 4.0)
    sw = 0.05 * math.sin(ct * 1.6) * min(1.0, ph / 2.0)
    # film.pov control points relative to PB, POV (x, y, z) -> Blender (x, z, y)
    pov = np.array([(0.0, -0.3, 0.0), (0.0, 0.0, 0.0), (sw + 0.015 * ph, 0.34 * ph, 0.0), (-sw - 0.01 * ph, 0.68 * ph, 0.02),
                    (0.0, ph, 0.0), (0.0, ph + 0.3, 0.0)], dtype=np.float64)
    pts = np.stack([pov[:, 0] + pbx, pov[:, 2] + pby, pov[:, 1] + pbz], axis=1)
    rad = (str_ * np.array([1.3, 1.3, 1.05, 0.95, 0.9, 0.9]))[:, None]

    n_rings, sides = st['stem_rings'], st['stem_sides']
    n_under, n_dome = 3, 6
    n_main = n_rings - n_under - n_dome
    u = np.concatenate([np.array([0.15, 0.5, 0.85]), np.linspace(1.0, 4.0, n_main)])
    c, tg = _cr(pts, u, deriv=True)
    r = _cr(rad, u)[:, 0]
    tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-12
    # spherical end cap of radius r_end centred on the last point p4 (a sphere_sweep ends in a sphere)
    th = (np.arange(1, n_dome + 1) / n_dome) * (math.pi / 2.0)
    cd = c[-1][None, :] + tg[-1][None, :] * (r[-1] * np.sin(th))[:, None]
    rd = r[-1] * np.maximum(np.cos(th), 0.02)
    c = np.vstack([c, cd])
    tg = np.vstack([tg, np.tile(tg[-1], (n_dome, 1))])
    r = np.concatenate([r, rd])
    # ring frames exactly like scene.pose_tube
    ref = np.where(np.abs(tg[:, 0:1]) < 0.9, np.array([[1.0, 0.0, 0.0]]), np.array([[0.0, 1.0, 0.0]]))
    n1 = np.cross(tg, ref)
    n1 /= np.linalg.norm(n1, axis=1, keepdims=True) + 1e-12
    n2 = np.cross(tg, n1)
    a = np.linspace(0.0, 2.0 * np.pi, sides, endpoint=False)
    ring = np.cos(a)[None, :, None] * n1[:, None, :] + np.sin(a)[None, :, None] * n2[:, None, :]
    co = c[:, None, :] + r[:, None, None] * ring
    me = st['stem'].data
    me.vertices.foreach_set('co', co.astype(np.float32).ravel())
    me.update()


def _hide_all(st):
    if st['shown'] is False:
        return
    st['stem'].hide_render = True
    for o in st['leaves'] + st['petals'] + [st['centre'], st['motes']]:
        o.hide_render = True
    st['shown'] = False


def update(st, chans):
    api = st['api']
    ph = chans.get('plant', 0.0)
    if ph <= 0.01:
        _hide_all(st)
        return
    st['shown'] = True
    ct = chans.get('ctime', 0.0)
    pbx, pby, pbz = st['pb']
    rad = math.radians

    # stem
    st['stem'].hide_render = False
    _pose_stem(st, ph, ct)

    # leaves (lens blades): rotate z*(28 + 6 sin(CT*1.9 + k)) -> Blender y by the negative; rotate y*(k*137 + 20) -> Blender z by the negative
    n_leaf = min(N_LEAF_MAX, 2 + int(math.floor(max(0.0, ph - 1.2) / 1.2)))
    ls = chans.get('leaf', 0.0) * (0.75 + 0.12 * ph)
    if abs(ls) < 1e-10:   # film.pov 447 `scale LS`: POV changes a zero scale to 1.0, so while A_LEAF == 0 and A_PLANT > 0.01 it draws two FULL-size leaves
        ls = 1.0
    for k, o in enumerate(st['leaves']):
        if k < n_leaf and ls > 1e-3:
            fr = 0.28 if k == 0 else (0.52 if k == 1 else 0.2 + k * 0.15)
            o.hide_render = False
            o.location = (pbx, pby, pbz + ph * fr)
            o.rotation_euler = (0.0, -rad(28.0 + 6.0 * math.sin(ct * 1.9 + k)), -rad(k * 137.0 + 20.0))
            o.scale = (ls, ls, ls)
        else:
            o.hide_render = True

    # flower: closed petals = the bud, then they open with a stagger
    fs = chans.get('bud', 0.0)
    fsc = 1.0 + 0.22 * max(0.0, ph - 1.15)
    popen = chans.get('popen', 0.0)
    if fs > 0.01:
        fl = st['flower']
        fl.location = (pbx, pby, pbz + ph + 0.15 * fsc)
        s = fs * fsc
        fl.scale = (s, s, s)
        for i, o in enumerate(st['petals']):
            op = api.clamp01(popen * 1.55 - i * 0.065)
            op = op * op * (3.0 - 2.0 * op)
            tilt = 6.0 + 74.0 * op
            o.hide_render = False
            o.rotation_euler = (rad(90.0 - tilt), 0.0, rad(-(i * 40.0 + 10.0)))     # rotate x*(-90 + Tilt), rotate y*(i*40 + 10)
        centre = st['centre']
        if popen > 0.05:
            centre.hide_render = False
            k = api.sstep(0.05, 0.6, popen)
            centre.scale = (k, k, k)
            lvl = int(round(api.clamp01(chans.get('glow', 0.0)) * GLOW_LEVELS))
            if lvl != st['gold_level']:
                centre.data.materials[0] = st['gold_mats'][lvl]
                st['gold_level'] = lvl
        else:
            centre.hide_render = True
    else:
        for o in st['petals']:
            o.hide_render = True
        st['centre'].hide_render = True

    # pollen motes: drawn when PH > 0.01 and (A_GLOW > 0.05 or M > 0.5)
    if chans.get('glow', 0.0) > 0.05 or chans.get('mood', 0.0) > 0.5:
        ph0 = st['mote_ph']
        px = pbx + st['mote_dx'] + 0.3 * np.sin(ct * 0.8 + ph0 * 20.0)
        py = pby + st['mote_dz'] + 0.25 * np.cos(ct * 0.7 + ph0 * 13.0)
        pz = pbz + ph * 0.75 + st['mote_dyr'] * fsc + np.mod(ct * 0.16 + ph0, 1.0) * 1.4
        cen = np.stack([px, py, pz], axis=1)
        co = st['mote_base'][None, :, :] * st['mote_r'][:, None, None] + cen[:, None, :]
        me = st['motes'].data
        me.vertices.foreach_set('co', co.astype(np.float32).ravel())
        me.update()
        st['motes'].hide_render = False
    else:
        st['motes'].hide_render = True
