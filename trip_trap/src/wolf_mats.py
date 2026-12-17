"""Materials for the wolf puppet (wolfp.py), EEVEE.  get(key) builds once and caches.  Fur uses tmats' 'fur' (strand colours)."""
import os
import bpy  # noqa: F401
import tmats
from mats import NT

_cache = {}
EYE_GLOW = float(os.environ.get("TT_WOLF_EYE", "0.8"))      # the amber iris's own light (a glint in the dark under the bridge)


def get(key):
    if key in _cache:
        return _cache[key]
    if key in ("fur", "tooth", "hoof"):
        m = tmats.get(key)
    else:
        m = globals()["m_" + key]()
    _cache[key] = m
    return m


def m_wolf_skin():
    t = NT("wolf_skin")
    nz = t.noise(700.0, 3.0)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.35, 0.65), (0.020, 0.018, 0.017), (0.040, 0.035, 0.031))
    return t.surface(t.principled(c, 0.8).outputs[0])


def m_wolf_nose():
    """black leather: pebbled, damp"""
    t = NT("wolf_nose")
    nz = t.noise(5200.0, 4.0, 0.6)
    bn = t.bump(nz.outputs["Fac"], 0.6, 0.0002)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.3, 0.7), (0.006, 0.005, 0.005), (0.020, 0.017, 0.016))
    b = t.principled(c, 0.30, Normal=bn, **{"Coat Weight": 0.5, "Coat Roughness": 0.15})
    return t.surface(b.outputs[0])


def m_mouth():
    """inside of a predator's mouth: dark wet red-brown gums, darker deep inside"""
    t = NT("wolf_mouth")
    nz = t.noise(900.0, 3.0, 0.6)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.3, 0.7), (0.050, 0.010, 0.009), (0.110, 0.024, 0.020))
    b = t.principled(c, 0.30, **{"Coat Weight": 0.7, "Coat Roughness": 0.10, "Subsurface Weight": 0.15})
    return t.surface(b.outputs[0])


def m_claw():
    """dark horn, glossy at the tip, lighter at the root"""
    t = NT("wolf_claw")
    nz = t.noise(3000.0, 4.0, 0.6)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.3, 0.7), (0.010, 0.009, 0.008), (0.045, 0.038, 0.030))
    b = t.principled(c, 0.30, **{"Coat Weight": 0.4, "Coat Roughness": 0.12})
    return t.surface(b.outputs[0])


def m_wolf_ear():
    """the ear skin: outer side coat-dark, the inner cup a dusky pink-grey (object-space normal decides; cup faces -Y)"""
    t = NT("wolf_ear")
    geo = t.n("ShaderNodeNewGeometry")
    vt = t.n("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT")
    t.link(geo.outputs["Normal"], vt.inputs[0])
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(vt.outputs[0], sep.inputs[0])
    c = t.mix(t.maprange(sep.outputs["Y"], 0.1, -0.5), (0.030, 0.026, 0.024), (0.16, 0.085, 0.075))
    b = t.principled(c, 0.6, **{"Subsurface Weight": 0.3, "Subsurface Scale": 0.002})
    return t.surface(b.outputs[0])


def m_wolf_eye():
    """eye space: gaze +X.  A wolf's eye shows almost no white: a big amber-yellow iris (60 deg cap) with radial streaks, a
    dark limbal ring, a round black pupil; glass coat for the catchlight.  The iris glows a little (TT_WOLF_EYE)."""
    t = NT("wolf_eye")
    co = t.coords("Object")
    nv = t.n("ShaderNodeVectorMath", operation="NORMALIZE")
    t.link(co, nv.inputs[0])
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(nv.outputs[0], sep.inputs[0])
    X, Y, Z = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
    front = t.maprange(X, 0.20, 0.40)
    iris = t.math("MULTIPLY", t.maprange(X, 0.48, 0.52), front)
    r = t.math("SQRT", t.math("ADD", t.math("MULTIPLY", Y, Y), t.math("MULTIPLY", Z, Z)))
    pupil = t.math("MULTIPLY", t.maprange(r, 0.30, 0.27), front)
    ang = t.math("ARCTAN2", Z, Y)
    cmb = t.n("ShaderNodeCombineXYZ")
    t.link(t.math("MULTIPLY", ang, 9.0), cmb.inputs[0])
    t.link(t.math("MULTIPLY", r, 3.0), cmb.inputs[1])
    streak = t.noise(2.0, 4.0, 0.6, vec=cmb.outputs[0])
    irc = t.mix(t.maprange(r, 0.28, 0.80), (0.80, 0.52, 0.06), (0.55, 0.22, 0.015))
    irc = t.mix(t.maprange(streak.outputs["Fac"], 0.62, 0.38), irc, (0.55, 0.55, 0.55), blend="MULTIPLY")
    limbal = t.maprange(X, 0.56, 0.50)
    irc = t.mix(t.math("MULTIPLY", limbal, 0.85), irc, (0.06, 0.03, 0.008))
    white = (0.20, 0.16, 0.10)
    c = t.mix(iris, white, irc)
    c = t.mix(pupil, c, (0.003, 0.002, 0.002))
    glow = t.math("MULTIPLY", t.math("MULTIPLY", iris, t.math("SUBTRACT", 1.0, pupil)), EYE_GLOW)
    b = t.principled(c, 0.35, **{"Coat Weight": 1.0, "Coat Roughness": 0.03, "Coat IOR": 1.5,
                                 "Emission Color": (1.0, 0.55, 0.10, 1.0), "Emission Strength": glow})
    return t.surface(b.outputs[0])


