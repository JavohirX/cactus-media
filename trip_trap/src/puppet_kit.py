"""puppet_kit: the shared kit for building stop-motion puppets in this repo's style (rigid fur-covered parts on a tiny rig),
extracted 2026-12-17 from the wolf (wolfp.py, the worked example) and the goats (goat.py, whose geometry helpers are copied
here verbatim so goat.py stays untouched).  Pure numpy; the SDF modelling, star mesher and fur grower are One Too Many's sq.py.

A puppet module (see wolfp.py and .claude/skills/film-puppet-maker/references/kit.md) defines:
  NAME, CACHE, FUR_SCALE, VARIANTS, MATS (the materials module's name), POSES {name: pose dict},
  HEAD_KEY + HEAD_FOCUS (head-space point the close-up camera aims at), PART_OF {rig key: part name},
  build(fur=True) -> {part name: dict(mesh=(V,F,N), mat=..., fur=[Strands]*VARIANTS, uv=?, <sub-meshes>) or (V,F,N)},
  solve(pose) -> {rig key: 4x4 in puppet space (Z up, faces +X, metres, origin on the ground)}.
Part dict sub-meshes understood by puppet_bl: mouth, nose, claws, stitches, patch (+ patch_uv); a bare (V,F,N) tuple is a
gloss part (teeth) drawn with the module's TUPLE_MAT."""
import hashlib
import math
import os
import pickle
import sys

import numpy as np

sys.path.insert(0, "D:/source/pov-ray/one_too_many/src")
import sq  # noqa: E402
from sq import ellipsoid, sphere, star_mesh, sample_surface, grow, nrm, Strands, tri_areas, rx, ry, rz  # noqa: E402,F401

try:                       # outside Blender (part pre-build in plain Python) the clump assignment uses scipy (as goat.py)
    import mathutils  # noqa: F401
except ImportError:
    from scipy.spatial import cKDTree

    def _kd_assign(points, centers):
        return cKDTree(centers).query(points)[1].astype(int)
    sq._kd_assign = _kd_assign


# ============================================================================= geometry helpers (verbatim from goat.py)
def vnormals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-30)


def clip_mesh(V, F, N, g):
    """Keep the part of a triangle mesh where the per-vertex scalar g >= 0, cutting triangles along g = 0, so cloth
    edges are smooth curves instead of a triangle staircase.  Shared edge points keep the result watertight."""
    g = np.asarray(g, float)
    pos = g >= 0
    npos = pos[F].sum(1)
    newV, newN, emap = [], [], {}
    base = len(V)

    def ev(i, j):
        key = (min(i, j), max(i, j))
        k = emap.get(key)
        if k is None:
            t = g[i] / (g[i] - g[j])
            newV.append(V[i] + (V[j] - V[i]) * t)
            newN.append(N[i] + (N[j] - N[i]) * t)
            k = emap[key] = base + len(newV) - 1
        return k
    extra = []
    for tri in F[(npos == 1) | (npos == 2)]:
        p = pos[tri]
        one = p.sum() == 1
        k = int(np.argmax(p)) if one else int(np.argmin(p))
        a, b, c = int(tri[k]), int(tri[(k + 1) % 3]), int(tri[(k + 2) % 3])
        if one:
            extra.append((a, ev(a, b), ev(a, c)))
        else:
            e1, e2 = ev(a, b), ev(a, c)
            extra += [(e1, b, c), (e1, c, e2)]
    F2 = np.concatenate([F[npos == 3]] + ([np.array(extra)] if extra else []))
    V2 = np.concatenate([V, np.array(newV).reshape(-1, 3)])
    N2 = np.concatenate([N, np.array(newN).reshape(-1, 3)])
    used, inv = np.unique(F2.ravel(), return_inverse=True)
    return V2[used], inv.reshape(-1, 3), nrm(N2[used])


def boundary_loops(F, min_len=8):
    """closed boundary loops of a triangle mesh (vertex index arrays, in winding order)"""
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    _, inv, cnt = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True)
    nxt = {}
    for i, j in e[cnt[inv.reshape(-1)] == 1]:
        nxt.setdefault(int(i), []).append(int(j))
    loops, seen = [], set()
    for start in nxt:
        if start in seen:
            continue
        loop, v = [], start
        while v is not None and v not in seen:
            seen.add(v)
            loop.append(v)
            cand = [w for w in nxt.get(v, []) if w not in seen]
            v = cand[0] if cand else None
        if len(loop) >= min_len:
            loops.append(np.array(loop))
    return loops


