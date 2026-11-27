"""Scene-level effects for the claymation film: per-shot depth-of-field focus, clay-letter title, fade to/from black.

Module (see scene.py make_api): build(api) -> state, update(state, chans). Only active in STYLE 'clay' for the camera focus; the title and
fade work in both styles (POV-Ray did them in post.py).
Sources: not_yet/post.py (FADE_IN = 10 frames, fade channel: brightness k = 1 - (0.5 fd/0.6 | 0.5 + 0.5 (fd-0.6)/0.4), title alpha smooth(fd/0.6),
title 'Not Yet' cream (255,241,214) at 68% of the height), not_yet/anim.py (SHOTS table, snail_eyes_world, DOF focus point per shot target).
"""
import math

import bpy
import mathutils

FADE_IN = 10
TITLE_FONT = 'C:/Windows/Fonts/georgiaz.ttf'   # Georgia Bold Italic, as in post.py
SUB_FONT = 'C:/Windows/Fonts/georgiai.ttf'
SUBTITLE = 'a  little  clay  film'

# anim.py SHOTS: (start s, end s, name, aperture px @1080p, focus target)
SHOTS = [
    (0.0, 5.5, 'wide_arrive', 0.0, 'bloop'), (5.5, 11.0, 'plant', 2.5, 'bloop'), (11.0, 16.0, 'wait_1', 2.5, 'bloop'),
    (16.0, 18.5, 'snail_cut', 3.5, 'snail'), (18.5, 25.0, 'wait_2', 2.0, 'bloop'), (25.0, 33.0, 'timelapse', 3.2, 'bloop'),
    (33.0, 39.0, 'bloom', 2.5, 'both'), (39.0, 46.0, 'wake', 2.0, 'bloop'), (46.0, 55.0, 'together', 0.0, 'both'),
    (55.0, 60.0, 'title', 0.0, 'both'),
]


def _rx(v, d):
    a = math.radians(d); x, y, z = v
    return (x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a))


def _ry(v, d):
    a = math.radians(d); x, y, z = v
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


def _rz(v, d):
    a = math.radians(d); x, y, z = v
    return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)


def snail_eyes_world(r):
    """Midpoint between Sol's two eyes in POV world coordinates (anim.py snail_eyes_world, mirrors film.pov Snail())."""
    sy = max(0.4, 1 + r['snsq'])
    sxz = 1 / math.sqrt(sy)
    hy = 0.095 + 0.125 * r['snup']
    hz = -0.18 + 0.030 * r['snup']
    pts = []
    for s in (-1, 1):
        pitch = r['snstl'] if s < 0 else r['snstr']
        p = _rx(_rz((0.0, 0.168, 0.0), -s * 10.0), -pitch)
        p = (p[0] + s * 0.046, p[1] + 0.072, p[2] - 0.050)
        p = _rx(p, 30.0 * r['snup'])
        p = (p[0] * sxz, (p[1] + hy) * sy, (p[2] + hz) * sxz)
        p = _ry(p, r['snyaw'])
        pts.append((r['snx'] + p[0], p[1], r['snz'] + p[2]))
    return tuple((pts[0][i] + pts[1][i]) * 0.5 for i in range(3))


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _text_object(name, body, font_path, size, extrude, bevel):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 4
    try:
        cu.font = bpy.data.fonts.load(font_path)
        cu.font_bold = cu.font_italic = cu.font_bold_italic = cu.font
    except Exception as e:  # missing font: fall back to Blender's built-in one
        print("title font not loaded:", e, flush=True)
    obj = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _glow_clay(name, rgb):
    """Cream clay letters that stay readable in any light: Principled clay plus a strong emission of the same colour."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    pb = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lin = tuple(c ** 2.2 for c in rgb)
    pb.inputs["Base Color"].default_value = (lin[0], lin[1], lin[2], 1.0)
    pb.inputs["Roughness"].default_value = 0.55
    pb.inputs["Emission Color"].default_value = (lin[0], lin[1], lin[2], 1.0)
    pb.inputs["Emission Strength"].default_value = 0.85
    nt.links.new(pb.outputs["BSDF"], out_n.inputs["Surface"])
    return mat


def build(api):
    cam = bpy.data.objects['FilmCamera']
    st = dict(cam=cam, api=api)

    # ---- clay-letter title, parented to the camera so it sits at a fixed place on screen
    title_mat = _glow_clay("title_mat", (1.0, 0.945, 0.84))
    sub_mat = _glow_clay("title_sub_mat", (1.0, 0.89, 0.75))
    t = _text_object("title_not_yet", "Not Yet", TITLE_FONT, 1.0, 0.12, 0.025)
    t.data.materials.append(title_mat)
    s = _text_object("title_sub", SUBTITLE, SUB_FONT, 1.0, 0.05, 0.01)
    s.data.materials.append(sub_mat)
    for o in (t, s):
        o.parent = cam
        o.visible_shadow = False
        o.hide_render = True
    st['title'], st['sub'] = t, s

    # ---- black fade plane in front of the lens: opacity = 1 - k
    me = bpy.data.meshes.new("fade_plane")
    me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    fp = bpy.data.objects.new("fade_plane", me)
    bpy.context.scene.collection.objects.link(fp)
    fp.parent = cam
    fp.location = (0.0, 0.0, -0.45)
    fp.visible_shadow = False
    mat = bpy.data.materials.new("fade_mat")
    mat.use_nodes = True
    mat.surface_render_method = 'BLENDED'   # smooth alpha instead of dithered transparency (dither = visible grain at half opacity)
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    black = nt.nodes.new("ShaderNodeEmission")
    black.inputs["Color"].default_value = (0, 0, 0, 1)
    alpha = nt.nodes.new("ShaderNodeValue")
    mixs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha.outputs[0], mixs.inputs["Fac"])
    nt.links.new(clear.outputs[0], mixs.inputs[1])
    nt.links.new(black.outputs[0], mixs.inputs[2])
    nt.links.new(mixs.outputs[0], out_n.inputs[0])
    me.materials.append(mat)
    fp.hide_render = True
    st['fade_obj'], st['fade_alpha'] = fp, alpha
    return st


def _brightness(frame, fade):
    k = 1.0
    if frame <= FADE_IN:
        k = _smooth((frame - 1) / FADE_IN)
    k *= 1.0 - (0.5 * fade / 0.6 if fade <= 0.6 else 0.5 + 0.5 * (fade - 0.6) / 0.4)
    return k


def update(st, chans):
    api = st['api']
    cam = st['cam']
    frame = int(round(chans.get('frame', 1)))
    fade = chans.get('fade', 0.0)

    # ---- depth of field (clay only): focus point per shot target, f-stop from the shot's aperture (0 = wide shot: deep focus)
    if api.STYLE == 'clay':
        shot = int(round(chans.get('shot', 1))) - 1
        shot = max(0, min(len(SHOTS) - 1, shot))
        _, _, _, aper, target = SHOTS[shot]
        face = (chans['bx'], chans['by'] + 0.75, chans['bz'])
        eyes = snail_eyes_world(chans)
        pt = face if target == 'bloop' else eyes if target == 'snail' else tuple((a + b) * 0.5 for a, b in zip(face, eyes))
        campos = (chans['camx'], chans['camy'], chans['camz'])
        dist = max(0.3, math.dist(campos, pt))
        if aper > 0:
            cam.data.dof.focus_distance = dist
            cam.data.dof.aperture_fstop = 1.6        # shallow miniature depth of field
        else:                                        # wide shots (aperture 0 in the original): deep focus, keeps the title sharp
            cam.data.dof.focus_distance = max(5.0, dist)
            cam.data.dof.aperture_fstop = 11.0

    # ---- fade to / from black
    k = _brightness(frame, fade)
    fo = st['fade_obj']
    fo.hide_render = k >= 0.999
    st['fade_alpha'].outputs[0].default_value = 1.0 - k

    # ---- title (camera space, sized from the field of view so it keeps the same screen size)
    t, s = st['title'], st['sub']
    on = fade > 0.01
    t.hide_render = s.hide_render = not on
    if on:
        d = 2.5
        w = 2.0 * d * math.tan(math.radians(chans.get('fov', 44.0)) / 2.0)   # visible width at distance d
        h = w * 9.0 / 16.0
        pop = _smooth(fade / 0.45)
        pop = pop * (1.0 + 0.10 * math.sin(math.pi * min(1.0, fade / 0.45)))   # little overshoot: it pops
        t.location = (0.0, (0.5 - 0.68) * h, -d)
        t.scale = (0.40 * w / 3.6 * pop,) * 3          # "Not Yet" is about 3.6 units wide at size 1
        s.location = (0.0, (0.5 - 0.68 - 0.105) * h, -d)
        s.scale = (0.17 * w / 5.5 * pop,) * 3
