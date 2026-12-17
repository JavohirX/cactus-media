"""Trip-Trap: the wolf monster, built from the ground up as a stop-motion puppet in the goats' own language (2026-12-17, after
four rejected wolves: two lumpy sculpts, a game-asset dog, the same dog with a red mouth).

Design (production/lair_camp/wolf_design.md): the Big Bad Wolf years later, gone to seed under a bridge.  A hulking hunchback:
huge wedge head with a heavy brow over small amber glass eyes, fangs that stick out over his lips even with the mouth shut, a
huge shaggy ruff, tall ragged ears (one torn), a ridge of hackles down a hunched spine, a deep chest on a tucked waist and small
hips, long front legs on big clawed paws.  The grey-wolf face mask (pale cheeks and brow spots, a dark stripe down the forehead,
tan behind the ears), a charcoal saddle, tan legs.  A burlap sack vest with a frayed hem and a patch; a red hobo bandana.

Same kernel as the goats (one_too_many/src/sq.py: SDF parts, star mesher, fur grower; goat.py helpers).  Puppet metres, like the
goats (the big goat is 0.30 to the horn tips; the wolf stands 0.30 at the withers and sits 0.40 to the ear tips).
Wolf space: +X forward, Z up, origin on the ground under the middle.  Every part lives in its own frame (as the goats'):
  torso, neck, vest, bandana: wolf space at rest   head, jaw, teeth: head space (origin = head pivot, +X = snout)
  eye, lids: eye space (gaze +X)   ear: ear space (base at origin, grows +Z, cup faces -Y)
  legs: leg space (origin = the joint, the segment hangs -Z)   paws: paw space (origin = wrist, sole at -PAW_H, toes +X)
  tail segments: tail space (origin = base, the segment points -X)
solve(pose) gives each part's 4x4; `python -I src/wolfp.py` builds and caches build/parts/wolfp_<FUR>.pkl."""
import math
import os
import pickle
import sys
import time

import numpy as np

sys.path.insert(0, "D:/source/pov-ray/one_too_many/src")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sq  # noqa: E402
from sq import (ellipsoid, sphere, capsule, union, subtract, warp, star_mesh, sample_surface, grow, grad, nrm,  # noqa: E402
                smoothstep, srgb, rx, ry, rz, Strands, smin, tri_areas)
import puppet_kit as K  # noqa: E402  (the shared kit: geometry, fur, rig, posing; it also sets the kd-tree)

CACHE = "D:/source/pov-ray/trip_trap/build/parts"
FUR_SCALE = float(os.environ.get("TT_WOLF_FUR", "1.0") or 1.0)
VARIANTS = 3
RAG = os.environ.get("TT_WOLF_RAG", "0").strip() == "1"       # the neckerchief (off: it read as a collar hoop in the fur)
WOLF = dict(name="wolf", seed=700,
            coat=srgb((92, 87, 82)), saddle=srgb((30, 28, 27)), tan=srgb((122, 90, 60)), pale=srgb((196, 187, 170)),
            skin=srgb((42, 38, 36)), nose=srgb((18, 16, 15)), ear_in=srgb((150, 118, 108)))
C = WOLF


# ----------------------------------------------------------------------------- the kit, bound to the wolf's globals
NAME, PREFIX, MATS, TUPLE_MAT, NOSE_MAT = "wolfp", "wolf", "wolf_mats", "tooth", "wolf_nose"
HEAD_KEY, HEAD_FOCUS = "head", (0.09, 0.0, 0.0)
_cat3, _jit, _patches, _tooth, _xf = K.cat3, K.jit, K.patches, K.tooth, K.xf
T, R, Rx, Ry, Rz, _ik2 = K.T, K.R, K.Rx, K.Ry, K.Rz, K.ik2


def _count(V, F, density):
    return K.count(V, F, density, FUR_SCALE)


def _fur(P, Nn, comb, L, col, seed, **kw):
    return K.fur(P, Nn, comb, L, col, seed, variants=VARIANTS, **kw)


def _grizzle(col, rng, frac=0.18):
    return K.grizzle(col, rng, C["pale"], frac)


def eye_rest(sign):
    return K.eye_rest(EYE_DIR, sign)


def eye_part():
    return K.eye_part(EYE_R, "wolf_eye")


def lid_part(upper=True):
    return K.lid_part(EYE_R, upper, C["saddle"] * 0.5 + C["coat"] * 0.5, C["seed"], "wolf_skin", fur_scale=FUR_SCALE, variants=VARIANTS)


def load(fur=True):
    return K.load(sys.modules[__name__], fur)


def posed_meshes(P, pose):
    """[(rig key, V, F, N, mat, uv)] in puppet space for a pose"""
    return K.posed_meshes(sys.modules[__name__], P, pose)


def posed_fur(P, pose, variant=0):
    return K.posed_fur(sys.modules[__name__], P, pose, variant)

# ----------------------------------------------------------------------------- the skeleton at rest (wolf space, puppet metres)
PELVIS = np.array([-0.118, 0.0, 0.192])        # the body pitches about this point (sitting = rump down onto it)
SHOULDER = np.array([0.086, 0.062, 0.262])     # left front leg joint (+y); right mirrored
HIP = np.array([-0.122, 0.048, 0.192])         # left hind leg joint
NECK_ROOT = np.array([0.112, 0.0, 0.300])
NECK = np.array([0.186, 0.0, 0.296])           # head pivot: the neck comes forward off the front of the hump
TAIL_BASE = np.array([-0.172, 0.0, 0.222])
FRONT_L = (0.135, 0.118)                       # upper arm, forearm; the paw adds PAW_H
HIND_L = (0.082, 0.080, 0.052)                 # thigh, shin, metatarsus
PAW_H = 0.021
TAIL_L = (0.075, 0.070, 0.065)
# head space (origin = head pivot, +X = snout)
EYE_C = np.array([0.074, 0.0305, 0.020])       # left eye centre (refined onto the skin by _seat_eyes)
EYE_R = 0.0088
EYE_DIR = nrm(np.array([0.86, 0.50, 0.02]))    # a predator's eyes: ~30 deg off the snout
EAR_BASE = np.array([0.004, 0.034, 0.050])
JAW_HINGE = np.array([0.050, 0.0, -0.022])
NOSE_C = np.array([0.163, 0.0, 0.006])
HEAD_REST = 12.0                                # nose a little down at rest


