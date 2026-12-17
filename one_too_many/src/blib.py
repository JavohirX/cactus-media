"""Blender helpers: meshes / hair curves from numpy, Cycles setup.  Materials live in mats.py."""
import math
import bpy
import numpy as np
from mathutils import Matrix


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    return sc


def M(m4):
    return Matrix([list(r) for r in np.asarray(m4, float)])


def mesh_obj(name, V, F, N=None, mat=None, uv=None, coll=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V, float).tolist(), [], np.asarray(F, int).tolist())
    me.validate(clean_customdata=False)
    if smooth:
        me.shade_smooth()
    if N is not None and len(N) == len(me.vertices):
        try:
            me.normals_split_custom_set_from_vertices([tuple(n) for n in np.asarray(N, float)])
        except Exception as e:  # noqa
            print("custom normals failed", name, e)
    if uv is not None:
        lay = me.uv_layers.new(name="UVMap")
        F = np.asarray(F, int)
        lay.data.foreach_set("uv", np.asarray(uv, np.float32)[F.ravel()].ravel())
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    return ob


def set_mesh_verts(ob, V):
    ob.data.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
    ob.data.update()


def curves_data(name, strands, mat=None):
    N, K = strands.pts.shape[:2]
    cv = bpy.data.hair_curves.new(name)
    cv.add_curves([K] * N)
    cv.position_data.foreach_set("vector", strands.pts.astype(np.float32).ravel())
    r = cv.attributes.get("radius") or cv.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", strands.rad.astype(np.float32).ravel())
    c = cv.attributes.new("fcol", "FLOAT_COLOR", "CURVE")
    col = np.concatenate([strands.col, np.ones((N, 1))], 1).astype(np.float32)
    c.data.foreach_set("color", col.ravel())
    if mat is not None:
        cv.materials.append(mat)
    return cv


def curves_obj(name, variants, mat=None, coll=None, parent=None):
    """variants: list of Strands (boil variants). Returns object; ob['variants'] names the datablocks."""
    datas = [curves_data(f"{name}_v{i}", s, mat) for i, s in enumerate(variants)]
    ob = bpy.data.objects.new(name, datas[0])
    (coll or bpy.context.scene.collection).objects.link(ob)
    ob["variants"] = [d.name for d in datas]
    if parent is not None:
        ob.parent = parent
    return ob


def set_variant(ob, k):
    names = ob.get("variants")
    if names:
        ob.data = bpy.data.hair_curves[names[k % len(names)]]


def look_at(cam_ob, eye, target, up=(0, 0, 1), roll=0.0):
    eye = np.asarray(eye, float)
    f = np.asarray(target, float) - eye
    f /= np.linalg.norm(f)
    upv = np.asarray(up, float)
    r = np.cross(f, upv)
    if np.linalg.norm(r) < 1e-6:
        r = np.cross(f, (0, 1, 0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        r, u = r * c + u * s, -r * s + u * c
    R = np.stack([r, u, -f], 1)   # camera looks down -Z, up +Y
    m = np.eye(4)
    m[:3, :3] = R
    m[:3, 3] = eye
    cam_ob.matrix_world = M(m)


def cycles(sc, samples=64, res=(960, 520), gpu=True, denoise=True, exposure=0.0, look="AgX - Punchy"):
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    if gpu:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                ok = False
                for d in prefs.devices:
                    d.use = d.type == dev_type
                    ok = ok or d.use
                if ok:
                    break
            except Exception as e:  # noqa
                print("device", dev_type, e)
        cy.device = "GPU"
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.use_denoising = denoise
    try:
        cy.denoiser = "OPTIX" if gpu else "OPENIMAGEDENOISE"
    except Exception:
        cy.denoiser = "OPENIMAGEDENOISE"
    cy.max_bounces = 8
    cy.diffuse_bounces = 3
    cy.glossy_bounces = 3
    cy.transmission_bounces = 6
    cy.transparent_max_bounces = 8
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.sample_clamp_indirect = 6.0
    sc.cycles_curves.shape = "THICK"
    sc.cycles_curves.subdivisions = 2
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = look
    except Exception as e:  # noqa
        print("look", e)
    sc.view_settings.exposure = exposure
    sc.render.film_transparent = False


def area_light(name, loc, target, size, power, color=(1, 1, 1), size_y=None, spread=180, coll=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = power
    ld.color = color
    ld.shape = "RECTANGLE" if size_y else "SQUARE"
    ld.size = size
    if size_y:
        ld.size_y = size_y
    ld.spread = math.radians(spread)
    ob = bpy.data.objects.new(name, ld)
    (coll or bpy.context.scene.collection).objects.link(ob)
    look_at(ob, loc, target)
    return ob


def point_light(name, loc, power, radius=0.01, color=(1, 1, 1), coll=None):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = power
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def spot_light(name, loc, target, power, angle_deg, blend=0.3, radius=0.01, color=(1, 1, 1), coll=None):
    ld = bpy.data.lights.new(name, "SPOT")
    ld.energy = power
    ld.color = color
    ld.spot_size = math.radians(angle_deg)
    ld.spot_blend = blend
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    (coll or bpy.context.scene.collection).objects.link(ob)
    look_at(ob, loc, target)
    return ob


def camera(name, lens=50, sensor=36.0, fstop=None, focus=None, coll=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = sensor
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.005
    cd.clip_end = 50
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.aperture_blades = 7
        if focus is not None:
            cd.dof.focus_distance = focus
    ob = bpy.data.objects.new(name, cd)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob
