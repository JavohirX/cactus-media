"""Cycles materials for 'One Too Many'.  get(key) builds a material once and caches it.
Keys are shared with the POV-Ray material library (pov_mats.inc) so both renderers dress the same objects."""
import math
import bpy

_cache = {}


class NT:
    """Tiny node-tree builder."""

    def __init__(self, name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        self.m = m
        self.nt = m.node_tree
        self.nt.nodes.clear()
        self.out = self.n("ShaderNodeOutputMaterial")

    def n(self, kind, **kw):
        node = self.nt.nodes.new(kind)
        for k, v in kw.items():
            if hasattr(node, k):
                setattr(node, k, v)
        return node

    def link(self, a, b):
        self.nt.links.new(a, b)

    def val(self, node, name, v):
        try:
            node.inputs[name].default_value = v
        except KeyError:
            print("no input", name, "on", node.bl_idname)

    def math(self, op, a, b=None, c=None):
        nd = self.n("ShaderNodeMath", operation=op)
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                nd.inputs[i].default_value = x
            else:
                self.link(x, nd.inputs[i])
        return nd.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        nd = self.n("ShaderNodeMixRGB", blend_type=blend)
        for sock, x in ((nd.inputs[0], fac), (nd.inputs[1], a), (nd.inputs[2], b)):
            if isinstance(x, (int, float)):
                sock.default_value = x
            elif isinstance(x, tuple):
                sock.default_value = x if len(x) == 4 else (*x, 1.0)
            else:
                self.link(x, sock)
        return nd.outputs[0]

    def maprange(self, x, a, b, c=0.0, d=1.0, smooth=True):
        nd = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP" if smooth else "LINEAR")
        self.link(x, nd.inputs["Value"])
        nd.inputs["From Min"].default_value = a
        nd.inputs["From Max"].default_value = b
        nd.inputs["To Min"].default_value = c
        nd.inputs["To Max"].default_value = d
        return nd.outputs[0]

    def principled(self, color=(0.5, 0.5, 0.5), rough=0.5, **kw):
        b = self.n("ShaderNodeBsdfPrincipled")
        if isinstance(color, tuple):
            b.inputs["Base Color"].default_value = (*color[:3], 1.0)
        else:
            self.link(color, b.inputs["Base Color"])
        if isinstance(rough, (int, float)):
            b.inputs["Roughness"].default_value = rough
        else:
            self.link(rough, b.inputs["Roughness"])
        for k, v in kw.items():
            name = k.replace("_", " ")
            if isinstance(v, (int, float, tuple)):
                b.inputs[name].default_value = v
            else:
                self.link(v, b.inputs[name])
        return b

    def bump(self, height, strength=0.3, distance=0.001, normal=None):
        b = self.n("ShaderNodeBump")
        b.inputs["Strength"].default_value = strength
        b.inputs["Distance"].default_value = distance
        self.link(height, b.inputs["Height"])
        if normal is not None:
            self.link(normal, b.inputs["Normal"])
        return b.outputs["Normal"]

    def noise(self, scale, detail=4.0, rough=0.5, vec=None, dim="3D", w=None):
        nd = self.n("ShaderNodeTexNoise", noise_dimensions=dim)
        nd.inputs["Scale"].default_value = scale
        nd.inputs["Detail"].default_value = detail
        nd.inputs["Roughness"].default_value = rough
        if vec is not None:
            self.link(vec, nd.inputs["Vector"])
        if w is not None:
            nd.inputs["W"].default_value = w
        return nd

    def coords(self, kind="Object"):
        return self.n("ShaderNodeTexCoord").outputs[kind]

    def surface(self, sock):
        self.link(sock, self.out.inputs["Surface"])
        return self.m


def get(key):
    if key in _cache:
        return _cache[key]
    fn = globals().get("m_" + key)
    if fn is None:
        raise KeyError(key)
    m = fn()
    _cache[key] = m
    return m


def _rgb(c):
    return tuple(float(x) for x in c)


# ----------------------------------------------------------------------------- character
def m_fur():
    t = NT("fur")
    hair = t.n("ShaderNodeBsdfHairPrincipled")
    try:
        hair.model = "CHIANG"
    except Exception:
        pass
    hair.parametrization = "COLOR"
    at = t.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fcol")
    info = t.n("ShaderNodeHairInfo")
    root = t.math("MULTIPLY_ADD", t.math("POWER", info.outputs["Intercept"], 0.55), 0.50, 0.50)
    sc = t.n("ShaderNodeVectorMath", operation="SCALE")
    t.link(at.outputs["Color"], sc.inputs[0])
    t.link(root, sc.inputs["Scale"])
    t.link(sc.outputs[0], hair.inputs["Color"])
    t.val(hair, "Roughness", 0.30)
    t.val(hair, "Radial Roughness", 0.42)
    t.val(hair, "Coat", 0.18)
    t.val(hair, "IOR", 1.55)
    t.val(hair, "Random Color", 0.10)
    t.val(hair, "Random Roughness", 0.25)
    return t.surface(hair.outputs[0])


def _skin(name, col, rough=0.75, sss=0.0):
    t = NT(name)
    nz = t.noise(900.0, 3.0)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.35, 0.65), tuple(x * 0.75 for x in col), col)
    b = t.principled(c, rough, **({"Subsurface Weight": sss, "Subsurface Scale": 0.002} if sss else {}))
    return t.surface(b.outputs[0])


def m_skin_orange():
    return _skin("skin_orange", (0.30, 0.095, 0.03))


def m_skin_cream():
    return _skin("skin_cream", (0.62, 0.52, 0.38))


def m_skin_paw():
    return _skin("skin_paw", (0.10, 0.055, 0.035), rough=0.55)


def m_ear():
    """Outer side orange skin, inner cup pale pink skin (object space normal decides)."""
    t = NT("ear")
    geo = t.n("ShaderNodeNewGeometry")
    vt = t.n("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT")
    t.link(geo.outputs["Normal"], vt.inputs[0])
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(vt.outputs[0], sep.inputs[0])
    inner = t.maprange(sep.outputs["Y"], 0.1, -0.5)
    c = t.mix(inner, (0.30, 0.095, 0.03), (0.42, 0.20, 0.12))
    b = t.principled(c, 0.6, **{"Subsurface Weight": 0.35, "Subsurface Scale": 0.0015})
    return t.surface(b.outputs[0])


def m_eye():
    t = NT("eye")
    co = t.coords("Object")
    nv = t.n("ShaderNodeVectorMath", operation="NORMALIZE")
    t.link(co, nv.inputs[0])
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(nv.outputs[0], sep.inputs[0])
    cosang = t.math("MULTIPLY", sep.outputs["Y"], -1.0)
    iris = t.maprange(cosang, 0.70, 0.75)
    pupil = t.maprange(cosang, 0.875, 0.895)
    streak = t.noise(2500.0, 2.0, 0.6, vec=co)
    irc = t.mix(t.maprange(streak.outputs["Fac"], 0.3, 0.7), (0.07, 0.025, 0.008), (0.20, 0.075, 0.018))
    limbal = t.maprange(cosang, 0.70, 0.78, 1.0, 0.0)          # dark ring at the iris edge
    irc = t.mix(t.math("MULTIPLY", limbal, 0.7), irc, (0.02, 0.01, 0.005))
    c = t.mix(iris, (0.020, 0.012, 0.008), irc)
    c = t.mix(pupil, c, (0.003, 0.002, 0.002))
    b = t.principled(c, 0.32, **{"Coat Weight": 1.0, "Coat Roughness": 0.015, "Coat IOR": 1.52})
    return t.surface(b.outputs[0])


def m_lid():
    return _skin("lid", (0.025, 0.016, 0.012), rough=0.45)


def m_nose():
    t = NT("nose")
    nz = t.noise(4500.0, 4.0, 0.6)
    bn = t.bump(nz.outputs["Fac"], 0.35, 0.0002)
    b = t.principled((0.075, 0.032, 0.026), 0.40, Normal=bn)
    return t.surface(b.outputs[0])


def m_backdrop():
    t = NT("backdrop")
    co = t.coords("Object")
    nz = t.noise(6.0, 3.0, 0.5, vec=co)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.3, 0.7), (0.30, 0.13, 0.04), (0.42, 0.20, 0.06))
    b = t.principled(c, 0.9)
    return t.surface(b.outputs[0])