def smooth_loop(P, iters=3):
    for _ in range(iters):
        P = 0.25 * np.roll(P, 1, 0) + 0.5 * P + 0.25 * np.roll(P, -1, 0)
    return P


def smooth_open(P, iters=3):
    P = P.copy()
    for _ in range(iters):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return P


def tube_mesh(path, radius, nseg=14, close=False):
    """Tube along a polyline (parallel-transport frames). V, F, N, UV (u around in [0,1], v = arc length)."""
    path = np.asarray(path, float)
    n = len(path)
    r = np.broadcast_to(np.asarray(radius, float), (n,))
    T = nrm(np.gradient(path, axis=0))
    a = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
    Nv = [nrm(np.cross(T[0], a))]
    for i in range(1, n):
        v = Nv[-1] - T[i] * (Nv[-1] @ T[i])
        Nv.append(nrm(v))
    Nv = np.array(Nv)
    Bv = np.cross(T, Nv)
    ang = np.linspace(0, 2 * math.pi, nseg, endpoint=False)
    ring = np.cos(ang)[None, :, None] * Nv[:, None, :] + np.sin(ang)[None, :, None] * Bv[:, None, :]
    V = (path[:, None, :] + ring * r[:, None, None]).reshape(-1, 3)
    Nn = ring.reshape(-1, 3)
    i = np.arange(n if close else n - 1)[:, None]
    j = np.arange(nseg)[None, :]
    i2, j2 = (i + 1) % n, (j + 1) % nseg
    a0, b0, c0, d0 = (i * nseg + j), (i * nseg + j2), (i2 * nseg + j2), (i2 * nseg + j)
    F = np.concatenate([np.stack([a0, b0, c0], -1).reshape(-1, 3), np.stack([a0, c0, d0], -1).reshape(-1, 3)])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    UV = np.stack([np.tile(ang / (2 * math.pi), n), np.repeat(s, nseg)], 1)
    return V, F, Nn, UV


def tube_open(P, r, nseg=8):
    V, F, N, UV = tube_mesh(P, r, nseg=nseg)
    return V, F, N, UV * np.array([0.004, 1.0])


def tube_closed(P, r, nseg=8):
    """a tube along a closed loop: the first point is repeated at the end (no twisted seam quads)"""
    return tube_open(np.concatenate([P, P[:1]]), r, nseg)


def concat_meshes(ms):
    off, Vs, Fs, Ns, Us = 0, [], [], [], []
    for m in ms:
        Vs.append(m[0]); Fs.append(m[1] + off); Ns.append(m[2]); Us.append(m[3]); off += len(m[0])  # noqa: E702
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns), np.concatenate(Us)


def cap_tube(V, F, N, path, nseg):
    """close both ends of a tube_mesh with fans"""
    n = len(path)
    c0, c1 = len(V), len(V) + 1
    V = np.concatenate([V, path[:1], path[-1:]])
    N = np.concatenate([N, nrm(path[0] - path[1])[None], nrm(path[-1] - path[-2])[None]])
    j = np.arange(nseg)
    j2 = (j + 1) % nseg
    last = (n - 1) * nseg
    F = np.concatenate([F, np.stack([np.full(nseg, c0), j2, j], 1), np.stack([np.full(nseg, c1), last + j, last + j2], 1)])
    return V, F, N


def split_mesh(V, F, N, mask):
    out = []
    for m in (mask, ~mask):
        Fm = F[m]
        used, inv = np.unique(Fm.ravel(), return_inverse=True)
        out.append((V[used], inv.reshape(-1, 3), N[used]))
    return out


def spline(P, n):
    P = np.asarray(P, float)
    Pe = np.concatenate([P[:1] * 2 - P[1:2], P, P[-1:] * 2 - P[-2:-1]])
    out = []
    segs = len(P) - 1
    for t in np.linspace(0, segs, n):
        i = min(int(t), segs - 1)
        u = t - i
        p0, p1, p2, p3 = Pe[i], Pe[i + 1], Pe[i + 2], Pe[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out)