def _sacking(name, base, dark, pitch=0.0016):
    """coarse plain-weave jute: UV in metres; warp and weft threads `pitch` apart, slubby, with water stains"""
    t = NT(name)
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    k = 3.14159 / pitch
    wu = t.math("SINE", t.math("MULTIPLY", u, k))
    wv = t.math("SINE", t.math("MULTIPLY", v, k))
    over = t.math("MULTIPLY", wu, wv)                      # + where the warp is on top, - where the weft is
    tu = t.math("ABSOLUTE", wu)
    tv = t.math("ABSOLUTE", wv)
    h = t.math("MAXIMUM", t.math("MULTIPLY", tu, t.maprange(over, -0.2, 0.2)), t.math("MULTIPLY", tv, t.maprange(over, 0.2, -0.2)))
    gap = t.maprange(t.math("MAXIMUM", tu, tv), 0.25, 0.55)  # the holes between threads
    slub = t.noise(900.0, 3.0, 0.6)
    h = t.math("MULTIPLY_ADD", slub.outputs["Fac"], 0.35, h)
    bn = t.bump(h, 1.0, 0.0009)
    stain = t.noise(18.0, 4.0, 0.62)
    c = t.mix(t.maprange(slub.outputs["Fac"], 0.3, 0.7), tuple(x * 0.75 for x in base), base)
    c = t.mix(t.maprange(stain.outputs["Fac"], 0.50, 0.68), c, dark)
    c = t.mix(t.math("SUBTRACT", 1.0, gap), c, (0.012, 0.009, 0.006))
    b = t.principled(c, 0.95, Normal=bn, **{"Sheen Weight": 0.10, "Sheen Roughness": 0.5, "Specular IOR Level": 0.15})
    return t.surface(b.outputs[0])


def m_burlap():
    return _sacking("wolf_burlap", (0.100, 0.072, 0.040), (0.045, 0.034, 0.022))


def m_burlap_patch():
    return _sacking("wolf_burlap_patch", (0.075, 0.068, 0.040), (0.035, 0.032, 0.020), pitch=0.0013)


def m_thread():
    t = NT("wolf_thread")
    return t.surface(t.principled((0.30, 0.26, 0.20), 0.8).outputs[0])


def m_rag():
    """a neckerchief torn from an old blue work shirt: faded indigo cotton with a darker check, grubby, frayed"""
    t = NT("wolf_rag")
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    cu = t.math("MULTIPLY_ADD", t.math("SINE", t.math("MULTIPLY", sep.outputs["X"], 380.0)), 0.5, 0.5)
    cv = t.math("MULTIPLY_ADD", t.math("SINE", t.math("MULTIPLY", sep.outputs["Y"], 380.0)), 0.5, 0.5)
    check = t.math("MULTIPLY", t.maprange(cu, 0.75, 0.9), 0.5)
    check = t.math("ADD", check, t.math("MULTIPLY", t.maprange(cv, 0.75, 0.9), 0.5))
    dirt = t.noise(40.0, 4.0, 0.6)
    weave = t.noise(4000.0, 2.0, 0.5)
    c = t.mix(check, (0.075, 0.105, 0.135), (0.030, 0.040, 0.060))
    c = t.mix(t.maprange(dirt.outputs["Fac"], 0.45, 0.70), c, (0.060, 0.050, 0.035))
    bn = t.bump(weave.outputs["Fac"], 0.4, 0.0003)
    b = t.principled(c, 0.9, Normal=bn, **{"Sheen Weight": 0.25, "Sheen Roughness": 0.5})
    return t.surface(b.outputs[0])


def m_bandana():
    """faded red cotton bandana with a white dotted border pattern, grubby"""
    t = NT("wolf_bandana")
    uv = t.n("ShaderNodeUVMap")
    vo = t.n("ShaderNodeTexVoronoi", feature="F1")
    t.val(vo, "Scale", 260.0)
    t.link(uv.outputs[0], vo.inputs["Vector"])
    dots = t.maprange(vo.outputs["Distance"], 0.16, 0.10)
    dirt = t.noise(40.0, 4.0, 0.6)
    weave = t.noise(4000.0, 2.0, 0.5)
    c = t.mix(dots, (0.30, 0.030, 0.022), (0.42, 0.36, 0.28))
    c = t.mix(t.maprange(dirt.outputs["Fac"], 0.45, 0.70), c, (0.09, 0.040, 0.025))
    bn = t.bump(weave.outputs["Fac"], 0.4, 0.0003)
    b = t.principled(c, 0.88, Normal=bn, **{"Sheen Weight": 0.2, "Sheen Roughness": 0.5})
    return t.surface(b.outputs[0])
