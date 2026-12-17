"""Trip-Trap materials, tuned for EEVEE.  get(key, G=None) builds once and caches.
Reuses One Too Many's node-tree builder (mats.NT) and a few of its materials (mouth, button)."""
import sys
import bpy  # noqa: F401
sys.path.insert(0, "D:/source/pov-ray/one_too_many/src")
import mats as OM  # noqa: E402
from mats import NT  # noqa: E402

_cache = {}


def get(key, G=None):
    if key in _cache:
        return _cache[key]
    if key.endswith("_skin") and G is not None:
        m = _skin(key, tuple(G["skin"]))
    elif key.startswith("goat_ear_") and G is not None:
        m = _goat_ear(key, tuple(G["coat"] * 0.5), tuple(G["nose"] * 1.6))
    elif key.startswith("nose_") and G is not None:
        m = _nose(key, tuple(G["nose"]))
    elif key == "button":
        m = OM.get(key)
    else:
        m = globals()["m_" + key]()
    _cache[key] = m
    return m


def m_fur():
    """Principled Hair BSDF is Cycles-only: a sheen Principled + a little translucency (the back-lit glow of fur),
    darker at the root, lighter at the tip.  Colour per strand from the 'fcol' curve attribute."""
    t = NT("tt_fur")
    at = t.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fcol")
    info = t.n("ShaderNodeHairInfo")
    root = t.math("MULTIPLY_ADD", t.math("POWER", info.outputs["Intercept"], 0.55), 0.55, 0.45)
    base = t.n("ShaderNodeVectorMath", operation="SCALE")
    t.link(at.outputs["Color"], base.inputs[0])
    t.link(root, base.inputs["Scale"])
    tipc = t.n("ShaderNodeVectorMath", operation="SCALE")
    t.link(at.outputs["Color"], tipc.inputs[0])
    tipc.inputs["Scale"].default_value = 1.22
    col = t.mix(t.math("POWER", info.outputs["Intercept"], 2.0), base.outputs[0], tipc.outputs[0])
    b = t.principled(col, 0.55, **{"Sheen Weight": 0.55, "Sheen Roughness": 0.40, "Specular IOR Level": 0.22})
    tr = t.n("ShaderNodeBsdfTranslucent")
    t.link(col, tr.inputs["Color"])
    mx = t.n("ShaderNodeMixShader")
    mx.inputs[0].default_value = 0.16
    t.link(b.outputs[0], mx.inputs[1])
    t.link(tr.outputs[0], mx.inputs[2])
    return t.surface(mx.outputs[0])


def m_mouth():
    """inside of the mouth: dark wet brown-red, so the closed mouth reads as a shadowed line, not a red lipstick stripe"""
    t = NT("goat_mouth")
    b = t.principled((0.045, 0.014, 0.011), 0.35, **{"Coat Weight": 0.4, "Coat Roughness": 0.15})
    return t.surface(b.outputs[0])


def _skin(name, col, rough=0.75):
    t = NT(name)
    nz = t.noise(900.0, 3.0)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.35, 0.65), tuple(x * 0.75 for x in col), col)
    b = t.principled(c, rough)
    return t.surface(b.outputs[0])


def _goat_ear(name, outer, inner):
    """outer side coat-coloured skin, inner cup pinkish (object-space normal decides; the cup faces -Y in ear space)"""
    t = NT(name)
    geo = t.n("ShaderNodeNewGeometry")
    vt = t.n("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT")
    t.link(geo.outputs["Normal"], vt.inputs[0])
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(vt.outputs[0], sep.inputs[0])
    c = t.mix(t.maprange(sep.outputs["Y"], 0.1, -0.5), outer, inner)
    b = t.principled(c, 0.6, **{"Subsurface Weight": 0.3, "Subsurface Scale": 0.002})
    return t.surface(b.outputs[0])


def _nose(name, col):
    t = NT(name)
    nz = t.noise(3800.0, 4.0, 0.6)
    bn = t.bump(nz.outputs["Fac"], 0.4, 0.0002)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.3, 0.7), tuple(x * 0.7 for x in col), col)
    b = t.principled(c, 0.38, Normal=bn, **{"Coat Weight": 0.35, "Coat Roughness": 0.2})
    return t.surface(b.outputs[0])


def m_goat_eye():
    """eye space: gaze +X, up +Z.  Warm ivory white, a round amber iris (40 deg cap) with radial streaks, golden near the pupil
    and a dark limbal ring; the goat's horizontal pupil as a rounded bar (a stadium in the Y-Z projection); glassy coat
    so the key light leaves a catchlight, like the glass-bead eyes of stop-motion puppets."""
    t = NT("goat_eye")
    co = t.coords("Object")
    nv = t.n("ShaderNodeVectorMath", operation="NORMALIZE")
    t.link(co, nv.inputs[0])
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(nv.outputs[0], sep.inputs[0])
    X, Y, Z = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
    front = t.maprange(X, 0.30, 0.50)
    iris = t.math("MULTIPLY", t.maprange(X, 0.664, 0.700), front)                          # 47 deg cap: little white shows
    r = t.math("SQRT", t.math("ADD", t.math("MULTIPLY", Y, Y), t.math("MULTIPLY", Z, Z)))      # sin(angle off the gaze)
    A, B = 0.42, 0.165                                                                         # pupil half-length, half-height
    q = t.math("MAXIMUM", t.math("SUBTRACT", t.math("ABSOLUTE", Y), A - B), 0.0)
    d = t.math("SUBTRACT", t.math("SQRT", t.math("ADD", t.math("MULTIPLY", q, q), t.math("MULTIPLY", Z, Z))), B)
    pupil = t.math("MULTIPLY", t.maprange(d, 0.014, -0.008), front)
    ang = t.math("ARCTAN2", Z, Y)
    cmb = t.n("ShaderNodeCombineXYZ")
    t.link(t.math("MULTIPLY", ang, 9.0), cmb.inputs[0])
    t.link(t.math("MULTIPLY", r, 3.0), cmb.inputs[1])
    streak = t.noise(2.0, 4.0, 0.6, vec=cmb.outputs[0])
    irc = t.mix(t.maprange(r, 0.18, 0.68), (0.62, 0.40, 0.065), (0.40, 0.19, 0.025))
    irc = t.mix(t.maprange(streak.outputs["Fac"], 0.62, 0.38), irc, (0.55, 0.55, 0.55), blend="MULTIPLY")
    limbal = t.maprange(X, 0.735, 0.688)
    irc = t.mix(t.math("MULTIPLY", limbal, 0.85), irc, (0.07, 0.04, 0.012))
    white = t.mix(t.maprange(X, 0.55, 0.05), (0.36, 0.30, 0.22), (0.18, 0.14, 0.10))
    c = t.mix(iris, white, irc)
    c = t.mix(pupil, c, (0.004, 0.003, 0.002))
    b = t.principled(c, 0.35, **{"Coat Weight": 1.0, "Coat Roughness": 0.03, "Coat IOR": 1.5})
    return t.surface(b.outputs[0])


def m_horn():
    """keratin: grey-beige, darker towards the tip, fine lengthwise striations (UV: x = around, y = metres along)"""
    t = NT("horn")
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    mp = t.n("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (60.0, 2.0, 1.0)
    t.link(uv.outputs[0], mp.inputs["Vector"])
    st = t.noise(25.0, 5.0, 0.6, vec=mp.outputs[0])
    c = t.mix(t.maprange(st.outputs["Fac"], 0.3, 0.7), (0.085, 0.068, 0.050), (0.17, 0.140, 0.100))
    c = t.mix(t.maprange(sep.outputs["Y"], 0.08, 0.16), c, (0.035, 0.028, 0.024))
    bn = t.bump(st.outputs["Fac"], 0.25, 0.0004)
    b = t.principled(c, 0.42, Normal=bn, **{"Coat Weight": 0.25, "Coat Roughness": 0.25})
    return t.surface(b.outputs[0])


def m_hoof():
    t = NT("hoof")
    nz = t.noise(1500.0, 4.0, 0.6)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.3, 0.7), (0.020, 0.017, 0.015), (0.050, 0.042, 0.035))
    b = t.principled(c, 0.55)
    return t.surface(b.outputs[0])