def ribbon_mesh(path, wide, width, thick, nseg=16):
    """sweep a boxy superellipse section along path; wide[i] = direction of the section's wide axis.
    UV in metres: u around the section (across the scarf), v along it."""
    path = np.asarray(path, float)
    n = len(path)
    T = nrm(np.gradient(path, axis=0))
    W = nrm(wide - T * (wide * T).sum(1, keepdims=True))
    H = np.cross(T, W)
    ang = np.linspace(0, 2 * math.pi, nseg, endpoint=False)
    cx = np.sign(np.cos(ang)) * np.abs(np.cos(ang)) ** 0.45
    cy = np.sign(np.sin(ang)) * np.abs(np.sin(ang)) ** 0.45
    ring = cx[None, :, None] * W[:, None, :] * width / 2 + cy[None, :, None] * H[:, None, :] * thick / 2
    V = (path[:, None, :] + ring).reshape(-1, 3)
    i = np.arange(n - 1)[:, None]
    j = np.arange(nseg)[None, :]
    j2 = (j + 1) % nseg
    a0, b0, c0, d0 = i * nseg + j, i * nseg + j2, (i + 1) * nseg + j2, (i + 1) * nseg + j
    F = np.concatenate([np.stack([a0, b0, c0], -1).reshape(-1, 3), np.stack([a0, c0, d0], -1).reshape(-1, 3)])
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    UV = np.stack([np.tile(ang / (2 * math.pi) * 2 * (width + thick), n), np.repeat(arc, nseg)], 1)
    V, F, _ = cap_tube(V, F, np.zeros_like(V), path, nseg)
    UV = np.concatenate([UV, [[0.0, 0.0], [0.0, arc[-1]]]])
    return V, F, vnormals(V, F), UV


def cat3(ms):
    """concatenate (V, F, N) meshes"""
    ms = [m for m in ms if m is not None and len(m[0])]
    if not ms:
        return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3))
    off, Vs, Fs, Ns = 0, [], [], []
    for V, F, N in (m[:3] for m in ms):
        Vs.append(V); Fs.append(F + off); Ns.append(N); off += len(V)  # noqa: E702
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)


# ============================================================================= fur helpers
def jit(rng, n, amt):
    """per-strand brightness jitter (n, 1)"""
    return 1.0 + (rng.random((n, 1)) - 0.5) * 2 * amt


def count(V, F, density, fur_scale=1.0):
    """strand count for a mesh at `density` roots per square metre (puppet metres)"""
    return max(60, int(density * tri_areas(V, F).sum() * fur_scale))


