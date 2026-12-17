"""Geometry kernel for 'One Too Many' (runs inside Blender's Python: numpy + mathutils only).

* SDF modelling: ellipsoids, capsules, round cones, smooth union / subtraction.
* star_mesh(): meshes a star-shaped SDF by projecting a cube-sphere onto the surface (sphere tracing along rays from a centre).
* fur(): grows strands (roots sampled by area) combed along a direction field, clumped (Voronoi clumps), frizzed, with a
  per-variant "boil" (the ripple stop-motion fur gets when animators touch it between frames).
Everything is deterministic (seeded) so Blender and the POV-Ray export see the same geometry.
"""
import math
import numpy as np

# ----------------------------------------------------------------------------- small maths
def nrm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def eul(x=0.0, y=0.0, z=0.0):
    """XYZ euler (radians) -> 3x3, applied X first."""
    return rz(z) @ ry(y) @ rx(x)


def mat4(R=None, t=(0, 0, 0), s=1.0):
    M = np.eye(4)
    R = np.eye(3) if R is None else np.asarray(R, float)
    M[:3, :3] = R * s
    M[:3, 3] = t
    return M


def xform(M, P):
    return P @ M[:3, :3].T + M[:3, 3]


# ----------------------------------------------------------------------------- SDF primitives
def ellipsoid(c, r, R=None):
    c = np.asarray(c, float)
    r = np.asarray(r, float)
    R = None if R is None else np.asarray(R, float)

    def f(P):
        p = P - c
        if R is not None:
            p = p @ R            # world -> local (R maps local -> world)
        k0 = np.linalg.norm(p / r, axis=-1)
        k1 = np.linalg.norm(p / (r * r), axis=-1)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-12)
    return f


def sphere(c, r):
    c = np.asarray(c, float)
    return lambda P: np.linalg.norm(P - c, axis=-1) - r