# ----------------------------------------------------------------------------- knit, buttons, acorns
def _knit(name, base, rib=False):
    t = NT(name)
    uv = t.n("ShaderNodeUVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(uv.outputs[0], sep.inputs[0])
    if rib:   # ribbing: ridges along the tube length
        u = t.math("MULTIPLY", sep.outputs["X"], 40.0)
        h = t.math("ABSOLUTE", t.math("SINE", t.math("MULTIPLY", u, 3.14159)))
        h = t.math("POWER", h, 0.6)
    else:     # stockinette: columns of V stitches
        w, hr = 0.00165, 0.00125
        x = t.math("FRACT", t.math("DIVIDE", sep.outputs["X"], w))
        y = t.math("DIVIDE", sep.outputs["Y"], hr)
        vx = t.math("ABSOLUTE", t.math("SUBTRACT", x, 0.5))
        yy = t.math("ADD", y, t.math("MULTIPLY", vx, 1.1))
        rowv = t.math("MULTIPLY_ADD", t.math("COSINE", t.math("MULTIPLY", yy, 6.28318)), -0.5, 0.5)
        colv = t.math("POWER", t.math("SINE", t.math("MULTIPLY", x, 3.14159)), 0.5)
        h = t.math("MULTIPLY", rowv, colv)
    fz = t.noise(5200.0, 6.0, 0.7)
    hb = t.math("MULTIPLY_ADD", fz.outputs["Fac"], 0.35, h)
    bn = t.bump(hb, 1.0, 0.0008)
    tone = t.noise(260.0, 3.0, 0.6)
    c = t.mix(t.maprange(tone.outputs["Fac"], 0.3, 0.7), tuple(x * 0.72 for x in base), base)
    c = t.mix(t.math("MULTIPLY", t.math("SUBTRACT", 1.0, h), 0.75), c, tuple(x * 0.35 for x in base), "MIX")
    b = t.principled(c, 0.92, Normal=bn, **{"Sheen Weight": 0.35, "Sheen Roughness": 0.45, "Sheen Tint": (0.55, 0.22, 0.18, 1.0)})
    return t.surface(b.outputs[0])


KNIT = (0.150, 0.012, 0.009)          # oxblood wool


def m_knit():
    return _knit("knit", KNIT)


def m_knit_rib():
    return _knit("knit_rib", tuple(x * 0.85 for x in KNIT), rib=True)


def m_button():
    t = NT("button")
    co = t.coords("Object")
    w = t.n("ShaderNodeTexWave", wave_type="RINGS")
    t.val(w, "Scale", 900.0)
    t.val(w, "Distortion", 4.0)
    t.link(co, w.inputs["Vector"])
    c = t.mix(w.outputs["Fac"], (0.10, 0.05, 0.022), (0.20, 0.11, 0.05))
    b = t.principled(c, 0.35, **{"Coat Weight": 0.4})
    return t.surface(b.outputs[0])


def m_acorn_nut():
    t = NT("acorn_nut")
    co = t.coords("Object")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(co, sep.inputs[0])
    # faint vertical stripes: noise stretched along z
    mp = t.n("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 0.15)
    t.link(co, mp.inputs["Vector"])
    st = t.noise(1400.0, 3.0, 0.5, vec=mp.outputs[0])
    c = t.mix(t.maprange(st.outputs["Fac"], 0.35, 0.65), (0.20, 0.085, 0.025), (0.34, 0.16, 0.05))
    tip = t.maprange(sep.outputs["Z"], 0.004, 0.0005)             # darker point
    c = t.mix(tip, c, (0.06, 0.03, 0.012))
    top = t.maprange(sep.outputs["Z"], 0.0105, 0.0125)            # pale band under the cap
    c = t.mix(top, c, (0.45, 0.33, 0.18))
    b = t.principled(c, 0.28, **{"Coat Weight": 0.25, "Coat Roughness": 0.15})
    return t.surface(b.outputs[0])


def m_mouth():
    """inside of the mouth: dark, wet"""
    t = NT("mouth")
    nz = t.noise(3000.0, 3.0, 0.5)
    c = t.mix(nz.outputs["Fac"], (0.022, 0.004, 0.005), (0.042, 0.008, 0.009))
    b = t.principled(c, 0.32, **{"Coat Weight": 0.6, "Coat Roughness": 0.12})
    return t.surface(b.outputs[0])


def m_tooth():
    """squirrel incisors: orange enamel"""
    t = NT("tooth")
    co = t.coords("Object")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.link(co, sep.inputs[0])
    c = t.mix(t.maprange(sep.outputs["Z"], -0.0190, -0.0130), (0.92, 0.80, 0.52), (0.74, 0.46, 0.14))
    b = t.principled(c, 0.22, **{"Coat Weight": 0.5, "Coat Roughness": 0.08})
    return t.surface(b.outputs[0])


def m_nut_meat():
    """the kernel where it has been bitten: pale, waxy, gnawed"""
    t = NT("nut_meat")
    nz = t.noise(5200.0, 4.0, 0.6)
    c = t.mix(t.maprange(nz.outputs["Fac"], 0.35, 0.65), (0.56, 0.43, 0.22), (0.72, 0.60, 0.36))
    bn = t.bump(nz.outputs["Fac"], 0.5, 0.00025)
    b = t.principled(c, 0.55, Normal=bn, **{"Subsurface Weight": 0.15, "Subsurface Radius": (0.002, 0.0015, 0.001)})
    return t.surface(b.outputs[0])


def m_crumb_shell():
    t = NT("crumb_shell")
    nz = t.noise(4000.0, 3.0, 0.5)
    c = t.mix(nz.outputs["Fac"], (0.16, 0.07, 0.022), (0.30, 0.15, 0.05))
    b = t.principled(c, 0.35, **{"Coat Weight": 0.2})
    return t.surface(b.outputs[0])


def m_acorn_cap():
    t = NT("acorn_cap")
    co = t.coords("Object")
    vo = t.n("ShaderNodeTexVoronoi", feature="F1")
    t.val(vo, "Scale", 2600.0)
    t.link(co, vo.inputs["Vector"])
    d = vo.outputs["Distance"]
    bn = t.bump(t.math("POWER", d, 0.5), 0.8, 0.0003)
    c = t.mix(t.maprange(d, 0.1, 0.6), (0.20, 0.135, 0.07), (0.075, 0.05, 0.03))
    b = t.principled(c, 0.85, Normal=bn)
    return t.surface(b.outputs[0])