# ----------------------------------------------------------------------------- torso (torso space = wolf space at rest)
def torso_sdf(dilate=0.0):
    E = ellipsoid
    els = [E((0.070, 0, 0.252), (0.094, 0.076, 0.096)),              # the deep chest
           E((0.040, 0, 0.318), (0.088, 0.070, 0.056)),              # the hump: withers and shoulders
           E((-0.048, 0, 0.246), (0.080, 0.046, 0.052), ry(math.radians(-14))),   # the tucked waist, sloping down
           E((-0.120, 0, 0.214), (0.058, 0.050, 0.054)),             # small hips
           E((0.110, 0, 0.214), (0.052, 0.056, 0.060))]              # brisket
    els += [E((0.078, sg * 0.064, 0.282), (0.056, 0.032, 0.078)) for sg in (1, -1)]     # shoulder blades
    els += [E((-0.126, sg * 0.040, 0.200), (0.050, 0.030, 0.060)) for sg in (1, -1)]    # haunches
    f0 = union(els, 0.026)
    return lambda P: f0(P) - dilate


def torso_part():
    f = torso_sdf()
    V, F, N = star_mesh(f, (0.000, 0, 0.245), n=104, rmax=0.32)
    part = dict(mesh=(V, F, N), mat="wolf_skin")
    rng = np.random.default_rng(C["seed"] + 1)
    P, _ti, _w = sample_surface(V, F, _count(V, F, 0.95e6), rng)
    P = P[~vest_covers(P, margin=0.002)]
    Nn = grad(f, P)
    x, y, z = P.T
    top = smoothstep(0.15, 0.75, Nn[:, 2])
    ridge = smoothstep(0.024, 0.004, np.abs(y)) * smoothstep(0.5, 0.9, Nn[:, 2])          # hackles along the spine
    low = smoothstep(-0.10, -0.60, Nn[:, 2])                                              # belly
    chest = smoothstep(0.30, 0.80, Nn[:, 0]) * smoothstep(0.27, 0.20, z)                  # the front of the chest: the ruff
    shoulder = smoothstep(0.02, 0.10, x) * smoothstep(0.18, 0.24, z)
    haunch = smoothstep(-0.08, -0.13, x) * smoothstep(0.24, 0.17, z)                       # the trousers
    mange = np.zeros(len(P))
    for mc, mr in (((-0.112, 0.050, 0.236), 0.020), ((-0.138, -0.046, 0.200), 0.016), ((0.040, -0.074, 0.214), 0.014)):
        mange = np.maximum(mange, smoothstep(mr, mr * 0.55, np.linalg.norm(P - np.array(mc), axis=1)))
    keepm = rng.random(len(P)) > mange * 0.80
    P, Nn, x, y, z = P[keepm], Nn[keepm], x[keepm], y[keepm], z[keepm]
    top, ridge, low, chest, shoulder, haunch, mange = (a[keepm] for a in (top, ridge, low, chest, shoulder, haunch, mange))
    comb = np.tile(np.array([-1.0, 0.0, -0.30]), (len(P), 1))
    comb += np.array([0.0, 0.0, -1.2]) * low[:, None] + np.array([0.3, 0.0, -1.4]) * chest[:, None]
    comb += np.array([-0.2, 0.0, -1.2]) * haunch[:, None] + np.array([-0.4, 0.0, 0.9]) * ridge[:, None]
    L = (0.014 + 0.006 * top + 0.022 * ridge + 0.020 * chest + 0.010 * shoulder + 0.013 * haunch + 0.004 * low) * (1 - 0.7 * mange)
    col = C["coat"] * (1 - 0.75 * top[:, None]) + C["saddle"] * 0.75 * top[:, None]
    pale = np.clip(0.85 * low + 0.80 * chest, 0, 1)[:, None]
    col = col * (1 - pale) + C["pale"] * pale
    tan = (0.45 * smoothstep(0.2, -0.3, Nn[:, 2]) * (1 - pale[:, 0]) * (0.4 + 0.6 * haunch))[:, None]
    col = col * (1 - tan) + C["tan"] * tan
    col = _grizzle(col * _jit(rng, len(P), 0.07) * _patches(P, rng, 500, 0.18), rng)
    part["fur"] = _fur(P, Nn, comb, L, col, C["seed"] + 1, lift=0.45, clump_n=int(2200 * FUR_SCALE) + 60, clump=0.62,
                       clump_tip=0.70, frizz=0.10, sdf=f, gravity=(0, 0, -0.55))
    return part


# ----------------------------------------------------------------------------- the vest (torso space): sacking over the shoulders and back
VEST_TH = 0.0075


def vest_g(P):
    """+ inside the vest: from the neck base back to the loins, down to the elbows on the flanks; open down the chest;
    arm holes round the shoulder joints.  The hem is ragged."""
    x, y, z = P.T
    rag = 0.006 * np.sin(x * 160 + 0.7) + 0.004 * np.sin(x * 410 + y * 90) + 0.003 * np.sin(z * 300)
    back = x - (-0.072 + rag)                                                 # back hem across the loins
    belly = z - (0.218 - 0.20 * np.clip(x, 0, 1) + 0.06 * np.clip(-x, 0, 1) + rag)   # the side hem: low over the ribs, up at the loins
    neck = -(np.linalg.norm((P - NECK_ROOT) * np.array([1.0, 1.0, 1.2]), axis=1) - 0.072)
    neck = -neck                                                              # outside the neck hole
    front = np.maximum(0.095 - x, np.abs(y) - 0.034 - 0.25 * np.clip(0.31 - z, 0, 1))   # open in front (a V down the chest)
    g = np.minimum.reduce([back, belly, neck, front])
    for sg in (1.0, -1.0):
        q = P - SHOULDER * np.array([1, sg, 1]) + np.array([0.0, 0.0, 0.012])
        g = np.minimum(g, np.linalg.norm(q * np.array([1.0, 0.8, 1.0]), axis=1) - 0.056)
    return g


def vest_covers(P, margin=0.0):
    f = torso_sdf(dilate=VEST_TH + 0.004)
    return (vest_g(P) > -margin) & (f(P) < 0.002)


