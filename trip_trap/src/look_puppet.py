"""Look-dev turnaround for any kit puppet (a module like wolfp.py, see puppet_kit.py) in EEVEE, on the goats' paper sweep and
three-light rig (look_goat.py): the same stage every time, so rounds compare.  The puppet turns; camera and lights stay.
blender -b --factory-startup -P look_puppet.py -- --module wolfp --out DIR [--pose <name in M.POSES>] [--extra JSON]
[--views tq,side,front,back,head,headside] [--res 960x720] [--samples 24] [--nofur] [--fur-shadow 0|1] [--tag _r3]
Writes <out>/<prefix><tag>_<pose>_<view>.png.  Close-ups: 16 spp, no fur shadows, a 1-spp warm-up frame first (driver resets).
Prints the posed box and the lowest point per ground part, so a pose that floats or sinks shows in the log.
Run it only through `bash trip_trap/puppet_render.sh turn ...` (pre-flight + the RAM/CPU guards)."""
import sys, os, time, math, argparse, json, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "D:/source/pov-ray/one_too_many/src")
import numpy as np
import bpy
import blib
import tmats
import puppet_kit as K
import puppet_bl
from thermal import Governor, mem_gb

ap = argparse.ArgumentParser()
ap.add_argument("--module", default="wolfp")
ap.add_argument("--out", default="D:/source/pov-ray/trip_trap/look/puppet")
ap.add_argument("--pose", default="sit")
ap.add_argument("--extra", default="", help="JSON dict merged into the pose")
ap.add_argument("--res", default="960x720")
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--views", default="tq,side,front,head")
ap.add_argument("--nofur", action="store_true")
ap.add_argument("--fur-shadow", type=int, default=1)
ap.add_argument("--tag", default="")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

t0 = time.time()
sc = blib.reset()
Wd, Hd = (int(v) for v in args.res.split("x"))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = Wd, Hd, 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_depth = "8"
ids = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"
for obj, k, v in ((sc.eevee, "taa_render_samples", args.samples), (sc.eevee, "use_shadows", True),
                  (sc.eevee, "shadow_ray_count", 2), (sc.eevee, "shadow_step_count", 6), (sc.eevee, "use_raytracing", True),
                  (sc.eevee, "ray_tracing_method", "SCREEN"), (sc.eevee, "use_fast_gi", True),
                  (sc.eevee, "fast_gi_method", "GLOBAL_ILLUMINATION"), (sc.render, "hair_type", "STRIP"),
                  (sc.render, "hair_subdiv", 0), (sc.eevee, "bokeh_max_size", 32.0), (sc.eevee, "shadow_resolution_scale", 0.5),
                  (sc.view_settings, "view_transform", "AgX"), (sc.view_settings, "look", "AgX - Punchy")):
    try:
        setattr(obj, k, v)
    except Exception as e:  # noqa
        print("skip", k, e)

M = importlib.import_module(args.module)
pup = puppet_bl.Puppet(M, fur=not args.nofur)
print("puppet built", round(time.time() - t0, 1), "s, mem (now, peak) GB", mem_gb(), flush=True)
pose = dict(M.POSES[args.pose])
if args.extra:
    pose.update(json.loads(args.extra))
K.report(M, pup.P, {args.pose: pose})
prefix = getattr(M, "PREFIX", M.NAME)

# paper sweep: floor + curved wall behind (one mesh), warm ochre
n = 40
ys = np.linspace(-2.0, 0.65, n)
prof = [(y, 0.0) for y in ys] + [(0.65 + 0.30 * math.sin(a), 0.30 - 0.30 * math.cos(a)) for a in np.linspace(0.1, math.pi / 2, 10)]
prof += [(0.95, z) for z in np.linspace(0.35, 2.0, 8)]
V, F = [], []
for i, (y, z) in enumerate(prof):
    for x in (-2.5, 2.5):
        V.append((x, y, z))
for i in range(len(prof) - 1):
    a, b = 2 * i, 2 * i + 1
    F += [(a, b, b + 2), (a, b + 2, a + 2)]
blib.mesh_obj("sweep", np.array(V), np.array(F), mat=tmats.get("backdrop"), smooth=True)