def _tweed(name, base, fleck_a, fleck_b, dark=0.55):
    """herringbone twill (UV in metres): 4 mm columns of diagonal ribs, alternating direction; coloured flecks"""
    t = NT(name)
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    col_i = t.math("FLOOR", t.math("DIVIDE", u, 0.0026))
    dirn = t.math("MULTIPLY_ADD", t.math("MODULO", col_i, 2.0), 2.0, -1.0)
    diag = t.math("FRACT", t.math("DIVIDE", t.math("ADD", t.math("MULTIPLY", v, dirn), u), 0.0008))
    rib = t.math("POWER", t.math("SINE", t.math("MULTIPLY", diag, 3.14159)), 0.7)
    fz = t.noise(4800.0, 6.0, 0.7)
    h = t.math("MULTIPLY_ADD", fz.outputs["Fac"], 0.4, rib)
    bn = t.bump(h, 0.9, 0.0006)
    tone = t.noise(300.0, 3.0, 0.6)
    c = t.mix(t.maprange(tone.outputs["Fac"], 0.3, 0.7), tuple(x * 0.8 for x in base), base)
    c = t.mix(t.math("MULTIPLY", t.math("SUBTRACT", 1.0, rib), dark), c, tuple(x * 0.45 for x in base))
    fl = t.n("ShaderNodeTexVoronoi", feature="F1")
    t.val(fl, "Scale", 2200.0)
    fa = t.maprange(fl.outputs["Distance"], 0.10, 0.04)
    sel = t.maprange(t.noise(800.0, 2.0).outputs["Fac"], 0.45, 0.55)
    c = t.mix(t.math("MULTIPLY", fa, 0.9), c, t.mix(sel, fleck_a, fleck_b))
    sheen = tuple(min(1.0, x * 2.2) for x in base) + (1.0,)        # a white sheen tint washed the tweed out to pale beige
    b = t.principled(c, 0.9, Normal=bn, **{"Sheen Weight": 0.25, "Sheen Roughness": 0.5, "Sheen Tint": sheen})
    return t.surface(b.outputs[0])


def m_tweed():
    return _tweed("tweed", (0.175, 0.095, 0.028), (0.42, 0.10, 0.025), (0.06, 0.15, 0.05), dark=0.35)


def m_tweed_collar():
    return _tweed("tweed_collar", (0.090, 0.040, 0.016), (0.30, 0.08, 0.02), (0.05, 0.11, 0.04), dark=0.30)


def _cord(name, base, wale=0.0012):
    """corduroy: raised wales running up the garment (UV u in metres across them), velvety pile"""
    t = NT(name)
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    ph = t.math("DIVIDE", sep.outputs["X"], wale)
    h = t.math("POWER", t.math("ABSOLUTE", t.math("SINE", t.math("MULTIPLY", ph, 3.14159))), 0.45)
    fz = t.noise(5000.0, 5.0, 0.7)
    bn = t.bump(t.math("MULTIPLY_ADD", fz.outputs["Fac"], 0.25, h), 0.9, 0.0005)
    tone = t.noise(260.0, 3.0, 0.6)
    c = t.mix(t.maprange(tone.outputs["Fac"], 0.3, 0.7), tuple(x * 0.8 for x in base), base)
    c = t.mix(t.math("MULTIPLY", t.math("SUBTRACT", 1.0, h), 0.6), c, tuple(x * 0.4 for x in base))
    sheen = tuple(min(1.0, x * 2.0) for x in base) + (1.0,)
    b = t.principled(c, 0.85, Normal=bn, **{"Sheen Weight": 0.5, "Sheen Roughness": 0.35, "Sheen Tint": sheen})
    return t.surface(b.outputs[0])


