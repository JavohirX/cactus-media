"""Small props of the film: the seed (on the ground / carried in Bloop's right hand), the glint star, the butterfly and the
sleep "Z" glyphs.  Port of film.pov lines 378-407 (seed + glint), 493-513 (butterfly), 596-599 + 686-689 + 701-706 (the carried
seed and its glint) and 863-895 (ZzzGlyphs).

Plugin module for scene.py:  build(api) -> state  (once, after Bloop and the set dressing exist),  update(state, chans)  (per frame).
Everything is built once; update() only moves / scales / shows / hides existing objects (no object is created or deleted).
Materials come ONLY from api.make_toon / api.make_flat_mat, so a STYLE switch re-skins them.

Coordinates: every POV point goes through api.P (x, y, z) -> (x, z, y); a POV rotation by theta about x / y / z is a Blender rotation
by -theta about x / z / y; POV scale <sx, sy, sz> is Blender (sx, sz, sy) (see the derivation at the top of scene.py).  Where film.pov
computes with vectors (the Zzz and glint billboards) the same arithmetic is done in POV coordinates and only the result is mapped.

Which channels drive what (every frame file has all of them):
  seed   : 0 = on the ground (SeedP), 1 = carried in the right hand, 2 = buried (nothing drawn).  In the 60 s film only 1 and 2 occur.
  glint  : star flash amount on the seed (film.pov wiring is complete, but anim.py never sets it, so it stays 0 in the film).
  time   : butterfly visible while A_TIME < 9 (shots A and B); ctime drives its path, its wing flap (5 Hz) and its turn.
  zzz    : strength of the sleep glyphs (shots E-H);  ctime drives their rise, drift and fade.
  armrr, armrf : right arm (the carried seed follows the hand);  sq, leanf, leans, yaw, bx, by, bz : Bloop (Zzz anchor, carried glint).
  camx, camy, camz : the glyphs and the glint always face the camera.
"""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

SEED_P = (1.5, 0.0, 0.8)          # film.pov SeedP
BC_Y = 0.62                       # Bloop's body centre height (BC = <0, BR, 0>, BR = 0.62)
BR = 0.62