def capsule(a, b, r1, r2=None):
    """Round cone approximation: radius lerps from r1 at a to r2 at b."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    r2 = r1 if r2 is None else r2
    ba = b - a
    bb = float(ba @ ba)

    def f(P):
        pa = P - a
        h = np.clip((pa @ ba) / bb, 0.0, 1.0)
        return np.linalg.norm(pa - h[:, None] * ba, axis=-1) - (r1 + (r2 - r1) * h)
    return f


def rbox(c, h, r, R=None):
    """Rounded box: centre c, half sizes h (outer), corner radius r."""
    c = np.asarray(c, float)
    h = np.asarray(h, float) - r
    R = None if R is None else np.asarray(R, float)

    def f(P):
        p = P - c
        if R is not None:
            p = p @ R
        q = np.abs(p) - h
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0) - r
    return f


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def union(fs, k):
    def f(P):
        d = fs[0](P)
        for g in fs[1:]:
            d = smin(d, g(P), k)
        return d
    return f


def subtract(f, g, k):
    """f minus g, smooth."""
    return lambda P: -smin(-f(P), g(P), k)


def warp(f, fn):
    """Evaluate f at fn(P) (domain warp; fn must be gentle so the SDF stays a usable bound)."""
    return lambda P: f(fn(P))


def grad(f, P, e=2e-5):
    g = np.zeros_like(P)
    for i in range(3):
        d = np.zeros(3)
        d[i] = e
        g[:, i] = f(P + d) - f(P - d)
    return nrm(g)


# ----------------------------------------------------------------------------- star-shaped mesher
def _cube_sphere(n):
    """Unit-sphere directions on a cube-sphere grid (n x n quads per face), shared vertices, outward triangles."""
    t = np.tan(np.linspace(-1, 1, n + 1) * math.pi / 4)
    U, V = np.meshgrid(t, t, indexing="ij")
    faces_def = [  # (normal, e1, e2) with e1 x e2 = normal (outward winding)
        ((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
        ((0, 1, 0), (0, 0, 1), (1, 0, 0)), ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
        ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0)),
    ]
    P, F = [], []
    base = 0
    idx = np.arange((n + 1) * (n + 1)).reshape(n + 1, n + 1)
    a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    for nn, e1, e2 in faces_def:
        nn, e1, e2 = (np.array(v, float) for v in (nn, e1, e2))
        pts = nn + U[..., None] * e1 + V[..., None] * e2
        P.append(pts.reshape(-1, 3))
        F.append(np.stack([a, b, c], 1) + base)
        F.append(np.stack([a, c, d], 1) + base)
        base += (n + 1) * (n + 1)
    P = nrm(np.concatenate(P))
    F = np.concatenate(F)
    key = np.round(P * 1e6).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    P = P[first]
    F = inv[F]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    return P, F[ok]


def star_mesh(f, center, n=64, rmax=0.2, iters=90):
    """Mesh a star-shaped SDF: rays from `center`, sphere-traced from outside inwards. Returns V, F, N."""
    D, F = _cube_sphere(n)
    c = np.asarray(center, float)
    t = np.full(len(D), rmax)
    for _ in range(iters):
        d = f(c + D * t[:, None])
        t = t - np.clip(d, -rmax * 0.05, None) * 0.85
        t = np.clip(t, 1e-5, rmax)
    # refine by bisection on sign
    lo = t - 2e-4
    hi = t + 2e-4
    for _ in range(14):
        m = 0.5 * (lo + hi)
        inside = f(c + D * m[:, None]) < 0
        lo = np.where(inside, m, lo)
        hi = np.where(inside, hi, m)
    V = c + D * (0.5 * (lo + hi))[:, None]
    N = grad(f, V)
    return V, F, N


def tri_areas(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def sample_surface(V, F, count, rng, keep=None):
    """Area-uniform random points. Returns P (count,3), tri index, barycentrics."""
    A = tri_areas(V, F)
    p = A / A.sum()
    ti = rng.choice(len(F), size=count, p=p)
    r1 = np.sqrt(rng.random(count))
    r2 = rng.random(count)
    w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    P = (V[F[ti]] * w[:, :, None]).sum(1)
    return P, ti, w


# ----------------------------------------------------------------------------- fur
class Strands:
    """N strands x K points. pts (N,K,3) local coords, rad (N,K), col (N,3) linear RGB, part name."""

    def __init__(self, pts, rad, col):
        self.pts = pts
        self.rad = rad
        self.col = col

    @staticmethod
    def concat(lst):
        lst = [s for s in lst if s is not None and len(s.pts)]
        K = max(s.pts.shape[1] for s in lst)
        out = []
        for s in lst:
            if s.pts.shape[1] != K:  # resample to K points
                s = resample(s, K)
            out.append(s)
        return Strands(np.concatenate([s.pts for s in out]), np.concatenate([s.rad for s in out]),
                       np.concatenate([s.col for s in out]))


def resample(s, K):
    k0 = s.pts.shape[1]
    x0 = np.linspace(0, 1, k0)
    x1 = np.linspace(0, 1, K)
    pts = np.stack([np.stack([np.interp(x1, x0, s.pts[:, :, j][i]) for j in range(3)], -1) for i in range(len(s.pts))])
    rad = np.stack([np.interp(x1, x0, r) for r in s.rad])
    return Strands(pts, rad, s.col)


def _kd_assign(points, centers):
    from mathutils.kdtree import KDTree
    kd = KDTree(len(centers))
    for i, c in enumerate(centers):
        kd.insert(c, i)
    kd.balance()
    return np.array([kd.find(p)[1] for p in points], int)


def grow(roots, normals, comb, length, *, K=6, lift=0.35, lift_tip=0.05, root_r=1.2e-4, tip_r=1.5e-5,
         clump_n=0, clump=0.0, clump_tip=0.0, frizz=0.0, boil=0.0, variant=0, seed=1, gravity=None, sdf=None):
    """Build strand points.
    roots/normals/comb (N,3); length (N,).  Each strand starts at angle `lift` (blend normal vs comb) and lays down to
    `lift_tip` at its tip.  Clumps: clump_n Voronoi centres, `clump` = shape follow, `clump_tip` = tip convergence.
    `boil`: per-clump tip offset (fraction of length), different for every `variant` (stop-motion fur ripple).
    `sdf` (optional): points inside the body are pushed out (keeps strands from sinking into the skin)."""
    rng = np.random.default_rng(seed)
    N = len(roots)
    n = nrm(normals)
    t = comb - n * (comb * n).sum(1, keepdims=True)
    t = nrm(t + 1e-9)
    s = np.linspace(0, 1, K)
    # per strand random variation
    L = length * (0.8 + 0.4 * rng.random(N))
    lifts = lift * (0.75 + 0.5 * rng.random(N))
    side = nrm(np.cross(n, t))
    twist = (rng.random(N) - 0.5) * 0.5
    t = nrm(t + side * twist[:, None])
    pts = np.zeros((N, K, 3))
    pts[:, 0] = roots
    seg = L / (K - 1)
    for i in range(1, K):
        u = s[i - 1]
        lam = lifts * (1 - u) + lift_tip * u
        d = nrm(n * lam[:, None] + t * (1 - lam)[:, None])
        if gravity is not None:
            d = nrm(d + np.asarray(gravity)[None] * u)
        pts[:, i] = pts[:, i - 1] + d * seg[:, None]
    # clumping
    if clump_n and (clump > 0 or clump_tip > 0):
        ci = rng.choice(N, size=min(clump_n, N), replace=False)
        cid = _kd_assign(roots, roots[ci])
        G = pts[ci][cid]                    # guide strand per strand
        rel = pts - pts[:, :1]
        grel = G - G[:, :1]
        w = (s ** 1.2)[None, :, None]
        pts = pts + clump * w * (grel - rel)
        wt = (s ** 2.0)[None, :, None]
        pts = pts + clump_tip * wt * (G[:, :1] - pts[:, :1])
        if boil > 0:
            rb = np.random.default_rng(seed * 7919 + variant * 104729)
            off = rb.normal(size=(len(ci), 3))
            off = off[cid] * (L * boil)[:, None]
            pts = pts + (s ** 1.5)[None, :, None] * off[:, None, :]
    elif boil > 0:
        rb = np.random.default_rng(seed * 7919 + variant * 104729)
        off = rb.normal(size=(N, 3)) * (L * boil)[:, None]
        pts = pts + (s ** 1.5)[None, :, None] * off[:, None, :]
    if frizz > 0:
        fz = rng.normal(size=(N, K, 3)) * (L * frizz)[:, None, None] * (s ** 1.3)[None, :, None]
        pts = pts + fz
    if sdf is not None:  # push sunk points back out to a small offset above the skin
        flat = pts[:, 1:].reshape(-1, 3)
        d = sdf(flat)
        bad = d < 2e-4
        if bad.any():
            g = grad(sdf, flat[bad])
            flat[bad] += g * (2e-4 - d[bad])[:, None]
        pts[:, 1:] = flat.reshape(N, K - 1, 3)
    rad = (root_r + (tip_r - root_r) * s[None, :] ** 0.8) * np.ones((N, 1))
    return pts, rad


def srgb(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