blib.area_light("key", (-0.80, -1.10, 1.00), (0.0, 0.0, 0.22), 0.60, 60.0, color=(1.0, 0.86, 0.68))
blib.area_light("fill", (1.10, -0.80, 0.40), (0.0, 0.0, 0.20), 1.00, 10.0, color=(0.95, 0.82, 0.68))
blib.area_light("rim", (0.50, 0.80, 0.65), (0.0, 0.0, 0.25), 0.35, 30.0, color=(1.0, 0.78, 0.52))
w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.030, 0.020, 0.012, 1)
sc.world = w
cam = blib.camera("cam", lens=50, fstop=8.0)
sc.camera = cam
if not args.fur_shadow:
    for f in [o for o in bpy.data.objects if o.type == "CURVES"]:
        f.visible_shadow = False

VIEWS = {"front": dict(yaw=-90.0), "tq": dict(yaw=-38.0), "side": dict(yaw=0.0), "back": dict(yaw=142.0),
         "head": dict(yaw=-32.0, head=True), "headside": dict(yaw=-4.0, head=True)}
os.makedirs(args.out, exist_ok=True)
gov = Governor(log=lambda m: print(m, flush=True), stop_file=os.path.join(args.out, "STOP"))
t_start, waited = gov.cool_down()
print(f"GPU at start {t_start} C (waited {waited:.0f} s)", flush=True)
views = args.views.split(",")
for i, name in enumerate(views):
    v = VIEWS[name]
    p = dict(pose, yaw=v["yaw"])
    out = pup.apply(p, variant=i % 3)
    bpy.context.view_layer.update()
    allV = np.concatenate([np.array([o.matrix_world @ vv.co for vv in o.data.vertices]) for o in pup.ob.values()
                           if o.type == "MESH" and not o.name.startswith(prefix + "_tail")])
    lo, hi = allV.min(0), allV.max(0)
    ctr = (lo + hi) / 2
    hd = np.asarray(out[getattr(M, "HEAD_KEY", "head")])
    hc = hd[:3, 3] + hd[:3, :3] @ np.asarray(getattr(M, "HEAD_FOCUS", (0.09, 0.0, 0.0)), float)
    if v.get("head"):
        eye = (hc[0] + 0.05, hc[1] - 0.52, hc[2] + 0.03)
        tgt = (hc[0] + 0.01, hc[1], hc[2] - 0.01)
        lens, fst = 60, 5.6
    else:
        size = max(hi[0] - lo[0], hi[2] - lo[2], 0.30)
        dist = size * 1.85 / (2 * math.tan(math.atan(18 / 50)))
        eye = (ctr[0], ctr[1] - dist, ctr[2] + 0.10)
        tgt = (ctr[0], ctr[1], ctr[2] - 0.01)
        lens, fst = 50, 8.0
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = fst
    blib.look_at(cam, eye, tgt)
    cam.data.dof.focus_distance = float(np.linalg.norm(np.asarray(eye) - (hc if v.get("head") else np.asarray(tgt))))
    close = bool(v.get("head"))                    # TDR back-off for fur close-ups: 16 spp, no fur shadows, a warm-up frame first
    sc.eevee.taa_render_samples = min(args.samples, 16) if close else args.samples
    for f in [o for o in bpy.data.objects if o.type == "CURVES"]:
        f.visible_shadow = bool(args.fur_shadow) and not close
    if close:
        sc.render.resolution_percentage, keep_spp = 20, sc.eevee.taa_render_samples
        sc.eevee.taa_render_samples = 1
        sc.render.filepath = os.path.join(args.out, "_warmup.png")
        bpy.ops.render.render(write_still=True)
        sc.render.resolution_percentage, sc.eevee.taa_render_samples = 100, keep_spp
        time.sleep(2.0)
    path = os.path.join(args.out, f"{prefix}{args.tag}_{args.pose}_{name}.png")
    sc.render.filepath = path[:-4] + ".part.png"
    tf = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(path[:-4] + ".part.png", path)
    print(f"view {name} {time.time() - tf:.1f} s, mem (now, peak) GB {mem_gb()}", flush=True)
    if i < len(views) - 1:
        gov.after_frame(time.time() - tf)
print("DONE", round(time.time() - t0, 1), "s,", gov.summary(), flush=True)