def vest_part():
    fv = torso_sdf(dilate=VEST_TH)
    V, F, N = star_mesh(fv, (0.000, 0, 0.245), n=120, rmax=0.34)
    V, F, N = K.clip_mesh(V, F, N, vest_g(V))
    uv = np.stack([V[:, 0] + 0.4 * V[:, 1], V[:, 2] + 0.35 * V[:, 1]], 1)
    # the patch on his left flank: a darker sacking square sewn on with big stitches
    pc = np.array([-0.006, 0.0, 0.262])
    Vp, Fp, Np = star_mesh(torso_sdf(dilate=VEST_TH + 0.0012), (0.000, 0, 0.245), n=120, rmax=0.34)
    gp = np.minimum.reduce([0.030 - np.abs(Vp[:, 0] - pc[0]), 0.024 - np.abs(Vp[:, 2] - pc[2]), Vp[:, 1] - 0.02])
    Vp, Fp, Np = K.clip_mesh(Vp, Fp, Np, gp)
    uvp = np.stack([Vp[:, 0] * 1.0 + 0.3 * Vp[:, 2], Vp[:, 2] - 0.3 * Vp[:, 0]], 1)
    # stitches round the patch, and the hem's frayed threads (strands in the sacking's colour)
    rng = np.random.default_rng(C["seed"] + 40)
    loops = K.boundary_loops(Fp, min_len=8)
    st = []
    if loops:
        L0 = max(loops, key=len)
        ring = Vp[L0]
        nst = 22
        idx = np.linspace(0, len(ring) - 1, nst).astype(int)
        for i in idx:
            p = ring[i]
            n = nrm(p - pc)
            out = nrm(grad(torso_sdf(), p[None])[0])
            a = p - n * 0.003 + out * 0.0012
            b = p + n * 0.0035 + out * 0.0012
            st.append(K.tube_mesh(np.stack([a, (a + b) / 2 + out * 0.0008, b]), 0.0007, nseg=5)[:3])
    sV, sF, sN = _cat3(st)
    hem = []
    for lp in K.boundary_loops(F, min_len=12):
        hem.append(V[lp])
    roots = np.concatenate(hem) if hem else np.zeros((0, 3))
    keep = rng.random(len(roots)) < 0.55
    roots = roots[keep]
    Nr = grad(fv, roots) if len(roots) else roots
    comb = np.tile(np.array([0.0, 0.0, -1.0]), (len(roots), 1))
    col = np.tile(srgb((150, 118, 74)), (len(roots), 1)) * _jit(rng, len(roots), 0.15)
    fray = _fur(roots, Nr, comb, 0.006 + 0.006 * rng.random(len(roots)), col, C["seed"] + 41, K=4, lift=0.1, lift_tip=0.0,
                clump=0.0, clump_tip=0.0, frizz=0.25, boil=0.04, root_r=2.6e-4, tip_r=1.2e-4, gravity=(0, 0, -1.0),
                clump_n=0) if len(roots) else None
    return dict(mesh=(V, F, N), uv=uv, mat="burlap", patch=(Vp, Fp, Np), patch_uv=uvp, stitches=(sV, sF, sN), fur=fray)


# ----------------------------------------------------------------------------- neck (torso space): a short thick tube under a huge ruff
def neck_path(n=24):
    t = np.linspace(0, 1, n)[:, None]
    return NECK_ROOT + (NECK - NECK_ROOT) * t + np.array([0.0, 0.0, 0.010]) * np.sin(np.pi * t)


def neck_part():
    path = neck_path()
    t = np.linspace(0, 1, len(path))
    rad = 0.074 * (1 - t) + 0.056 * t
    ext = path[-1] + nrm(path[-1] - path[-2]) * np.linspace(0.004, 0.016, 4)[:, None]
    Pe = np.concatenate([path, ext])
    Re = np.concatenate([rad, np.linspace(rad[-1], 0.040, 4)])
    Ve, Fe, Ne, _ = K.tube_mesh(Pe, Re, nseg=32)
    part = dict(mesh=K.cap_tube(Ve, Fe, Ne, Pe, 32), mat="wolf_skin")
    te = np.concatenate([t, 1.0 + np.linspace(0.05, 0.2, 4)])
    rng = np.random.default_rng(C["seed"] + 2)
    P, ti, w = sample_surface(Ve, Fe, _count(Ve, Fe, 1.1e6), rng)
    k = (Fe[ti][np.arange(len(ti)), np.argmax(w, 1)]) // 32
    keep = ~vest_covers(P, margin=0.002)
    if RAG:
        keep &= ~bandana_covers(P)
    P, k = P[keep], k[keep]
    tk = te[k]
    radial = nrm(P - Pe[k])
    top = smoothstep(-0.2, 0.7, radial[:, 2] - 0.3 * radial[:, 0])
    front = smoothstep(0.1, 0.8, radial[:, 0] - 0.3 * radial[:, 2])
    comb = np.tile(np.array([-1.0, 0.0, -0.4]), (len(P), 1)) + np.array([0.3, 0.0, -1.3]) * front[:, None]
    comb += np.stack([np.zeros(len(P)), np.sign(radial[:, 1]) * 0.6, np.zeros(len(P))], 1) * (1 - top - front).clip(0, 1)[:, None]
    crest = smoothstep(0.55, 0.92, radial[:, 2])
    L = 0.034 + 0.016 * front + 0.010 * top + 0.010 * crest - 0.008 * np.clip(tk, 0, 1.2)
    comb += np.array([0.0, 0.0, 0.9]) * crest[:, None]                    # the hackles stand up
    col = C["coat"] * (1 - 0.8 * top[:, None]) + C["saddle"] * 0.8 * top[:, None]
    col = col * (1 - 0.85 * front[:, None]) + C["pale"] * 0.85 * front[:, None]
    col = _grizzle(col * _jit(rng, len(P), 0.08) * _patches(P, rng, 200, 0.15), rng)
    part["fur"] = _fur(P, radial, comb, L, col, C["seed"] + 2, lift=0.62, lift_tip=0.12, clump_n=int(2200 * FUR_SCALE) + 40,
                       clump=0.60, clump_tip=0.72, frizz=0.10, gravity=(0, 0, -0.45))
    return part


# ----------------------------------------------------------------------------- the neckerchief (torso space): a rolled rag, its point over the chest
BAND_T = 0.42                                    # where it sits along the neck (0 root .. 1 head)


def bandana_covers(P):
    path = neck_path(60)
    i = int(BAND_T * 59)
    c, Ah = path[i], nrm(path[i + 1] - path[i - 1])
    return np.abs((P - c) @ Ah) < 0.015