def m_corduroy():
    return _cord("corduroy", (0.42, 0.25, 0.035))          # mustard


def m_cord_trim():
    return _cord("cord_trim", (0.20, 0.10, 0.020), wale=0.0009)


# T02-06 (pass 02): one strong colour so it reads at 960 px and is the most saturated thing on him: madder red, with a narrow
# cream stripe every 2.4 cm (a hand-knit, wool changed by hand).  Pass 01's four 7 mm stripes averaged to brown at that size.
SCARF_RED, SCARF_CREAM = (0.52, 0.055, 0.032), (0.70, 0.62, 0.46)


def m_scarf():
    """chunky stockinette (stitch columns along the scarf), madder red with a cream stripe every 24 mm; tinted sheen (wool)"""
    t = NT("scarf")
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    w, hr = 0.0016, 0.0012
    x = t.math("FRACT", t.math("DIVIDE", sep.outputs["X"], w))
    y = t.math("DIVIDE", sep.outputs["Y"], hr)
    vx = t.math("ABSOLUTE", t.math("SUBTRACT", x, 0.5))
    yy = t.math("ADD", y, t.math("MULTIPLY", vx, 1.1))
    rowv = t.math("MULTIPLY_ADD", t.math("COSINE", t.math("MULTIPLY", yy, 6.28318)), -0.5, 0.5)
    colv = t.math("POWER", t.math("SINE", t.math("MULTIPLY", x, 3.14159)), 0.5)
    h = t.math("MULTIPLY", rowv, colv)
    fz = t.noise(5200.0, 6.0, 0.7)
    bn = t.bump(t.math("MULTIPLY_ADD", fz.outputs["Fac"], 0.35, h), 1.0, 0.0006)
    idx = t.math("MODULO", t.math("FLOOR", t.math("DIVIDE", sep.outputs["Y"], 0.004)), 6.0)
    idx = t.math("MODULO", t.math("ADD", idx, 6.0), 6.0)
    c = t.mix(t.math("COMPARE", idx, 4.0, 0.5), SCARF_RED, SCARF_CREAM)
    c = t.mix(t.math("MULTIPLY", t.math("SUBTRACT", 1.0, h), 0.45), c, (0.02, 0.015, 0.012), "MULTIPLY")
    b = t.principled(c, 0.92, Normal=bn, **{"Sheen Weight": 0.4, "Sheen Roughness": 0.45, "Sheen Tint": c})
    return t.surface(b.outputs[0])


def m_backdrop():
    t = NT("tt_backdrop")
    co = t.coords("Object")
    nz = t.noise(5.0, 3.0, 0.5, vec=co)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.3, 0.7), (0.26, 0.17, 0.07), (0.36, 0.25, 0.10))
    b = t.principled(c, 0.92)
    return t.surface(b.outputs[0])


# ----------------------------------------------------------------------------- the troll
def _troll_skin(name, nose=None):
    """green modelling clay: soft subsurface, smudgy thumb-worked surface, mottled colour; optional redder nose"""
    t = NT(name)
    co = t.coords("Object")
    smudge = t.noise(260.0, 4.0, 0.65, vec=co)
    pores = t.noise(2600.0, 3.0, 0.5, vec=co)
    h = t.math("MULTIPLY_ADD", pores.outputs["Fac"], 0.35, smudge.outputs["Fac"])
    bn = t.bump(h, 0.35, 0.0012)
    mott = t.noise(60.0, 3.0, 0.6, vec=co)
    c = t.mix(t.maprange(mott.outputs["Fac"], 0.35, 0.65), (0.088, 0.135, 0.050), (0.155, 0.215, 0.085))
    if nose is not None:
        d = t.n("ShaderNodeVectorMath", operation="DISTANCE")
        t.link(co, d.inputs[0])
        d.inputs[1].default_value = nose
        c = t.mix(t.maprange(d.outputs["Value"], 0.035, 0.012), c, (0.24, 0.17, 0.085))
    b = t.principled(c, 0.62, Normal=bn, **{"Subsurface Weight": 0.25, "Subsurface Scale": 0.004,
                                              "Subsurface Radius": (1.0, 0.6, 0.35), "Specular IOR Level": 0.35})
    return t.surface(b.outputs[0])