def fur(P, Nn, comb, L, col, seed, variants=3, **kw):
    """grow `variants` boil variants of one fur patch (sq.grow); defaults are the wolf's coarse clumped guard hair"""
    args = dict(K=7, lift=0.42, lift_tip=0.08, clump=0.55, clump_tip=0.62, frizz=0.08, boil=0.035, root_r=1.7e-4, tip_r=2.2e-5,
                gravity=(0, 0, -0.5))
    args.update(kw)
    if "clump_n" not in args:
        args["clump_n"] = max(20, len(P) // 40)
    out = []
    for v in range(variants):
        pts, rad = grow(P, Nn, comb, np.asarray(L, float) * np.ones(len(P)), variant=v, seed=seed, **args)
        out.append(Strands(pts, rad, col))
    return out


def patches(P, rng, n, amt):
    """blotchy brightness patches (n Voronoi cells), (N, 1)"""
    n = min(n, len(P))
    idx = sq._kd_assign(P, P[rng.choice(len(P), n, replace=False)])
    return (1.0 + (rng.random(n) - 0.5) * 2 * amt)[idx][:, None]


def grizzle(col, rng, pale, frac=0.18):
    """agouti guard hairs: a share of the strands pale-tipped (towards `pale`), a share black"""
    col = col.copy()
    r = rng.random(len(col))
    col[r < frac] = col[r < frac] * 0.45 + pale * 0.55
    col[r > 1 - frac * 0.6] *= 0.45
    return col


# ============================================================================= rig helpers
def T(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def R(m3):
    M = np.eye(4)
    M[:3, :3] = m3
    return M


def Rx(d):
    return R(rx(math.radians(d)))


def Ry(d):
    return R(ry(math.radians(d)))


def Rz(d):
    return R(rz(math.radians(d)))


def ik2(a, b, dx, h, elbow_back=True):
    """two segments a, b from a joint to a point dx ahead and h below it; absolute angles from straight down (+ = end back).
    elbow_back: the middle joint points back (front legs); False: it points forward (a hind leg's stifle)."""
    d = min(math.hypot(dx, h), a + b - 1e-5)
    th0 = math.atan2(-dx, h)
    al = math.acos(max(-1.0, min(1.0, (a * a + d * d - b * b) / (2 * a * d))))
    be = math.acos(max(-1.0, min(1.0, (b * b + d * d - a * a) / (2 * b * d))))
    if elbow_back:
        return math.degrees(th0 + al), math.degrees(th0 - be)
    return math.degrees(th0 - al), math.degrees(th0 + be)


def eye_rest(eye_dir, sign):
    """eye space (gaze +X, up +Z) -> head space, for the left (sign 1) or right (-1) eye"""
    x = np.asarray(eye_dir, float) * np.array([1.0, sign, 1.0])
    z = nrm(np.array([0.0, 0.0, 1.0]) - x * x[2])
    y = np.cross(z, x)
    return np.stack([x, y, z], 1)


# ============================================================================= common parts
def eye_part(r, mat):
    """a glass bead (eye space: gaze +X); the material draws iris and pupil from object coordinates"""
    V, F, N = star_mesh(sphere((0, 0, 0), r), (0, 0, 0), n=24, rmax=r * 2.5)
    return dict(mesh=(V, F, N), mat=mat)


def lid_part(r, upper, col, seed, mat, fur_scale=1.0, variants=3, th_deg=None, count_up=1600, count_lo=800, flen=0.0022):
    """furred shell over the top (upper) or bottom (lower) of an eye of radius r (eye space); the rig rotates it about eye-space Y
    to blink.  col: the lid fur colour (3,)."""
    R_ = r * 1.10
    n_th, n_ph = 18, 40
    th_max = math.radians(th_deg if th_deg is not None else (56 if upper else 52))
    th = np.linspace(0, th_max, n_th)
    ph = np.linspace(0, 2 * math.pi, n_ph, endpoint=False)
    Tt, Ph = np.meshgrid(th, ph, indexing="ij")
    out = np.stack([np.sin(Tt) * np.cos(Ph), np.sin(Tt) * np.sin(Ph), np.cos(Tt)], -1)
    if not upper:
        out[..., 2] *= -1
    V = (out * R_).reshape(-1, 3)
    Vi = (out * R_ * 0.93).reshape(-1, 3)
    nV = len(V)
    F = []
    for i in range(n_th - 1):
        for j in range(n_ph):
            a, b = i * n_ph + j, i * n_ph + (j + 1) % n_ph
            c, d = (i + 1) * n_ph + (j + 1) % n_ph, (i + 1) * n_ph + j
            if upper:
                F += [(a, d, c), (a, c, b), (nV + a, nV + b, nV + c), (nV + a, nV + c, nV + d)]
            else:
                F += [(a, b, c), (a, c, d), (nV + a, nV + c, nV + b), (nV + a, nV + d, nV + c)]
    i = n_th - 1
    for j in range(n_ph):
        a, b = i * n_ph + j, i * n_ph + (j + 1) % n_ph
        F += [(a, nV + b, b), (a, nV + a, nV + b)] if upper else [(a, b, nV + b), (a, nV + b, nV + a)]
    V = np.concatenate([V, Vi])
    F = np.array(F)
    part = dict(mesh=(V, F, nrm(V.copy())), mat=mat)
    rng = np.random.default_rng(seed + (6 if upper else 7))
    outerF = F[: (n_th - 1) * n_ph * 4]
    outerF = outerF[np.all(outerF < nV, axis=1)]
    P, _ti, _w = sample_surface(V, outerF, int((count_up if upper else count_lo) * fur_scale), rng)
    theta = np.arccos(np.clip(np.abs(P[:, 2]) / R_, -1, 1))
    P = P[theta < th_max - math.radians(10)]
    comb = np.tile(np.array([-0.3, 0.0, 1.0 if upper else -1.0]), (len(P), 1))
    cols = np.asarray(col, float) * jit(rng, len(P), 0.08)
    part["fur"] = fur(P, nrm(P), comb, flen, cols, seed + 8, variants=variants, K=4, lift=0.3, lift_tip=0.05, frizz=0.05,
                      boil=0.03, root_r=1.0e-4, tip_r=1.6e-5, clump=0.0, clump_tip=0.0, clump_n=0, gravity=None)
    return part


def tooth(base, tip, r0, bend=None, n=10):
    """a curved cone from base to tip (any frame): fangs, claws, horns' tips"""
    base, tip = np.asarray(base, float), np.asarray(tip, float)
    t = np.linspace(0, 1, n)
    P = base[None] + (tip - base)[None] * t[:, None]
    if bend is not None:
        P = P + np.asarray(bend)[None] * np.sin(np.pi * t)[:, None] * 0.5
    r = r0 * (1 - t) ** 0.8 + 0.0004
    V, F, N, _ = tube_mesh(P, r, nseg=10)
    return cap_tube(V, F, N, P, 10)


# ============================================================================= posing, caching, checks (M = the puppet module)
def xf(M4, V):
    return V @ M4[:3, :3].T + M4[:3, 3]


def posed_meshes(M, P, pose):
    """[(rig key, V, F, N, mat, uv)] in puppet space for a pose"""
    out = M.solve(pose)
    res = []
    for key, M4 in out.items():
        pk = M.PART_OF.get(key)
        part = P.get(pk) if pk else None
        if part is None or M4 is None:
            continue
        items = []
        if isinstance(part, tuple):
            items.append((getattr(M, "TUPLE_MAT", "tooth"), part, None))
        else:
            items.append((part["mat"], part["mesh"], part.get("uv")))
            for sub, mat in (("mouth", "mouth"), ("nose", getattr(M, "NOSE_MAT", "nose")), ("claws", "claw"),
                             ("patch", "burlap_patch"), ("stitches", "thread")):
                if part.get(sub) is not None and len(part[sub][0]):
                    items.append((mat, part[sub], part.get("patch_uv") if sub == "patch" else None))
        for mat, (V, F, N), uv in items:
            res.append((key, xf(M4, V), F, N @ M4[:3, :3].T, mat, uv))
    return res


def posed_fur(M, P, pose, variant=0):
    """all fur of a pose as one Strands in puppet space"""
    out = M.solve(pose)
    res = []
    for key, M4 in out.items():
        pk = M.PART_OF.get(key)
        part = P.get(pk) if pk else None
        if not isinstance(part, dict) or M4 is None or not part.get("fur"):
            continue
        s_ = part["fur"][variant % len(part["fur"])]
        res.append(Strands(s_.pts @ M4[:3, :3].T + M4[:3, 3], s_.rad, s_.col))
    return Strands.concat(res)


def cache_path(M, fur=True):
    return os.path.join(M.CACHE, f"{M.NAME}_{M.FUR_SCALE:g}{'' if fur else '_nofur'}.pkl")


def load(M, fur=True):
    """the module's parts from the cache, rebuilt when the module or this kit is newer than the cache"""
    path = cache_path(M, fur)
    newest = max(os.path.getmtime(M.__file__), os.path.getmtime(__file__))
    if os.path.exists(path) and os.path.getmtime(path) >= newest:
        with open(path, "rb") as fh:
            return pickle.load(fh)
    P = M.build(fur)
    os.makedirs(M.CACHE, exist_ok=True)
    with open(path, "wb") as fh:
        pickle.dump(P, fh, protocol=4)
    return P


def report(M, P, poses=None):
    """print each pose's box and the lowest z of the parts that should touch the ground (paws, feet, hooves, torso, tail)"""
    for name, pose in (poses or M.POSES).items():
        ms = posed_meshes(M, P, pose)
        A = np.concatenate([m[1] for m in ms])
        print(f"  {name}: box {np.round(A.min(0), 3)} .. {np.round(A.max(0), 3)}")
        low = {}
        for m in ms:
            if m[0].startswith(("paw", "foot", "hoof", "torso", "tail")):
                low[m[0]] = round(min(low.get(m[0], 9.0), float(m[1][:, 2].min())), 4)
        print("   lowest z:", low)


def fingerprint(M, P, poses=None):
    """sha256 prefix of the posed meshes: run before and after a refactor to prove the puppet did not change"""
    h = hashlib.sha256()
    for pose in (poses or M.POSES).values():
        for key, V, F, N, mat, uv in posed_meshes(M, P, pose):
            h.update(key.encode()); h.update(mat.encode())  # noqa: E702
            h.update(np.round(V, 9).tobytes()); h.update(np.asarray(F, np.int64).tobytes())  # noqa: E702
    return h.hexdigest()[:16]