def bandana_part():
    """a rag torn from an old work shirt, tied snug round the neck (it sinks into the ruff) and knotted low on his left
    throat; two ends hang down over the shoulder ruff"""
    path = neck_path(60)
    i = int(BAND_T * 59)
    c, Ah = path[i], nrm(path[i + 1] - path[i - 1])
    tt = BAND_T
    rn = 0.074 * (1 - tt) + 0.056 * tt + 0.006
    e1 = nrm(np.array([0.0, 0, -1.0]) - Ah * Ah[2])        # the throat (the neck runs forward, so the throat faces down)
    e2 = np.cross(Ah, e1)
    ang = np.linspace(0, 2 * math.pi, 97)
    lump = 1.0 + 0.05 * np.sin(5 * ang + 0.3) + 0.03 * np.sin(11 * ang)
    wrap = c + (rn * lump)[:, None] * (np.cos(ang)[:, None] * e1 + np.sin(ang)[:, None] * e2) + Ah * (0.004 * np.sin(2 * ang + 0.4))[:, None]
    parts = [K.ribbon_mesh(wrap, np.tile(Ah, (len(wrap), 1)), 0.026, 0.011, nseg=16)]
    kd = nrm(e2 * 0.70 + e1 * 0.70)                      # low on his left throat
    Kn = c + kd * (rn + 0.008)
    kf = ellipsoid(Kn, np.array([0.015, 0.016, 0.014]))
    Vk, Fk, Nk = star_mesh(kf, Kn, n=16, rmax=0.05)
    parts.append((Vk, Fk, Nk, np.stack([Vk[:, 0] + Vk[:, 1], Vk[:, 2]], 1)))
    out = kd                                                # the ends hang down, held off the ruff by the fur
    for ctrl, wd in (([(0.0, 0.0, 0.0), (0.006, 0.010, -0.018), (0.004, 0.022, -0.045), (-0.002, 0.026, -0.070)], 0.024),
                     ([(0.0, 0.0, 0.0), (0.012, 0.004, -0.016), (0.018, 0.010, -0.036), (0.020, 0.012, -0.054)], 0.020)):
        Pk = K.spline(Kn[None] + np.array(ctrl), 20)
        Tn = nrm(Pk[-1] - Pk[0])
        wide = nrm(np.cross(out, Tn))
        Vr, Fr, Nr, Ur = K.ribbon_mesh(Pk, np.tile(wide, (len(Pk), 1)), wd, 0.005, nseg=12)
        parts.append((Vr, Fr, Nr, Ur))
    V, F, N, UV = K.concat_meshes(parts)
    return dict(mesh=(V, F, N), uv=UV, mat="rag")


# ----------------------------------------------------------------------------- head (head space: origin = head pivot, +X = snout)
def head_base_sdf():
    E = ellipsoid
    cran = E((0.030, 0, 0.022), (0.052, 0.048, 0.044))
    occ = E((-0.004, 0, 0.030), (0.028, 0.034, 0.030))
    brow = E((0.070, 0, 0.042), (0.026, 0.051, 0.017))
    stop = E((0.090, 0, 0.030), (0.022, 0.026, 0.016))
    muz = E((0.110, 0, 0.004), (0.054, 0.029, 0.028), ry(math.radians(7)))
    bridge = E((0.102, 0, 0.022), (0.048, 0.020, 0.013), ry(math.radians(9)))
    pad = E((0.160, 0, 0.005), (0.011, 0.015, 0.012))
    cheeks = [E((0.050, sg * 0.040, -0.006), (0.040, 0.028, 0.034)) for sg in (1, -1)]
    flews = [E((0.110, sg * 0.020, -0.014), (0.046, 0.013, 0.014), ry(math.radians(6))) for sg in (1, -1)]
    jawm = E((0.106, 0, -0.031), (0.054, 0.023, 0.015), ry(math.radians(3)))
    jawb = [E((0.062, sg * 0.027, -0.028), (0.038, 0.015, 0.021)) for sg in (1, -1)]
    return union([cran, occ, brow, stop, muz, bridge, pad, jawm] + cheeks + flews + jawb, 0.012)


def mouth_z(x):
    """the mouth line (head space z) along the snout: a long gape that turns up a little at the corner (a sour grin)"""
    return -0.0235 + 0.12 * np.clip(0.070 - x, 0, None)


def jaw_region(P):
    x, y, z = P.T
    zc = mouth_z(x)
    r = 0.0012
    q = np.stack([0.052 - x, np.abs(y) - 0.046, z - zc], 1) + r
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


JAW_GAP = 0.00015


def head_sdf():
    base = head_base_sdf()
    f = subtract(base, lambda P: jaw_region(P) - JAW_GAP, 0.0005)
    for sg in (1.0, -1.0):
        f = subtract(f, sphere(EYE_C * (1, sg, 1), EYE_R * 1.05), 0.0018)
        f = subtract(f, ellipsoid((0.1705, sg * 0.0062, 0.0045), (0.0030, 0.0019, 0.0036), rx(sg * math.radians(25))), 0.0009)
    return f


def jaw_sdf():
    base = head_base_sdf()
    return lambda P: -smin(-base(P), -(jaw_region(P) + JAW_GAP), 0.0004)


def _seat_eyes():
    """move the eye centre along its gaze so the glass bead sits with 55 % of its radius proud of the skin"""
    global EYE_C
    base = head_base_sdf()
    c = EYE_C.copy()
    for _ in range(60):                       # want base(c) = -0.45 R: the centre 0.45 R under the skin, 55 % of the bead proud
        c = c - EYE_DIR * (float(base(c[None])[0]) + 0.45 * EYE_R) * 0.7
    EYE_C = c
    return EYE_C


def _mouth_faces(V, F, region):
    return region(V[F].mean(1)) < 0.0005