def m_troll_skin():
    return _troll_skin("troll_skin")


def m_troll_head():
    import troll as TR
    return _troll_skin("troll_head", tuple(TR.NOSE_C * TR.TS))


def m_troll_eye():
    """eye space: gaze +X.  Yellowed white, a small hazel iris and a beady black pupil, glassy"""
    t = NT("troll_eye")
    co = t.coords("Object")
    nv = t.n("ShaderNodeVectorMath", operation="NORMALIZE")
    t.link(co, nv.inputs[0])
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(nv.outputs[0], sep.inputs[0])
    X = sep.outputs["X"]
    iris = t.maprange(X, 0.90, 0.925)
    pupil = t.maprange(X, 0.962, 0.972)
    vein = t.noise(900.0, 4.0, 0.7, vec=co)
    white = t.mix(t.maprange(vein.outputs["Fac"], 0.55, 0.7), (0.50, 0.43, 0.22), (0.45, 0.16, 0.08))
    c = t.mix(iris, white, (0.16, 0.10, 0.03))
    c = t.mix(pupil, c, (0.004, 0.003, 0.002))
    b = t.principled(c, 0.3, **{"Coat Weight": 1.0, "Coat Roughness": 0.03})
    return t.surface(b.outputs[0])


def m_gown():
    """burgundy crushed velvet"""
    t = NT("gown")
    co = t.coords("Object")
    crush = t.noise(90.0, 4.0, 0.7, vec=co)
    bn = t.bump(crush.outputs["Fac"], 0.25, 0.002)
    c = t.mix(t.maprange(crush.outputs["Fac"], 0.3, 0.7), (0.105, 0.010, 0.020), (0.200, 0.024, 0.040))
    b = t.principled(c, 0.75, Normal=bn, **{"Sheen Weight": 1.0, "Sheen Roughness": 0.35, "Sheen Tint": (0.95, 0.45, 0.52, 1.0)})
    return t.surface(b.outputs[0])


def m_gown_collar():
    """quilted satin: a diamond grid of stitched dips (UV: u across, v along the collar, metres)"""
    t = NT("gown_collar")
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    d1 = t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", t.math("DIVIDE", t.math("ADD", u, v), 0.013)), 0.5))
    d2 = t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", t.math("DIVIDE", t.math("SUBTRACT", u, v), 0.013)), 0.5))
    h = t.math("POWER", t.math("MULTIPLY", t.math("MINIMUM", d1, d2), 2.0), 0.4)
    bn = t.bump(h, 0.35, 0.0012)
    c = t.mix(t.maprange(h, 0.0, 0.45), (0.030, 0.004, 0.009), (0.085, 0.013, 0.024))   # puffy satin, thin dark stitch lines
    b = t.principled(c, 0.22, Normal=bn, **{"Specular IOR Level": 0.7, "Anisotropic": 0.5})
    return t.surface(b.outputs[0])


