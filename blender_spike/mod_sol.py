"""Sol the calm snail (film.pov lines 708-862): foot ripple, head, lilac spiral shell, two eye stalks with eyes, smile, blush.

Plugin module for scene.py:  build(api) -> state  (once),  update(state, chans)  (once per frame).

Coordinates: every POV point goes through api.P (x, y, z) -> (x, z, y); a POV rotation by theta about x / y / z is a Blender rotation by
-theta about x / z / y, POV scale <sx, sy, sz> is Blender (sx, sz, sy).  Sol's own frame (film.pov Snail() macro):
    sol_root  : scale <SnSXZ, SnSY, SnSXZ>, rotate y*SNYAW, translate <SNX, 0, SNZ>            (the union transform)
      foot_0..6, shell                                                                         (children of the root)
      sol_head: rotate x*(30 SNUP), translate <0, HeadY, HeadZ>                               (child of the root)
        head ellipsoid, smile tube, 2 blush discs, 2 stalks:  rotate z*(-s*10), rotate x*(-Pitch), translate <s*.046, .072, -.05>
          cone, eye white, pupil, 2 catchlights, lid (cut ellipsoid), closed-eye curve          (children of the stalk, eye at y = .168)

The lilac spiral of the shell is POV's  spiral2 1  pigment.  Its exact formula was read from the POV-Ray source (pattern.cpp, Spiral2Pattern
with the triangle wave form that SpiralPattern sets):
    rad = |(x, y)|, phi = angle in 0..2pi (seam on -y),  raw = T(rad) + T(z + rad + arms*phi/2pi),  u = fmod(raw, 1.00001),  v = T(u)
with T the triangle wave.  The colour_map [0 P][.58 P][.62 B][1 B] turns that into a base colour (v < .6) and a lighter band (v > .6).  The shell
never deforms, so the band is built ONCE as geometry: a fine sphere mesh whose triangles are cut exactly along the v = .6 iso-curve (bisection
on the edges) and whose two sides get two material slots (base / band).  No shader code, so it re-skins with the global STYLE switch.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

# ------------------------------------------------------------------------------------------------------------------------------------
# film.pov constants
# ------------------------------------------------------------------------------------------------------------------------------------
HR = (0.112, 0.105, 0.122)                      # head radii (POV x, y, z)
LS = (0.054, 0.056, 0.050)                      # eye-lid ellipsoid radii (POV x, y, z)
EYE_R = (0.048, 0.050, 0.042)                   # eye white radii
EYE_Y = 0.168                                   # eye centre above the stalk origin
SHELL_R = (0.160, 0.200, 0.210)                 # shell radii (POV x, y, z)
SHELL_POS = (0.0, 0.245, 0.065)
SHELL_TILT = 16.0                               # rotate x*16
SPIRAL_SCALE = (0.115, 0.115, 0.122)            # pigment scale of spiral2
BAND_K = (1.70, 2.38, 1.18)                     # _SB = _SP * <1.70, 2.38, 1.18>: the band is the base colour times this (lit AND shade)
BAND_V = 0.60                                   # colour_map step between base (<= .58) and band (>= .62)
LIGHT_COL0 = (1.00, 0.97, 0.88)                 # sun colour at mood 0 (used only to pre-blend the translucent blush)

# POV outline fractions F
F_BODY = 0.075
F_SHELL = 0.065
F_STALK = 0.20
F_EYE = 0.11
F_LID = 0.11


def _link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _empty(name, parent=None):
    e = _link(bpy.data.objects.new(name, None))
    e.rotation_mode = 'XYZ'
    if parent is not None:
        e.parent = parent
    return e


def _mesh_object(name, bm):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return _link(bpy.data.objects.new(name, me))


def _cone_object(name, P, p0, r0, p1, r1, segs):
    """Open cone / cylinder (NO end caps: a smooth-shaded cap drags the ring normals and the ink rule paints the base black)."""
    bm = bmesh.new()
    a, b = P(p0), P(p1)
    d = b - a
    m = Matrix.Translation((a + b) * 0.5) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=d.length, matrix=m)
    return _mesh_object(name, bm)


# ------------------------------------------------------------------------------------------------------------------------------------
# spiral2 pattern (exact POV-Ray formula) and the cut shell mesh
# ------------------------------------------------------------------------------------------------------------------------------------
def _tri(v):
    """POV Triangle_Wave (texture.cpp): period 1, 0 at integers, 1 at half integers."""
    v = np.asarray(v, dtype=np.float64)
    off = np.where(v >= 0.0, v - np.floor(v), v + 1.0 + np.floor(np.abs(v)))
    return np.where(off >= 0.5, 2.0 * (1.0 - off), 2.0 * off)


def shell_pattern(dirs_pov, arms=1):
    """spiral2 value v in 0..1 at shell surface points given as unit-sphere directions in POV axes, (n, 3).
    Pattern space = rotate y*90 applied to (p / SPIRAL_SCALE) inverted:  pattern (x, y, z) = (-Z/.122, Y/.115, X/.115) for the object point
    (X, Y, Z) = SHELL_R * direction (the texture is added after the sphere's own scale, so it sees the scaled-sphere frame)."""
    d = np.asarray(dirs_pov, dtype=np.float64)
    X, Y, Z = d[:, 0] * SHELL_R[0], d[:, 1] * SHELL_R[1], d[:, 2] * SHELL_R[2]
    xp, yp, zp = -Z / SPIRAL_SCALE[2], Y / SPIRAL_SCALE[1], X / SPIRAL_SCALE[0]
    rad = np.hypot(xp, yp)
    s = np.clip(np.divide(yp, rad, out=np.zeros_like(rad), where=rad > 0.0), -1.0, 1.0)
    phi = np.where(xp < 0.0, 1.5 * np.pi - np.arcsin(s), 0.5 * np.pi + np.arcsin(s))
    phi = np.where(rad == 0.0, 0.0, phi)
    raw = _tri(rad) + _tri(zp + rad + arms * phi / (2.0 * np.pi))
    return _tri(np.fmod(raw, 1.00001))


def _uv_sphere_tris(nseg, nring):
    """Unit UV sphere directions (Blender axes, poles on +-z) and outward-facing triangles."""
    th = np.pi * np.arange(1, nring) / nring
    ph = 2.0 * np.pi * np.arange(nseg) / nseg
    z = np.repeat(np.cos(th), nseg)
    r = np.repeat(np.sin(th), nseg)
    x = r * np.tile(np.cos(ph), nring - 1)
    y = r * np.tile(np.sin(ph), nring - 1)
    dirs = np.vstack([[0.0, 0.0, 1.0], np.column_stack([x, y, z]), [0.0, 0.0, -1.0]])
    south = len(dirs) - 1

    def vid(j, i):
        return 1 + (j - 1) * nseg + (i % nseg)

    tris = []
    for i in range(nseg):
        tris.append((0, vid(1, i), vid(1, i + 1)))
        tris.append((south, vid(nring - 1, i + 1), vid(nring - 1, i)))
    for j in range(1, nring - 1):
        for i in range(nseg):
            a, b, c, d = vid(j, i), vid(j, i + 1), vid(j + 1, i + 1), vid(j + 1, i)
            tris.append((a, d, c))
            tris.append((a, c, b))
    return dirs, np.array(tris, dtype=np.int64)


def _band_field(dirs_bl):
    """f = v - BAND_V at unit directions given in Blender axes (POV y = Blender z, POV z = Blender y)."""
    d = np.asarray(dirs_bl, dtype=np.float64)
    return shell_pattern(np.column_stack([d[:, 0], d[:, 2], d[:, 1]])) - BAND_V


def build_shell_mesh(name, nseg=160, nring=80):
    """Ellipsoid (Blender radii) whose triangles are cut along the band edge.  Material slot 0 = base, slot 1 = band."""
    dirs, tris = _uv_sphere_tris(nseg, nring)
    side = _band_field(dirs) >= 0.0                                  # True = band
    # unique edges and their cut parameter
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    e = np.sort(e, axis=1)
    uniq, inv = np.unique(e, axis=0, return_inverse=True)
    inv = inv.ravel()
    m = len(tris)
    tri_edges = np.stack([inv[:m], inv[m:2 * m], inv[2 * m:]], axis=1)     # edges (0,1), (1,2), (2,0) of each triangle
    cross = side[uniq[:, 0]] != side[uniq[:, 1]]
    ce = np.nonzero(cross)[0]
    ua, ub = dirs[uniq[ce, 0]], dirs[uniq[ce, 1]]
    lo, hi = np.zeros(len(ce)), np.ones(len(ce))
    s_lo = side[uniq[ce, 0]]
    for _ in range(40):                                              # bisection on the exact pattern along the edge
        mid = 0.5 * (lo + hi)
        p = ua * (1.0 - mid)[:, None] + ub * mid[:, None]
        p /= np.linalg.norm(p, axis=1, keepdims=True)
        s_mid = _band_field(p) >= 0.0
        same = s_mid == s_lo
        lo = np.where(same, mid, lo)
        hi = np.where(same, hi, mid)
    t = 0.5 * (lo + hi)
    cp = ua * (1.0 - t)[:, None] + ub * t[:, None]
    cp /= np.linalg.norm(cp, axis=1, keepdims=True)
    cut_index = {int(k): len(dirs) + n for n, k in enumerate(ce)}
    all_dirs = np.vstack([dirs, cp])

    faces, mats = [], []
    for ti in range(m):
        a, b, c = (int(v) for v in tris[ti])
        sa, sb, sc = side[a], side[b], side[c]
        if sa == sb == sc:
            faces.append((a, b, c))
            mats.append(1 if sa else 0)
            continue
        # rotate the triple so that the odd vertex comes first (keeps the winding)
        if sb == sc:
            A, B, C, eAB, eCA = a, b, c, tri_edges[ti, 0], tri_edges[ti, 2]
        elif sa == sc:
            A, B, C, eAB, eCA = b, c, a, tri_edges[ti, 1], tri_edges[ti, 0]
        else:
            A, B, C, eAB, eCA = c, a, b, tri_edges[ti, 2], tri_edges[ti, 1]
        pab, pca = cut_index[int(eAB)], cut_index[int(eCA)]
        odd_band = bool(side[A])
        faces.append((A, pab, pca))
        mats.append(1 if odd_band else 0)
        faces.append((pab, B, C))
        mats.append(0 if odd_band else 1)
        faces.append((pab, C, pca))
        mats.append(0 if odd_band else 1)

    radii = (SHELL_R[0], SHELL_R[2], SHELL_R[1])                     # Blender order
    co = all_dirs * np.array(radii)[None, :]
    nrm = all_dirs / np.array(radii)[None, :]                        # ellipsoid normal ~ p / r^2 = dir / r
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    me = bpy.data.meshes.new(name)
    me.from_pydata(co.tolist(), [], faces)
    me.polygons.foreach_set('material_index', mats)
    me.polygons.foreach_set('use_smooth', [True] * len(faces))
    me.update()
    try:                                                             # analytic normals: the cut vertices would get skewed averaged ones
        me.normals_split_custom_set_from_vertices(nrm.tolist())
    except Exception as exc:                                         # pragma: no cover
        print("SOL: custom normals failed:", exc, flush=True)
    return me


# ------------------------------------------------------------------------------------------------------------------------------------
# build
# ------------------------------------------------------------------------------------------------------------------------------------
def build(api):
    P, lin = api.P, api.lin
    ink = lin((0.16, 0.07, 0.11))
    body_lit, body_shd = lin((1.00, 0.88, 0.64)), lin((0.80, 0.56, 0.52))
    shell_lit, shell_shd = lin((0.66, 0.50, 0.90)), lin((0.38, 0.28, 0.68))
    eye_lit, eye_shd = lin((0.99, 0.98, 0.95)), lin((0.72, 0.74, 0.88))

    mat_body = api.make_toon("sol_body", body_lit, body_shd, ink, ink_f=F_BODY, rim=1.0, haze=True)
    mat_stalk = api.make_toon("sol_stalk", body_lit, body_shd, ink, ink_f=F_STALK, rim=1.0, haze=True)
    mat_eye = api.make_toon("sol_eye", eye_lit, eye_shd, ink, ink_f=F_EYE, haze=True)
    mat_lid = api.make_toon("sol_lid", body_lit, body_shd, ink, ink_f=F_LID, haze=True)
    mat_shell = api.make_toon("sol_shell", shell_lit, shell_shd, ink, ink_f=F_SHELL, rim=1.0, haze=True)
    # the band: pigment _SB = _SP * k and emission Sh/_SP  =>  lit = k * Lit, shade = k * Shd (per channel)
    mat_band = api.make_toon("sol_shell_band", tuple(shell_lit[i] * BAND_K[i] for i in range(3)),
                             tuple(shell_shd[i] * BAND_K[i] for i in range(3)), ink, ink_f=F_SHELL, rim=1.0, haze=True)
    mat_ink = api.make_flat_mat("sol_ink", ink)
    mat_pupil = api.make_flat_mat("sol_pupil", lin((0.05, 0.02, 0.04)))
    mat_c1 = api.make_flat_mat("sol_catch1", (1.3, 1.3, 1.25))
    mat_c2 = api.make_flat_mat("sol_catch2", (1.1, 1.1, 1.1))
    # blush: POV rgbt <CK, .35> over the lit cream skin -> pre-blended opaque flat colour (the api has no translucent flat material)
    ck = lin((1.0, 0.45, 0.50))
    skin = tuple(body_shd[i] + max(body_lit[i] - body_shd[i], 0.004) * LIGHT_COL0[i] for i in range(3))
    mat_blush = api.make_flat_mat("sol_blush", tuple(0.65 * ck[i] + 0.35 * skin[i] for i in range(3)))

    st = {}
    root = _empty("sol_root")
    st['root'] = root

    # ---- cream foot: 7 flattened unit spheres, posed per frame ----
    st['feet'] = []
    for k in range(7):
        o = api.create_uv_sphere(f"sol_foot_{k}", radius=1.0, segments=32, ring_count=16)
        o.parent = root
        api.assign_toon(o, mat_body)
        st['feet'].append(o)

    # ---- shell (static, rigid): cut mesh with two material slots ----
    me = build_shell_mesh("sol_shell_mesh")
    me.materials.append(mat_shell)
    me.materials.append(mat_band)
    shell = _link(bpy.data.objects.new("sol_shell", me))
    shell.parent = root
    shell.location = P(SHELL_POS)
    shell.rotation_euler = (-math.radians(SHELL_TILT), 0.0, 0.0)     # POV rotate x*16
    st['shell'] = shell

    # ---- head group ----
    head = _empty("sol_head", root)
    st['head'] = head
    hh = api.create_uv_sphere("sol_head_ball", radii=(HR[0], HR[2], HR[1]), segments=64, ring_count=32)
    hh.parent = head
    api.assign_toon(hh, mat_body)

    smile = api.make_tube("sol_smile", 5)                            # sphere_sweep cubic_spline 7: only points 2..6 (uu -1..1) are drawn
    smile.parent = head
    api.assign_toon(smile, mat_ink)
    st['smile'] = smile

    hr = Vector(HR)
    for s, nm in ((-1, 'l'), (1, 'r')):
        bd = Vector((0.65 * s, -0.12, -0.75)).normalized()
        bp = Vector((bd.x * HR[0], bd.y * HR[1], bd.z * HR[2]))
        n_pov = Vector((bd.x / HR[0], bd.y / HR[1], bd.z / HR[2])).normalized()
        b = api.create_uv_sphere(f"sol_blush_{nm}", radius=1.0, segments=16, ring_count=8)
        b.parent = head
        b.data.materials.append(mat_blush)
        b.scale = (0.024, 0.008, 0.015)                              # POV <0.024, 0.015, 0.008>
        b.location = P(bp)
        b.rotation_mode = 'QUATERNION'
        b.rotation_quaternion = Vector((0.0, -1.0, 0.0)).rotation_difference(Vector(P(n_pov)))   # Reorient_Trans(<0,0,-1>, N)
        b.visible_shadow = False

    # ---- stalks + eyes ----
    st['stalks'] = []
    eye_origin = P(0.0, EYE_Y, 0.0)
    for s, nm in ((-1, 'l'), (1, 'r')):
        stalk = _empty(f"sol_stalk_{nm}", head)
        stalk.rotation_mode = 'YXZ'                                  # POV: rotate z first, then rotate x  ->  Blender Rx @ Ry
        stalk.location = P(s * 0.046, 0.072, -0.050)
        cone = _cone_object(f"sol_stalk_cone_{nm}", P, (0.0, -0.015, 0.0), 0.024, (0.0, 0.155, 0.0), 0.015, 16)
        cone.parent = stalk
        api.assign_toon(cone, mat_stalk)

        white = api.create_uv_sphere(f"sol_eye_{nm}", radii=(EYE_R[0], EYE_R[2], EYE_R[1]), segments=48, ring_count=24)
        white.parent = stalk
        white.location = eye_origin
        api.assign_toon(white, mat_eye)

        def small(name, mat, scale_pov, seg=16, rng=8, shadow=True):
            o = api.create_uv_sphere(name, radius=1.0, segments=seg, ring_count=rng)
            o.parent = stalk
            o.data.materials.append(mat)
            o.scale = (scale_pov[0], scale_pov[2], scale_pov[1])
            o.visible_shadow = shadow
            return o

        pupil = small(f"sol_pupil_{nm}", mat_pupil, (0.026, 0.028, 0.014), 32, 16)
        c1 = small(f"sol_catch1_{nm}", mat_c1, (0.011, 0.012, 0.005), shadow=False)
        c2 = small(f"sol_catch2_{nm}", mat_c2, (0.005, 0.0055, 0.004), shadow=False)

        lid = api.create_uv_sphere(f"sol_lid_{nm}", radii=(LS[0], LS[2], LS[1]), segments=48, ring_count=40)
        lid.parent = stalk
        lid.location = eye_origin
        api.assign_toon(lid, mat_lid)
        lid.hide_render = True
        nv = len(lid.data.vertices)
        base = np.empty(nv * 3, dtype=np.float32)
        lid.data.vertices.foreach_get('co', base)

        curve = api.make_tube(f"sol_closed_{nm}", 5)
        curve.parent = stalk
        api.assign_toon(curve, mat_ink)
        curve.hide_render = True
        curve.visible_shadow = False
        st['stalks'].append(dict(s=s, empty=stalk, pupil=pupil, c1=c1, c2=c2, lid=lid, lid_base=base.reshape(nv, 3), curve=curve))
    st['eye_origin'] = eye_origin
    st['api'] = api
    return st


# ------------------------------------------------------------------------------------------------------------------------------------
# update
# ------------------------------------------------------------------------------------------------------------------------------------
def update(st, chans):
    api = st['api']
    P = api.P
    g = chans.get
    snx, snz, snyaw = g('snx', 0.0), g('snz', 0.0), g('snyaw', 0.0)
    ph, up, sq = g('snph', 0.0), g('snup', 0.0), g('snsq', 0.0)

    # Sol's union transform: scale <SnSXZ, SnSY, SnSXZ>, rotate y*SNYAW, translate <SNX, 0, SNZ>
    sy = max(0.4, 1.0 + sq)
    sxz = 1.0 / math.sqrt(sy)
    root = st['root']
    root.scale = (sxz, sxz, sy)
    root.rotation_euler = (0.0, 0.0, -math.radians(snyaw))
    root.location = P(snx, 0.0, snz)

    # foot: 7 spheres with the travelling ripple
    uu = np.arange(7) / 6.0
    sn = np.sin(2.0 * math.pi * (ph - uu * 1.35))
    lift_w = np.power(np.maximum(0.0, 1.0 - uu * 2.2), 1.5)
    rx = 0.095 * (1.0 - 0.38 * uu * uu)
    ry = 0.064 * (1.0 - 0.32 * uu) * (1.0 + 0.30 * sn)
    rz = 0.088 * (1.0 - 0.25 * uu * uu)
    yi = 0.052 * (1.0 - 0.28 * uu) + 0.018 * sn * (1.0 - 0.32 * uu) + 0.115 * up * lift_w
    zi = -0.165 + 0.415 * uu + 0.025 * up * lift_w
    for k, o in enumerate(st['feet']):
        o.location = (0.0, float(zi[k]), float(yi[k]))               # POV translate <0, Yi, Zi>
        o.scale = (float(rx[k]), float(rz[k]), float(ry[k]))         # POV scale <Rxi, Ryi, Rzi>

    # head group: rotate x*(30 SNUP), translate <0, HeadY, HeadZ>
    head = st['head']
    head.location = P(0.0, 0.095 + 0.125 * up, -0.18 + 0.030 * up)
    head.rotation_euler = (-math.radians(30.0 * up), 0.0, 0.0)

    # smile: sphere_sweep through <uu*.026, -.022 + smile*.014*uu^2 - smile*.006, -.12> pushed onto the head ellipsoid (+0.002)
    sm = g('snsmile', 0.0)
    pts, rad = [], []
    for i in (-2, -1, 0, 1, 2):
        u = i / 2.0
        q = np.array([u * 0.026, -0.022 + sm * 0.014 * u * u - sm * 0.006, -0.12])
        qn = q / np.array(HR)
        qn /= np.linalg.norm(qn)
        pts.append(tuple(P(qn[0] * (HR[0] + 0.002), qn[1] * (HR[1] + 0.002), qn[2] * (HR[2] + 0.002))))
        rad.append(0.0055)
    api.pose_tube(st['smile'], pts, rad)

    # stalks and eyes
    ex, ey = g('sneyex', 0.0) * 0.018, g('sneyey', 0.0) * 0.020
    blink = g('snblink', 0.0)
    eo = st['eye_origin']
    for sd in st['stalks']:
        s = sd['s']
        pitch = g('snstl', 0.0) if s < 0 else g('snstr', 0.0)
        sd['empty'].rotation_euler = (math.radians(pitch), math.radians(s * 10.0), 0.0)   # POV rotate z*(-s*10), rotate x*(-Pitch)

        sd['pupil'].location = (eo.x + ex, eo.y - 0.032, eo.z + ey)
        sd['c1'].location = (eo.x + ex - 0.010, eo.y - 0.041, eo.z + ey + 0.011)
        sd['c2'].location = (eo.x + ex + 0.009, eo.y - 0.040, eo.z + ey - 0.009)

        lid, curve = sd['lid'], sd['curve']
        if blink > 0.01:
            hc = LS[1] * (1.0 - 1.92 * blink)
            co = sd['lid_base'].copy()
            if hc > 0.0:                                             # plane above the equator: the removed part is WIDER than the cut disc
                k = math.sqrt(max(0.0, 1.0 - (hc / LS[1]) ** 2))     # cut ellipse = k * (LS.x, LS.z)
                q = np.sqrt((co[:, 0] / LS[0]) ** 2 + (co[:, 1] / LS[2]) ** 2)
                shrink = np.where((co[:, 2] < hc) & (q > k), k / np.maximum(q, 1e-9), 1.0).astype(np.float32)
                co[:, 0] *= shrink
                co[:, 1] *= shrink
            co[:, 2] = np.maximum(co[:, 2], hc)                      # intersection with plane { -y, -Hc }: keep y > Hc, clamp the rest onto the plane
            lid.data.vertices.foreach_set('co', co.ravel())
            lid.data.update()
            lid.hide_render = False
        else:
            lid.hide_render = True
        if blink > 0.70:
            cw = max(0.2, api.sstep(0.70, 1.0, blink))
            cpts = []
            for i in (-2, -1, 0, 1, 2):
                u = i / 2.0
                qx = u * 0.024
                qy = -0.013 + 0.005 * u * u
                qz = -math.sqrt(max(0.01, 1.0 - (qx / LS[0]) ** 2 - (qy / LS[1]) ** 2)) * LS[2] - 0.001
                cpts.append((eo.x + qx, eo.y + qz, eo.z + qy))
            api.pose_tube(curve, cpts, [0.0038 * cw] * 5)
            curve.hide_render = False
        else:
            curve.hide_render = True
