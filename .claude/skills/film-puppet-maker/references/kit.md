# The puppet kit (how a puppet module is built)

Files (all in `trip_trap/src/`):
- `puppet_kit.py`: pure numpy. Geometry helpers copied verbatim from `goat.py`, plus fur, rig, common parts, posing, cache and
  checks. The SDF modelling, star mesher and fur grower are One Too Many's `one_too_many/src/sq.py`.
- `puppet_bl.py`: `Puppet(M, coll, variants, fur, parent, base)` builds any module in Blender, one object per rig key;
  `apply(pose, variant)`; `objects()`.
- `look_puppet.py`: the turnaround stage (the goats' paper sweep, key/fill/rim). Run it only through `puppet_render.sh turn`.
- Worked example: `wolfp.py` + `wolf_mats.py` (+ `wolf_puppet.py`, a 6-line subclass that the camp scene imports).

## The module contract
A puppet module `<name>p.py` defines:

| name | what |
|---|---|
| `NAME` | cache file stem (`build/parts/<NAME>_<FUR_SCALE>[_nofur].pkl`) |
| `PREFIX` | Blender object name prefix (optional, default NAME) |
| `CACHE`, `FUR_SCALE`, `VARIANTS` | cache dir, fur density scale (env, for quick tests), boil variants (3) |
| `MATS` | the materials module's name; it has `get(key)` returning a Blender material, incl. `"fur"` |
| `POSES` | `{"stand": {}, "sit": {...}}`: the named poses the turnaround and the checks use |
| `HEAD_KEY`, `HEAD_FOCUS` | rig key of the head and a head-space point the close-up camera aims at |
| `TUPLE_MAT`, `NOSE_MAT` | material for bare (V,F,N) parts (teeth), for the `nose` sub-mesh |
| `PART_OF` | `{rig key: part name}`: left/right keys share one part (`"eyeL": "eye", "eyeR": "eye"`) |
| `build(fur=True)` | `{part: dict(mesh=(V,F,N), mat=key, fur=[Strands]*VARIANTS, uv=?, mouth/nose/claws/stitches/patch=?)}` or a bare `(V,F,N)` |
| `solve(pose)` | `{rig key: 4x4}` in puppet space; missing pose keys fall back to the defaults |
| `load(fur)` | `return K.load(sys.modules[__name__], fur)` |

Conventions: puppet metres, Z up, the puppet faces +X, origin on the ground under the pelvis, left = +Y. Each part is
modelled in its own joint space (the joint at the origin), so `solve()` only composes rotations and offsets.
`__main__` builds, writes the cache, prints `K.report` (box + lowest z per ground part for every pose) and
`K.fingerprint`. Run `python -I trip_trap/src/<name>p.py --nofur` (about 1.5 min for the wolf) or without `--nofur` (about 2 min).

## Rotation signs (sq.py): check them on a bare render before trusting a rig
- `ry(a)` maps X to (cos a, 0, -sin a): positive = nose DOWN.
- A segment hanging along -Z under `Ry(a)` ends at (-sin a, 0, -cos a)·L: positive a swings the end BACK.
- The wolf: jaw opens with `Ry(+26 * jaw)`; the tail segment points -X under `Ry(tp)`, so tp + = up.
- `K.ik2(a, b, dx, h, elbow_back)`: absolute angles from straight down; `elbow_back=True` for front legs, False for a
  hind leg's stifle (forward). The wolf's hind leg fixes the metatarsus angle and solves thigh + shin.

## Building blocks
- Shapes: `sq.ellipsoid(c, r, R=None)`, `sq.sphere(c, r)`, `sq.capsule(a, b, r1, r2)`, `sq.smin(a, b, k)` and
  `sq.union(fs, k)` (smooth unions), `sq.subtract(f, g, k)`, `sq.warp(f, fn)`. Mesh with
  `star_mesh(sdf, centre, n, rmax)`: it works only for shapes that are star-shaped from `centre` (every ray from the centre
  leaves once). Hooks, deep folds and limbs bent back produce spikes: split them into parts or use `K.tube_mesh` along a
  `K.spline` path, capped with `K.cap_tube`.
- Cloth: an offset shell of the body, cut with `K.clip_mesh(V, F, N, g)` on a scalar field g (smooth cut edges); a ragged
  hem = noise in g; frayed threads = `K.tube_open` strands along the hem; patches with `K.split_mesh`; stitches as tubes.
  Remove fur under cloth with a coverage test (`vest_covers` in wolfp.py).
- Fur: `sample_surface(V, F, count, rng)` roots, `K.count(V, F, density, FUR_SCALE)` for n, then `K.fur(P, N, comb, L, col, seed,
  variants=VARIANTS, **kw)` (defaults: the wolf's coarse clumped guard hair). Colour per strand: base map x `K.jit`
  x `K.patches` (mange, blotches) then `K.grizzle` (agouti tips). Comb = a direction field (back along the body, down the
  legs, out from the face). Fur on a neck or limb should be sampled on a tube that overlaps the neighbour part, or the seam
  shows bald.
- Eyes: `K.eye_part(r, mat)` (bead; the material draws iris and pupil), `K.lid_part(...)` furred lids that rotate to blink.
  Seat the eye so its surface sits about 0.45 r inside the head (wolfp `_seat_eyes`), or it bulges or vanishes.
- Teeth and claws: `K.tooth(base, tip, r0, bend)`; group them as one bare `(V,F,N)` part on the jaw or head.

## Cache and checks
- `K.load` rebuilds when the module or the kit is newer than the cache. It does NOT see changes in `sq.py` or the
  materials module (materials are not cached anyway).
- Refactors and kit edits: `K.fingerprint(M, P)` before and after must match (the wolf's no-fur fingerprint is
  `6386e329cddaadd0`; a kit edit must keep it).
- The wolf costs ~493k strands (2 min build, ~25 s for two turnaround views at 960x720, peak RAM ~2.2 GB in Blender).

## In a scene (Trip-Trap)
See `_wolf()` in `open_s10.py`: `base = T(pos) @ Rz(yaw) @ scale(k * 4.35)` (4.35 set units per puppet metre), parented to the
set, objects added to the shot's visibility list, then a printed fit check (box, headroom against the vault, distance to the
nearest prop). Constants in the scene file are env-switchable (`TT_WOLF_KIND`, `TT_WOLF_K`) so earlier takes stay reachable.