def _head_fur(P, Nn, f, rng, seed, part_scale=1.0):
    x, y, z = P.T
    de = np.minimum(np.linalg.norm(P - EYE_C, axis=1), np.linalg.norm(P - EYE_C * (1, -1, 1), axis=1))
    dn = np.linalg.norm((P - NOSE_C) * (1.0, 0.85, 1.0), axis=1)
    keep = (de > EYE_R * 1.10) & ~((dn < 0.014) & (x > 0.148))
    P, Nn, x, y, z, de = P[keep], Nn[keep], x[keep], y[keep], z[keep], de[keep]
    muzzle = smoothstep(0.078, 0.110, x)
    crown = smoothstep(0.030, 0.055, z) * smoothstep(0.075, 0.020, x)
    cheek = smoothstep(0.022, 0.040, np.abs(y)) * smoothstep(0.012, -0.020, z) * smoothstep(0.090, 0.040, x)   # the cheek ruff
    bc = (EYE_C + np.array([0.004, 0.0, 0.016]))[None] * np.stack([np.ones_like(y), np.where(y >= 0, 1.0, -1.0), np.ones_like(y)], 1)
    brow = np.exp(-(np.linalg.norm(P - bc, axis=1) / 0.011) ** 2)             # the pale spot over each eye
    eyering = smoothstep(EYE_R * 2.0, EYE_R * 1.2, de)
    lips = smoothstep(0.004, 0.0, z - mouth_z(x)) * (z > mouth_z(x) - 0.002) * smoothstep(0.070, 0.090, x)
    under = smoothstep(-0.2, -0.7, Nn[:, 2]) * smoothstep(0.07, 0.10, x)                  # under the jaw: pale
    stripe = smoothstep(0.012, 0.002, np.abs(y)) * smoothstep(0.0, 0.5, Nn[:, 2]) * smoothstep(0.040, 0.070, x) * smoothstep(0.120, 0.092, x)
    comb = -nrm(P - np.array([0.26, 0.0, 0.0]))                       # flows back from the nose
    comb = comb + np.stack([np.zeros_like(x), np.sign(y) * 0.9, -0.7 * np.ones_like(x)], 1) * cheek[:, None]
    comb = comb + np.array([0.0, 0.0, -1.2]) * (lips + under)[:, None]
    L = (0.0055 + 0.0080 * crown + 0.026 * cheek + 0.003 * brow) * (1 - 0.55 * muzzle) * (1 - 0.6 * eyering) + 0.0018 * lips
    L = L * part_scale
    col = C["coat"] * (1 - 0.55 * crown[:, None]) + C["saddle"] * 0.55 * crown[:, None]
    col = col * (1 - 0.6 * stripe[:, None]) + C["saddle"] * 0.6 * stripe[:, None]
    mtop = (muzzle * smoothstep(0.0, 0.6, Nn[:, 2]))[:, None]
    col = col * (1 - 0.55 * mtop) + C["tan"] * 0.55 * mtop
    pale = np.clip(0.85 * cheek + 0.75 * brow + 0.9 * lips + 0.9 * under + 0.6 * muzzle * (1 - mtop[:, 0]) * smoothstep(0.3, -0.3, Nn[:, 2]), 0, 1)[:, None]
    col = col * (1 - pale) + C["pale"] * pale
    col = _grizzle(col * _jit(rng, len(col), 0.08), rng, 0.12)
    return _fur(P, Nn, comb, L, col, seed, K=6, lift=0.40, lift_tip=0.10, clump_n=max(30, len(P) // 30), clump=0.45,
                clump_tip=0.40, frizz=0.07, boil=0.03, sdf=f, root_r=1.35e-4, tip_r=1.8e-5, gravity=(0, 0, -0.35))


HEAD_FUR_DENSITY = 1.7e6


def head_part():
    f = head_sdf()
    V, F, N = star_mesh(f, (0.075, 0, 0.004), n=120, rmax=0.20)
    mouth = _mouth_faces(V, F, lambda P: jaw_region(P) - JAW_GAP)
    (Vm, Fm, Nm), (Vs, Fs, Ns) = K.split_mesh(V, F, N, mouth)
    Cn = Vs[Fs].mean(1)
    pad = (np.linalg.norm((Cn - NOSE_C) * (1.0, 0.85, 1.0), axis=1) < 0.014) & (Cn[:, 0] > 0.148)
    (Vp, Fp, Np), (Vs, Fs, Ns) = K.split_mesh(Vs, Fs, Ns, pad)
    part = dict(mesh=(Vs, Fs, Ns), mat="wolf_skin", mouth=(Vm, Fm, Nm), nose=(Vp, Fp, Np))
    rng = np.random.default_rng(C["seed"] + 3)
    P, _ti, _w = sample_surface(Vs, Fs, _count(Vs, Fs, HEAD_FUR_DENSITY), rng)
    part["fur"] = _head_fur(P, grad(f, P), f, rng, C["seed"] + 3)
    return part


def jaw_part():
    f = jaw_sdf()
    V, F, N = star_mesh(f, (0.104, 0.0, -0.033), n=64, rmax=0.10)
    mouth = _mouth_faces(V, F, lambda P: -(jaw_region(P) + JAW_GAP))
    (Vm, Fm, Nm), (Vs, Fs, Ns) = K.split_mesh(V, F, N, mouth)
    part = dict(mesh=(Vs, Fs, Ns), mat="wolf_skin", mouth=(Vm, Fm, Nm))
    rng = np.random.default_rng(C["seed"] + 4)
    P, _ti, _w = sample_surface(Vs, Fs, _count(Vs, Fs, HEAD_FUR_DENSITY), rng)
    part["fur"] = _head_fur(P, grad(f, P), f, rng, C["seed"] + 4)
    return part


def teeth_parts():
    """upper teeth (head part) and lower teeth (jaw part).  Too many and too long: sabre canines that hang over the lower lip
    even with the mouth shut, a ragged row of crooked premolars along both gums, small incisors; his right upper
    carnassial is broken off short."""
    up, lo = [], []
    for sg in (1.0, -1.0):
        zc = mouth_z(np.array([0.136]))[0]
        up.append(_tooth((0.135, sg * 0.0235, zc + 0.010), (0.136, sg * 0.0262, zc - 0.034), 0.0054, bend=(-0.006, 0, 0)))
        zl = mouth_z(np.array([0.146]))[0]
        lo.append(_tooth((0.146, sg * 0.0200, zl - 0.010), (0.149, sg * 0.0232, zl + 0.022), 0.0044, bend=(0.005, sg * 0.002, 0)))
        for k, x in enumerate((0.149, 0.154, 0.158)):                # incisors
            z_ = mouth_z(np.array([x]))[0]
            yy = sg * (0.0040 + 0.0058 * k)
            up.append(_tooth((x, yy, z_ + 0.004), (x + 0.001, yy * 1.05, z_ - 0.0065), 0.0021))
            lo.append(_tooth((x - 0.004, yy * 0.9, z_ - 0.004), (x - 0.003, yy * 0.95, z_ + 0.0045), 0.0018))
        for k, x in enumerate((0.122, 0.110, 0.098, 0.086, 0.074)):   # upper premolars, crooked, pointing every which way
            z_ = mouth_z(np.array([x]))[0]
            ln = (0.012, 0.008, 0.013, 0.007, 0.010)[k]
            if sg < 0 and k == 2:
                ln = 0.003                                             # the broken one
            lean = (0.002, -0.002, 0.001, 0.003, -0.001)[k]
            up.append(_tooth((x, sg * 0.0238, z_ + 0.004), (x + lean, sg * (0.0250 + 0.001 * k), z_ - ln), 0.0030))
        for k, x in enumerate((0.128, 0.114, 0.100, 0.088)):          # lower premolars
            z_ = mouth_z(np.array([x]))[0]
            ln = (0.009, 0.011, 0.007, 0.010)[k]
            lean = (-0.002, 0.002, -0.001, 0.001)[k]
            lo.append(_tooth((x, sg * 0.0212, z_ - 0.005), (x + lean, sg * 0.0222, z_ + ln), 0.0027))
    return _cat3(up), _cat3(lo)


# ----------------------------------------------------------------------------- eyes and lids (eye space: gaze +X, up +Z)


# ----------------------------------------------------------------------------- ears (ear space: base at origin, grows +Z, cup faces -Y)
EAR_H = 0.074


def ear_sdf(torn=False):
    outer = ellipsoid((0, 0.0008, EAR_H * 0.45), (0.022, 0.0050, EAR_H * 0.52))

    def taper(P):                         # a wolf's ear: broad base, straight sides, pointed tip
        Q = P.copy()
        u = np.clip(Q[:, 2] / EAR_H, 0, 1)
        k = 1.05 - 0.92 * u ** 1.1
        Q[:, 0] = Q[:, 0] / np.maximum(k, 0.10)
        return Q
    f = warp(outer, taper)
    cup = warp(ellipsoid((0, -0.0040, EAR_H * 0.42), (0.016, 0.0036, EAR_H * 0.44)), taper)
    f = subtract(f, cup, 0.0014)
    if torn:                              # a bite out of the back edge, a third of the way down
        f = subtract(f, sphere((-0.012, 0.0, EAR_H * 0.62), 0.0075), 0.001)
        f = subtract(f, sphere((-0.006, 0.0, EAR_H * 0.70), 0.0045), 0.001)
    return f


def ear_part(torn=False):
    f = ear_sdf(torn)
    V, F, N = star_mesh(f, (0, 0.0008, EAR_H * 0.42), n=56, rmax=0.10)
    part = dict(mesh=(V, F, N), mat="wolf_ear")
    rng = np.random.default_rng(C["seed"] + (9 if torn else 19))
    P, _ti, _w = sample_surface(V, F, int(26000 * FUR_SCALE), rng)
    Nn = grad(f, P)
    back = Nn[:, 1] > -0.25
    rim = smoothstep(0.004, 0.010, np.abs(P[:, 0]) * (1 + 3 * P[:, 2] / EAR_H) / 1.5)
    inner_tuft = (~back) & (P[:, 2] < EAR_H * 0.55)
    keep = back | inner_tuft | (rng.random(len(P)) < rim * 0.6)
    P, Nn, back, inner_tuft = P[keep], Nn[keep], back[keep], inner_tuft[keep]
    comb = np.tile(np.array([0.0, 0.05, 1.0]), (len(P), 1))
    comb[inner_tuft] = np.array([0.0, -0.6, 0.8])
    L = np.where(back, 0.0034, 0.0030) + np.where(inner_tuft, 0.010 * (1 - P[:, 2] / EAR_H), 0.0)
    tip = smoothstep(0.60, 0.95, P[:, 2] / EAR_H)
    col = np.where(back[:, None], C["tan"] * (1 - tip[:, None]) + C["saddle"] * tip[:, None], C["pale"]) * _jit(rng, len(P), 0.08)
    part["fur"] = _fur(P, Nn, comb, L, col, C["seed"] + 9, K=5, lift=0.30, lift_tip=0.10, clump_n=int(260 * FUR_SCALE) + 20,
                       clump=0.4, clump_tip=0.4, frizz=0.05, boil=0.04, sdf=f, root_r=1.1e-4, tip_r=1.6e-5, gravity=None)
    return part


def ear_rest(sign):
    """ear space -> head space: up, a little out and back, the cup facing forward and out"""
    return rx(-sign * math.radians(16)) @ ry(math.radians(-14)) @ rz(math.radians(90 + sign * 22))


# ----------------------------------------------------------------------------- legs (leg space: origin = joint, the segment hangs -Z)
def _limb_part(L, r0, r1, seed, bulge=None, tanmix=0.5, flen=(0.010, 0.006)):
    els = [capsule((0, 0, 0.004), (0, 0, -L), r0, r1)]
    if bulge is not None:
        els.append(ellipsoid(bulge[0], bulge[1]))
    f = union(els, 0.008)
    V, F, N = star_mesh(f, (0, 0, -L * 0.45), n=48, rmax=L + 0.06)
    part = dict(mesh=(V, F, N), mat="wolf_skin")
    rng = np.random.default_rng(seed)
    P, _ti, _w = sample_surface(V, F, _count(V, F, 1.2e6), rng)
    Nn = grad(f, P)
    u = np.clip(-P[:, 2] / L, 0, 1)
    back = smoothstep(-0.2, -0.7, Nn[:, 0])                     # the back of the leg: feathering
    comb = np.tile(np.array([0.0, 0.0, -1.0]), (len(P), 1)) + np.array([-0.6, 0.0, 0.0]) * back[:, None]
    Lf = flen[0] * (1 - u) + flen[1] * u + 0.006 * back * (1 - u)
    col = C["coat"] * (1 - tanmix * u[:, None]) + C["tan"] * tanmix * u[:, None]
    col = col * (1 - 0.3 * back[:, None]) + C["pale"] * 0.3 * back[:, None]
    col = _grizzle(col * _jit(rng, len(P), 0.08), rng, 0.10)
    part["fur"] = _fur(P, Nn, comb, Lf, col, seed, K=6, lift=0.38, lift_tip=0.06, clump_n=max(30, len(P) // 45), clump=0.5,
                       clump_tip=0.55, frizz=0.07, sdf=f, gravity=(0, 0, -0.5), root_r=1.5e-4)
    return part


def paw_part(front=True):
    """paw space: origin = wrist, sole at z = -PAW_H, toes point +X: four toe pads, a big palm, hooked dark claws"""
    s = 1.12 if front else 1.0
    toes = []
    for k, (ty, tx) in enumerate(((-0.0165, 0.030), (-0.0058, 0.037), (0.0058, 0.037), (0.0165, 0.030))):
        toes.append(ellipsoid((tx * s, ty * s, -PAW_H + 0.0085), (0.0115 * s, 0.0082 * s, 0.0088)))
    palm = ellipsoid((0.010 * s, 0, -PAW_H + 0.010), (0.022 * s, 0.021 * s, 0.012))
    wrist = capsule((0, 0, 0.004), (0.004, 0, -PAW_H + 0.012), 0.015 * s, 0.017 * s)
    f = union(toes + [palm, wrist], 0.0045)
    f2 = lambda P: np.maximum(f(P), -(P[:, 2] + PAW_H))          # flat sole  # noqa: E731
    V, F, N = star_mesh(f2, (0.012 * s, 0, -PAW_H + 0.010), n=56, rmax=0.08)
    part = dict(mesh=(V, F, N), mat="wolf_skin")
    claws = []
    for (ty, tx) in ((-0.0165, 0.030), (-0.0058, 0.037), (0.0058, 0.037), (0.0165, 0.030)):
        b0 = np.array([tx * s + 0.0075 * s, ty * s, -PAW_H + 0.0105])
        L = (0.022 if front else 0.015) * s
        P = K.spline(np.array([b0, b0 + (L * 0.45, 0, 0.002), b0 + (L * 0.85, 0, -0.004), b0 + (L, 0, -0.0105)]), 10)
        r = np.linspace(0.0033 * s, 0.0005, 10)
        Vc, Fc, Nc, _ = K.tube_mesh(P, r, nseg=8)
        claws.append(K.cap_tube(Vc, Fc, Nc, P, 8))
    part["claws"] = _cat3(claws)
    rng = np.random.default_rng(C["seed"] + (14 if front else 15))
    P, _ti, _w = sample_surface(V, F, _count(V, F, 1.4e6), rng)
    keep = P[:, 2] > -PAW_H + 0.004
    P = P[keep]
    Nn = grad(f, P)
    comb = np.tile(np.array([0.9, 0.0, -0.4]), (len(P), 1))
    col = (C["tan"] * 0.55 + C["coat"] * 0.45) * _jit(rng, len(P), 0.10)
    part["fur"] = _fur(P, Nn, comb, 0.0055, col, C["seed"] + (14 if front else 15), K=5, lift=0.35, lift_tip=0.05,
                       clump_n=max(20, len(P) // 40), clump=0.45, clump_tip=0.5, frizz=0.06, sdf=f, gravity=(0, 0, -0.4))
    return part


# ----------------------------------------------------------------------------- tail (tail space: origin = base, the segment points -X)
def tail_part(i):
    L = TAIL_L[i]
    r0, r1 = (0.021, 0.016, 0.012, 0.006)[i:i + 2]
    f = capsule((0.006, 0, 0), (-L, 0, 0), r0, r1)
    V, F, N = star_mesh(f, (-L * 0.5, 0, 0), n=36, rmax=L + 0.05)
    part = dict(mesh=(V, F, N), mat="wolf_skin")
    rng = np.random.default_rng(C["seed"] + 20 + i)
    P, _ti, _w = sample_surface(V, F, _count(V, F, 1.6e6), rng)
    Nn = grad(f, P)
    u = np.clip(-P[:, 0] / L, 0, 1)
    top = smoothstep(-0.1, 0.6, Nn[:, 2])
    comb = np.tile(np.array([-1.0, 0.0, 0.0]), (len(P), 1)) + np.stack([np.zeros(len(P)), Nn[:, 1] * 0.6, Nn[:, 2] * 0.3], 1)
    Lf = (0.026 + 0.010 * (i + u) / 3) * (1.0 if i < 2 else 1.1)
    col = C["coat"] * (1 - 0.7 * top[:, None]) + C["saddle"] * 0.7 * top[:, None]
    col = col * (1 - 0.6 * (1 - top)[:, None] * 0.6) + C["pale"] * 0.36 * (1 - top)[:, None]
    if i == 2:
        tipk = smoothstep(0.4, 1.0, u)[:, None]
        col = col * (1 - tipk) + C["saddle"] * 0.6 * tipk                       # the black tip
    col = _grizzle(col * _jit(rng, len(P), 0.10), rng)
    part["fur"] = _fur(P, Nn, comb, Lf, col, C["seed"] + 20 + i, K=7, lift=0.50, lift_tip=0.12, clump_n=max(30, len(P) // 35),
                       clump=0.6, clump_tip=0.75, frizz=0.12, sdf=f, gravity=(0, 0, -0.35))
    return part


# ----------------------------------------------------------------------------- build
def build(fur=True):
    global FUR_SCALE
    keep_fs = FUR_SCALE
    if not fur:
        FUR_SCALE = 0.002
    try:
        _seat_eyes()
        P = {"torso": torso_part(), "vest": vest_part(), "neck": neck_part(), "bandana": bandana_part() if RAG else None,
             "head": head_part(), "jaw": jaw_part(), "eye": eye_part(), "lidU": lid_part(True), "lidL": lid_part(False),
             "earL": ear_part(False), "earR": ear_part(True),
             "upperF": _limb_part(FRONT_L[0], 0.028, 0.019, C["seed"] + 30, bulge=((0.002, 0, -0.040), (0.025, 0.021, 0.052)),
                                  tanmix=0.3, flen=(0.016, 0.008)),
             "lowerF": _limb_part(FRONT_L[1], 0.018, 0.0155, C["seed"] + 31, tanmix=0.7, flen=(0.008, 0.006)),
             "thighH": _limb_part(HIND_L[0], 0.040, 0.022, C["seed"] + 32, bulge=((-0.006, 0, -0.026), (0.040, 0.034, 0.046)),
                                  tanmix=0.25, flen=(0.024, 0.012)),
             "shinH": _limb_part(HIND_L[1], 0.020, 0.0125, C["seed"] + 33, tanmix=0.6, flen=(0.010, 0.006)),
             "metaH": _limb_part(HIND_L[2], 0.0125, 0.0120, C["seed"] + 34, tanmix=0.8, flen=(0.005, 0.005)),
             "pawF": paw_part(True), "pawH": paw_part(False),
             "tail0": tail_part(0), "tail1": tail_part(1), "tail2": tail_part(2)}
        P["teethU"], P["teethL"] = teeth_parts()
    finally:
        FUR_SCALE = keep_fs
    if not fur:
        for v in P.values():
            if isinstance(v, dict):
                v["fur"] = None
    return P


# ----------------------------------------------------------------------------- the rig: pose -> 4x4 per part (pure numpy)


STAND = dict(front_ik=0.010, hind_ik=(-0.012, -10.0), neck_pitch=24.0, head_pitch=-14.0)
SIT = dict(body_pitch=-34.0, pelvis_z=0.072, neck_pitch=38.0, head_pitch=-10.0, front_ik=0.028, hind_ik=(0.070, -92.0),
           tail=((-14.0, 40.0), (-6.0, 95.0), (-2.0, 140.0)), lid=20.0)
POSES = {"stand": {}, "sit": SIT}                # for look_puppet.py and the kit's report / fingerprint


def solve(pose):
    """pose keys (degrees unless said): pos (x, y) on the ground, yaw, body_pitch (- = front up, about PELVIS), pelvis_z
    (height of the pelvis pivot; default = rest), neck_pitch / head_pitch (+ = nose down), head_yaw (+ = to his left),
    head_roll, jaw (0 shut .. 1 open), blink (0..1), lid (upper-lid droop, default 14: a glower), gaze (yaw, pitch),
    ear (+ = up/forward, - = flat back), front / hind: ABSOLUTE segment angles in his sagittal plane, measured from straight
    down (+ swings the end back): front (upper, lower, paw), hind (thigh, shin, meta, paw); splay (deg, legs out sideways);
    frontL/frontR/hindL/hindR override one leg; tail: ((pitch, yaw) per segment, absolute in the yaw frame, pitch + = up)."""
    p = dict(pos=(0.0, 0.0), yaw=0.0, body_pitch=0.0, pelvis_z=None, neck_pitch=0.0, neck_yaw=0.0, head_pitch=0.0,
             head_yaw=0.0, head_roll=0.0, jaw=0.0, blink=0.0, lid=14.0, gaze=(0.0, 0.0), ear=0.0, earL=None, earR=None,
             front=(4.0, -4.0, 0.0), hind=(-34.0, 50.0, -6.0, 0.0), splay=3.0, tail=((-38.0, 0.0), (-50.0, 0.0), (-58.0, 0.0)))
    p.update(STAND)                         # {} = standing; any pose overrides
    p.update(pose)
    pz = PELVIS[2] if p["pelvis_z"] is None else p["pelvis_z"]
    Yw = Rz(p["yaw"])
    root = T((p["pos"][0], p["pos"][1], 0.0)) @ Yw @ T((PELVIS[0], 0.0, pz)) @ Ry(p["body_pitch"]) @ T(-PELVIS)
    out = {"torso": root, "vest": root, "patch": root, "bandana": None}
    nr = NECK_ROOT
    nk = root @ T(nr) @ Rz(p["neck_yaw"]) @ Ry(p["neck_pitch"]) @ T(-nr)
    out["neck"] = nk
    out["bandana"] = nk
    head = nk @ T(NECK) @ Rz(p["head_yaw"]) @ Ry(HEAD_REST + p["head_pitch"]) @ Rx(p["head_roll"])
    out["head"] = out["teethU"] = head
    out["jaw"] = out["teethL"] = head @ T(JAW_HINGE) @ Ry(26.0 * p["jaw"]) @ T(-JAW_HINGE)
    gy, gp = p["gaze"]
    for sg, k in ((1.0, "L"), (-1.0, "R")):
        eb = head @ T(EYE_C * np.array([1, sg, 1])) @ R(eye_rest(sg))
        eye = eb @ Rz(gy) @ Ry(gp)
        out["eye" + k] = eye
        out["lidU" + k] = eb @ Ry(p["lid"] + (48.0 - p["lid"]) * p["blink"])
        out["lidL" + k] = eb @ Ry(-26.0 * p["blink"])
        ea = p["ear" + k] if p.get("ear" + k) is not None else p["ear"]
        out["ear" + k] = head @ T(EAR_BASE * np.array([1, sg, 1])) @ R(ear_rest(sg)) @ Rx(ea)
    for key, joint, sgn, chain in (("FL", SHOULDER, 1.0, "front"), ("FR", SHOULDER, -1.0, "front"),
                                   ("HL", HIP, 1.0, "hind"), ("HR", HIP, -1.0, "hind")):
        ang = p.get(("front" if chain == "front" else "hind") + ("L" if sgn > 0 else "R")) or p[chain]
        jw = (root @ np.append(joint * np.array([1, sgn, 1]), 1.0))[:3]
        Sy = np.linalg.inv(Yw) @ np.append(jw - np.array([p["pos"][0], p["pos"][1], 0.0]), 1.0)     # joint in the yaw frame
        if chain == "front" and p.get("front_ik") is not None:          # 2-bone IK: paw on the ground, front_ik metres ahead
            a1, a2 = _ik2(FRONT_L[0], FRONT_L[1], p["front_ik"], Sy[2] - PAW_H, elbow_back=True)
            ang = (a1, a2, 0.0)
        if chain == "hind" and p.get("hind_ik") is not None:            # meta angle fixed, thigh + shin by IK (knee forward)
            dx, m = p["hind_ik"]
            mr = math.radians(m)
            ax = dx - HIND_L[2] * -math.sin(mr)
            az = (Sy[2] - PAW_H) + HIND_L[2] * -math.cos(mr)
            a1, a2 = _ik2(HIND_L[0], HIND_L[1], ax, az, elbow_back=False)
            ang = (a1, a2, m, 0.0)
        base = Yw @ Rx(-sgn * p["splay"])
        lens = FRONT_L if chain == "front" else HIND_L
        names = ("upperF", "lowerF") if chain == "front" else ("thighH", "shinH", "metaH")
        cur = jw
        for nm, Ls, a in zip(names, lens, ang):
            M = T(cur) @ base @ Ry(a)
            out[nm + key] = M
            cur = (M @ np.array([0, 0, -Ls, 1.0]))[:3]
        out[("pawF" if chain == "front" else "pawH") + key] = T(cur) @ base @ Ry(ang[-1])
    tb = (root @ np.append(TAIL_BASE, 1.0))[:3]
    cur = tb
    for i, (tp, ty) in enumerate(p["tail"]):
        M = T(cur) @ Yw @ Rz(ty) @ Ry(tp)
        out[f"tail{i}"] = M
        cur = (M @ np.array([-TAIL_L[i], 0, 0, 1.0]))[:3]
    return out


# part key in solve() -> the part in build()
PART_OF = {"torso": "torso", "vest": "vest", "neck": "neck", "bandana": "bandana", "head": "head", "jaw": "jaw",
           "teethU": "teethU", "teethL": "teethL", "eyeL": "eye", "eyeR": "eye", "lidUL": "lidU", "lidUR": "lidU",
           "lidLL": "lidL", "lidLR": "lidL", "earL": "earL", "earR": "earR", "tail0": "tail0", "tail1": "tail1", "tail2": "tail2"}
for _k in ("FL", "FR"):
    PART_OF.update({"upperF" + _k: "upperF", "lowerF" + _k: "lowerF", "pawF" + _k: "pawF"})
for _k in ("HL", "HR"):
    PART_OF.update({"thighH" + _k: "thighH", "shinH" + _k: "shinH", "metaH" + _k: "metaH", "pawH" + _k: "pawH"})


if __name__ == "__main__":
    t0 = time.time()
    nofur = "--nofur" in sys.argv
    P = build(fur=not nofur)
    path = K.cache_path(sys.modules[__name__], not nofur)
    os.makedirs(CACHE, exist_ok=True)
    with open(path, "wb") as fh:
        pickle.dump(P, fh, protocol=4)
    n = sum(len(p["fur"][0].pts) for p in P.values() if isinstance(p, dict) and p.get("fur"))
    print(f"wolfp: {time.time() - t0:.1f}s, {n} strands; eye at {np.round(EYE_C, 4)}")
    K.report(sys.modules[__name__], P)
    print("fingerprint", K.fingerprint(sys.modules[__name__], P))
    print("cached", path)