def m_cord():
    """twisted gold-ochre cord (tube UV: u around in metres, v along)"""
    t = NT("cord_rope")
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    tw = t.math("FRACT", t.math("DIVIDE", t.math("ADD", t.math("MULTIPLY", sep.outputs["X"], 2.0), sep.outputs["Y"]), 0.0035))
    h = t.math("POWER", t.math("SINE", t.math("MULTIPLY", tw, 3.14159)), 0.6)
    bn = t.bump(h, 1.0, 0.0008)
    c = t.mix(h, (0.16, 0.085, 0.015), (0.42, 0.26, 0.055))
    b = t.principled(c, 0.55, Normal=bn, **{"Sheen Weight": 0.5, "Sheen Tint": (1.0, 0.8, 0.4, 1.0)})
    return t.surface(b.outputs[0])


def m_napkin():
    """white linen napkin with a red woven border (UV 0..1 over the napkin)"""
    t = NT("napkin")
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    edge = t.math("MINIMUM", t.math("MINIMUM", u, t.math("SUBTRACT", 1.0, u)), t.math("SUBTRACT", 1.0, v))
    border = t.math("MULTIPLY", t.maprange(edge, 0.075, 0.065), t.maprange(edge, 0.03, 0.04))
    weave = t.noise(3000.0, 2.0, 0.5)
    c = t.mix(border, (0.72, 0.70, 0.64), (0.42, 0.035, 0.028))
    bn = t.bump(weave.outputs["Fac"], 0.2, 0.0004)
    b = t.principled(c, 0.85, Normal=bn, **{"Sheen Weight": 0.3, "Subsurface Weight": 0.1})
    return t.surface(b.outputs[0])


def m_pyjama():
    """flannel pyjamas: cream and pale-blue stripes running down the leg (UV u = around, metres)"""
    t = NT("pyjama")
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    st = t.maprange(t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", t.math("DIVIDE", sep.outputs["X"], 0.010)), 0.5)),
                    0.22, 0.26)
    fz = t.noise(1800.0, 4.0, 0.6)
    c = t.mix(st, (0.62, 0.58, 0.47), (0.17, 0.30, 0.40))
    bn = t.bump(fz.outputs["Fac"], 0.25, 0.0005)
    b = t.principled(c, 0.9, Normal=bn, **{"Sheen Weight": 0.6, "Sheen Roughness": 0.5})
    return t.surface(b.outputs[0])


def m_silver():
    t = NT("silver")
    b = t.principled((0.80, 0.80, 0.82), 0.22, Metallic=1.0)
    return t.surface(b.outputs[0])


def m_porcelain():
    t = NT("porcelain")
    b = t.principled((0.80, 0.78, 0.72), 0.2, **{"Coat Weight": 1.0, "Coat Roughness": 0.05, "Subsurface Weight": 0.1})
    return t.surface(b.outputs[0])


def m_tea():
    t = NT("tea")
    b = t.principled((0.10, 0.035, 0.008), 0.05)
    return t.surface(b.outputs[0])


def m_tooth():
    t = NT("tt_tooth")
    nz = t.noise(1500.0, 3.0, 0.6)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.3, 0.7), (0.42, 0.36, 0.22), (0.60, 0.54, 0.38))
    b = t.principled(c, 0.38, **{"Coat Weight": 0.3, "Subsurface Weight": 0.15})
    return t.surface(b.outputs[0])