# ------------------------------------------------------------------------------------------------------------------------------
# small helpers
# ------------------------------------------------------------------------------------------------------------------------------
def _link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _to_mesh(name, bm, smooth):
    """bm -> mesh datablock (normals made outward first), then free bm."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    return me


def _ellipsoid(bm, centre_bl, radii_bl, rot=None, u=32, v=16):
    """UV ellipsoid with the given semi-axes (BLENDER axis order), optionally rotated (Matrix 3x3) about its own centre."""
    m = Matrix.Translation(centre_bl)
    if rot is not None:
        m = m @ rot.to_4x4()
    m = m @ Matrix.Diagonal((radii_bl[0], radii_bl[1], radii_bl[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0, matrix=m)


def _box(bm, centre_bl, size_bl, rot=None):
    """Box of the given edge lengths (BLENDER axis order), optionally rotated (Matrix 3x3) about its own centre."""
    m = Matrix.Translation(centre_bl)
    if rot is not None:
        m = m @ rot.to_4x4()
    m = m @ Matrix.Diagonal((size_bl[0], size_bl[1], size_bl[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def _rot_pov_z(deg):
    """POV rotate z*deg as a Blender 3x3 rotation (a rotation about Blender y by -deg)."""
    return Matrix.Rotation(math.radians(-deg), 3, 'Y')


def _billboard_quat(front_target_bl):
    """film.pov Reorient_Trans(<0, 0, -1>, dir): the shortest-arc rotation taking the glyph's front normal (POV -z = Blender -y)
    onto dir.  The conjugation of a shortest-arc rotation by the axis swap P is the shortest-arc rotation of the mapped vectors."""
    d = Vector(front_target_bl)
    if d.length < 1e-9:
        return Quaternion()
    return Vector((0.0, -1.0, 0.0)).rotation_difference(d.normalized())


def _set_visible(obj, on):
    hide = not on
    if obj.hide_render != hide:
        obj.hide_render = hide


def _normalised(v):
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / n, v[1] / n, v[2] / n) if n > 1e-12 else (0.0, 0.0, 0.0)


# ------------------------------------------------------------------------------------------------------------------------------
# build
# ------------------------------------------------------------------------------------------------------------------------------
def build(api):
    P, lin = api.P, api.lin
    ink = lin((0.16, 0.07, 0.11))                                           # InkC

    # ---------------- materials (only through the api) ----------------
    gold_lit = tuple(c * 1.15 for c in lin((1.00, 0.86, 0.38)))              # GoldLit*1.15
    gold_shd = lin((0.95, 0.55, 0.26))                                       # GoldShd
    seed_mat = api.make_toon("props_seed_mat", gold_lit, gold_shd, ink, ink_f=0.16, rim=1.0, hi=1.0, haze=True)
    bf_body_mat = api.make_toon("props_bf_body_mat", lin((0.3, 0.2, 0.25)), lin((0.15, 0.1, 0.15)), ink, ink_f=0.3, rim=0.0, haze=True)
    bf_wing_mat = api.make_toon("props_bf_wing_mat", lin((1.00, 0.84, 0.30)), lin((0.90, 0.48, 0.30)), ink, ink_f=0.12, rim=0.6, haze=True)
    glint_mat = api.make_flat_mat("props_glint_mat", (2.4, 2.1, 1.4))        # film.pov: rgb <2.4, 2.1, 1.4>, no Lin()
    zzz_mat = api.make_flat_mat("props_zzz_mat", tuple(c * 1.02 for c in lin((0.52, 0.78, 1.00))))    # ZCol; 1.02 > 1 keeps it emissive in clay mode (POV: emission only)

    # ---------------- the seed: sphere r 0.065 at y 0.065 + cone y 0.09 (r 0.056) -> 0.21 (r 0) ----------------
    bm = bmesh.new()
    _ellipsoid(bm, P(0.0, 0.065, 0.0), (0.065, 0.065, 0.065), u=32, v=16)
    a, b = P(0.0, 0.09, 0.0), P(0.0, 0.21, 0.0)
    d = b - a
    m = Matrix.Translation((a + b) * 0.5) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    # no end caps (a smooth-shaded cap would drag the ring normals and the ink rule would paint the base black); the base is inside the sphere
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=24, radius1=0.056, radius2=0.002, depth=d.length, matrix=m)
    seed_mesh = _to_mesh("props_seed", bm, smooth=True)

    seed_ground = _link(bpy.data.objects.new("props_seed_ground", seed_mesh))        # rotate z*70, translate SeedP + <0, 0.065, 0>
    seed_ground.rotation_mode = 'XYZ'
    seed_ground.rotation_euler = (0.0, math.radians(-70.0), 0.0)
    seed_ground.location = P(SEED_P[0], SEED_P[1] + 0.065, SEED_P[2])
    api.assign_toon(seed_ground, seed_mat)

    seed_hand = _link(bpy.data.objects.new("props_seed_hand", seed_mesh))            # scale 1.3 inside Bloop's transform
    seed_hand.parent = bpy.data.objects["bloop_root"]                               # no inverse matrix: local space of Bloop
    seed_hand.scale = (1.3, 1.3, 1.3)
    api.assign_toon(seed_hand, seed_mat)
    seed_ground.hide_render = True
    seed_hand.hide_render = True

    # ---------------- glint: four thin ellipsoids (a four-pointed star), emission ----------------
    bm = bmesh.new()
    _ellipsoid(bm, (0, 0, 0), (0.26, 0.01, 0.022), u=24, v=12)                       # <0.26, 0.022, 0.01>
    _ellipsoid(bm, (0, 0, 0), (0.022, 0.01, 0.26), u=24, v=12)                       # <0.022, 0.26, 0.01>
    _ellipsoid(bm, (0, 0, 0), (0.12, 0.01, 0.012), rot=_rot_pov_z(45.0), u=24, v=12)    # <0.12, 0.012, 0.01> rotate z*45
    _ellipsoid(bm, (0, 0, 0), (0.12, 0.01, 0.012), rot=_rot_pov_z(-45.0), u=24, v=12)   # rotate z*-45
    glint = _link(bpy.data.objects.new("props_glint", _to_mesh("props_glint", bm, smooth=False)))
    glint.rotation_mode = 'QUATERNION'
    api.assign_toon(glint, glint_mat)
    glint.visible_shadow = False                                                      # no_shadow
    glint.hide_render = True

    # ---------------- butterfly: body + two mirrored wing pairs, parented to one root ----------------
    bf_root = _link(bpy.data.objects.new("props_bf_root", None))
    bf_root.rotation_mode = 'XYZ'
    body = api.create_uv_sphere("props_bf_body", radii=(0.02, 0.09, 0.02), segments=32, ring_count=16)   # <0.02, 0.02, 0.09>
    body.parent = bf_root
    api.assign_toon(body, bf_body_mat)
    wings = []
    for s in (-1, 1):
        bm = bmesh.new()
        _ellipsoid(bm, P(s * 0.11, 0.0, -0.03), (0.1, 0.1, 0.012))                    # sphere <0.11, 0, -0.03> r 0.1 scale <1, 0.12, 1>
        _ellipsoid(bm, P(s * 0.08, 0.0, 0.07), (0.065, 0.065, 0.0078))                # sphere <0.08, 0, 0.07> r 0.065 scale <1, 0.12, 1>
        wing = _link(bpy.data.objects.new(f"props_bf_wing_{'r' if s > 0 else 'l'}", _to_mesh(f"props_bf_wing_{s}", bm, smooth=True)))
        wing.parent = bf_root
        wing.rotation_mode = 'XYZ'
        api.assign_toon(wing, bf_wing_mat)
        wings.append((s, wing))
    bf_parts = [body] + [w for _, w in wings]
    for o in bf_parts:
        o.hide_render = True

    # ---------------- Zzz glyphs: three "Z" meshes (top bar, bottom bar, diagonal), flat colour ----------------
    zzz = []
    for k in range(3):
        bm = bmesh.new()
        _box(bm, P(0.0, 0.42, 0.0), (0.76, 0.04, 0.16))                              # box <-0.38, 0.34, -0.02> .. <0.38, 0.50, 0.02>
        _box(bm, P(0.0, -0.42, 0.0), (0.76, 0.04, 0.16))                             # box <-0.38, -0.50, -0.02> .. <0.38, -0.34, 0.02>
        _box(bm, (0, 0, 0), (1.04, 0.04, 0.16), rot=_rot_pov_z(51.34))               # box <-0.52, -0.08, -0.02> .. <0.52, 0.08, 0.02> rotate z*51.34
        g = _link(bpy.data.objects.new(f"props_zzz_{k}", _to_mesh(f"props_zzz_{k}", bm, smooth=False)))
        g.rotation_mode = 'QUATERNION'
        api.assign_toon(g, zzz_mat)
        g.visible_shadow = False                                                      # no_shadow
        g.hide_render = True
        zzz.append(g)

    return dict(P=P, clamp01=api.clamp01, sstep=api.sstep, seed_ground=seed_ground, seed_hand=seed_hand, glint=glint,
                bf_root=bf_root, bf_parts=bf_parts, bf_wings=wings, zzz=zzz)


# ------------------------------------------------------------------------------------------------------------------------------
# per frame
# ------------------------------------------------------------------------------------------------------------------------------
def _hand_seed_local(raise_deg, fwd_deg):
    """film.pov SeedLocal() = HandPos(1, ARMRR, ARMRF) + y*0.035, in Bloop-local POV coordinates."""
    sh = Vector((0.95, -0.22, -0.06)).normalized() * (BR * 0.9) + Vector((0.0, BC_Y, 0.0))      # shoulder, right arm (s = 1)
    rf, rr = math.radians(fwd_deg), math.radians(raise_deg)
    dr = Vector((math.cos(rf) * math.sin(rr), -math.cos(rf) * math.cos(rr), -math.sin(rf)))    # vrotate(<0,-1,0>, <Fwd, 0, Raise>)
    return sh + dr * 0.40 + Vector((0.0, 0.035, 0.0))


def _place_glint(st, ch, p_pov, amt, cam):
    """film.pov Glint(P, Amt): rotate z*CT*35, scale Amt*(0.8 + 0.25 sin(CT*9)), face the camera, translate P."""
    ct = ch.get('ctime', 0.0)
    g = st['glint']
    if amt <= 0.01:
        _set_visible(g, False)
        return
    P = st['P']
    to_cam = P(cam) - P(p_pov)
    g.rotation_quaternion = _billboard_quat(to_cam) @ Quaternion((0.0, 1.0, 0.0), math.radians(-ct * 35.0))
    s = amt * (0.8 + 0.25 * math.sin(ct * 9.0))
    g.scale = (s, s, s)
    g.location = P(p_pov)
    _set_visible(g, True)


def update(st, ch):
    P = st['P']
    ct = ch.get('ctime', 0.0)
    cam = (ch.get('camx', 0.0), ch.get('camy', 1.0), ch.get('camz', -5.0))

    # ---------------- seed + glint ----------------
    seed = ch.get('seed', 2.0)
    glint = ch.get('glint', 0.0)
    on_ground = seed < 0.5
    carried = 0.5 < seed < 1.5
    _set_visible(st['seed_ground'], on_ground)
    _set_visible(st['seed_hand'], carried)
    if carried:
        st['seed_hand'].location = P(_hand_seed_local(ch.get('armrr', 0.0), ch.get('armrf', 0.0)))
    if on_ground:
        _place_glint(st, ch, (SEED_P[0], SEED_P[1] + 0.14, SEED_P[2]), glint, cam)                     # Glint(SeedP + <0, 0.14, 0>, A_GLINT)
    elif carried and glint > 0.01:
        # HMW: the held-seed point carried through Bloop's scale (SXZ, SY, SXZ - the smear is NOT included in film.pov), lean, yaw, position
        sy = max(0.35, 1.0 + ch.get('sq', 0.0))
        sxz = 1.0 / math.sqrt(sy)
        hm = _hand_seed_local(ch.get('armrr', 0.0), ch.get('armrf', 0.0)) + Vector((0.0, 0.26, 0.0))           # SeedLocal() + y*0.26
        hm_bl = P(hm.x * sxz, hm.y * sy, hm.z * sxz)
        rot = Euler((math.radians(ch.get('leanf', 0.0)), math.radians(-ch.get('leans', 0.0)), math.radians(-ch.get('yaw', 0.0))), 'XYZ')
        hmw = rot.to_matrix() @ hm_bl + P(ch.get('bx', 0.0), ch.get('by', 0.0), ch.get('bz', 0.0))
        # back to POV coordinates for the shared helper (P is its own inverse)
        _place_glint(st, ch, (hmw.x, hmw.z, hmw.y), glint * 0.7, cam)
    else:
        _set_visible(st['glint'], False)

    # ---------------- butterfly (shots A and B: time < 9) ----------------
    if ch.get('time', 99.0) < 9.0:
        bf = (-2.6 + 1.8 * math.sin(ct * 0.55), 1.45 + 0.35 * math.sin(ct * 1.9), 1.4 + 1.2 * math.cos(ct * 0.42))
        flap = 55.0 * math.sin(ct * 2.0 * math.pi * 5.0)
        root = st['bf_root']
        root.location = P(bf)
        root.rotation_euler = (0.0, 0.0, math.radians(-ct * 40.0))        # rotate y*(CT*40)
        root.scale = (1.5, 1.5, 1.5)
        for s, wing in st['bf_wings']:
            wing.rotation_euler = (0.0, math.radians(-s * flap), 0.0)     # rotate z*s*Flap (the s = -1 wing is the mirrored mesh)
        for o in st['bf_parts']:
            _set_visible(o, True)
    else:
        for o in st['bf_parts']:
            _set_visible(o, False)

    # ---------------- Zzz glyphs ----------------
    zz = ch.get('zzz', 0.0)
    glyphs = st['zzz']
    if zz > 0.01:
        sy = max(0.35, 1.0 + ch.get('sq', 0.0))
        top = (ch.get('bx', 0.0), ch.get('by', 0.0) + 1.24 * sy + 0.02, ch.get('bz', 0.0))           # BloopTop
        to_cam = _normalised((cam[0] - top[0], cam[1] - top[1], cam[2] - top[2]))
        right = _normalised((-to_cam[2], 0.0, to_cam[0]))                                              # vcross(ToCam, y)
        zc = st['clamp01'](zz)
        for k, g in enumerate(glyphs):
            ph = (ct * 0.45 + 0.15 + k / 3.0) % 1.0
            alpha = (zc ** 0.65) * st['sstep'](0.0, 0.10, ph) * (1.0 - st['sstep'](0.76, 1.0, ph))
            if alpha <= 0.01:
                _set_visible(g, False)
                continue
            sw = 0.24 + 0.16 * ph + 0.04 * math.sin(ph * 2.0 * math.pi)
            lift = 0.02 + 0.56 * ph
            zpos = (top[0] + right[0] * sw, top[1] + lift, top[2] + right[2] * sw)
            zsc = (0.095 + 0.105 * ph) * (0.65 + 0.35 * zz)
            tilt = 10.0 * (k - 1) + 7.0 * math.sin(ph * 2.0 * math.pi)
            to_cam_g = P(cam) - P(zpos)
            g.rotation_quaternion = _billboard_quat(to_cam_g) @ Quaternion((0.0, 1.0, 0.0), math.radians(-tilt))
            # no transparency in the toon style: the POV fade (pigment transmit 1 - 0.94*Alpha) becomes a fade in size
            sc = zsc * math.sqrt(min(1.0, alpha))
            g.scale = (sc, sc, sc)
            g.location = P(zpos)
            _set_visible(g, True)
    else:
        for g in glyphs:
            _set_visible(g, False)