# ----------------------------------------------------------------------------- the Bog Gourmand (gourmand.py): vertex-painted clay
def _paint(name, rough, bump=(300.0, 0.3, 0.001), lumps=None, sss=0.0, coat=0.0, coat_rough=0.12, sheen=0.0, spec=0.5, mott=0.12):
    """painted modelling clay: base colour from the mesh's 'col' point attribute, a soft mottle, thumb-worked bump"""
    t = NT("tt_" + name)
    co = t.coords("Object")
    at = t.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="col")
    nz = t.noise(bump[0] * 0.25, 4.0, 0.6, vec=co)
    sc_ = t.n("ShaderNodeVectorMath", operation="SCALE")
    t.link(at.outputs["Color"], sc_.inputs[0])
    t.link(t.maprange(nz.outputs["Fac"], 0.3, 0.7, 1 - mott, 1 + mott), sc_.inputs["Scale"])
    h = t.noise(bump[0], 4.0, 0.6, vec=co).outputs["Fac"]
    if lumps:
        ln = t.noise(lumps[0], 3.0, 0.55, vec=co)
        h = t.math("MULTIPLY_ADD", ln.outputs["Fac"], lumps[1], h)
    kw = {"Normal": t.bump(h, bump[1], bump[2]), "Specular IOR Level": spec}
    if sss:
        kw.update({"Subsurface Weight": sss, "Subsurface Scale": 0.004, "Subsurface Radius": (1.0, 0.55, 0.4)})
    if coat:
        kw.update({"Coat Weight": coat, "Coat Roughness": coat_rough})
    if sheen:
        kw.update({"Sheen Weight": sheen, "Sheen Roughness": 0.45})
    b = t.principled(sc_.outputs[0], rough, **kw)
    return t.surface(b.outputs[0])


def m_toad_skin():
    return _paint("toad_skin", 0.52, (420.0, 0.45, 0.0009), lumps=(70.0, 0.8), sss=0.12, coat=0.18, coat_rough=0.3, spec=0.45, mott=0.16)


def m_toad_mouth():
    """wet inside of the mouth: deep red to pink tongue, glossy"""
    return _paint("toad_mouth", 0.3, (600.0, 0.2, 0.0005), sss=0.25, coat=0.7, coat_rough=0.1, spec=0.5, mott=0.08)


def m_gingham():
    return _paint("gingham", 0.85, (1600.0, 0.3, 0.0004), sheen=0.3, spec=0.3, mott=0.04)


def m_duckweed():
    return _paint("duckweed", 0.3, (900.0, 0.1, 0.0003), sss=0.2, coat=0.5, spec=0.5)


def m_snail():
    return _paint("snail", 0.25, (900.0, 0.2, 0.0003), sss=0.4, coat=0.5, spec=0.5)


def m_snail_shell():
    return _paint("snail_shell", 0.3, (500.0, 0.15, 0.0003), coat=0.5, spec=0.5)


def m_toad_eye():
    """eye space: gaze +X.  Cream-gold white, a big gold iris with radial streaks and a dark limbal ring, round pupil, glassy"""
    import numpy as np
    from troll_sketch import C
    ic, pc = np.cos(np.radians(50.0)), np.cos(np.radians(28.0))
    iris, white = np.asarray(C(200, 150, 40)), np.asarray(C(214, 196, 120))
    t = NT("tt_toad_eye")
    co = t.coords("Object")
    nv = t.n("ShaderNodeVectorMath", operation="NORMALIZE")
    t.link(co, nv.inputs[0])
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(nv.outputs[0], sep.inputs[0])
    X = sep.outputs["X"]
    irm = t.maprange(X, ic - 0.012, ic + 0.006)
    pup = t.maprange(X, pc - 0.006, pc + 0.004)
    limb = t.maprange(X, ic, ic + 0.02)
    streak = t.noise(80.0, 2.0, 0.5, vec=co)
    wc = t.mix(t.maprange(t.noise(700.0, 4.0, 0.7, vec=co).outputs["Fac"], 0.55, 0.7), tuple(white), tuple(white * (1.0, 0.75, 0.7)))
    irc = t.mix(t.maprange(streak.outputs["Fac"], 0.35, 0.65), tuple(iris * 0.55), tuple(iris))
    irc = t.mix(t.math("SUBTRACT", 1.0, limb), irc, tuple(iris * 0.25))
    c = t.mix(irm, wc, irc)
    c = t.mix(pup, c, (0.003, 0.002, 0.002))
    b = t.principled(c, 0.3, **{"Coat Weight": 1.0, "Coat Roughness": 0.03, "Specular IOR Level": 0.5})
    return t.surface(b.outputs[0])
