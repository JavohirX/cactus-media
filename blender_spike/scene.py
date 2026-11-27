"""Headless Blender 4.5 scene script for Shot C of the POV-Ray film.

Renders Bloop on a dirt path next to a dirt mound using per-frame animation channels (.inc).
Runs in headless Blender:
  blender.exe -b -P blender_spike/scene.py -- --frames 270,290,310 --res 480x270 --outdir blender_spike/out [--engine eevee|cycles]

Never saves a .blend file. Builds the world once, poses and renders per frame.
"""

import argparse
import math
import os
import sys
import time
import types

import bmesh
import bpy
import mathutils
import numpy as np

# Add blender_spike directory to sys.path so chans can be imported
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from chans import clamp01, inc_path, lin, mix, mix3, parse_inc, sstep
import dressing
import importlib

# -----------------------------------------------------------------------------
# COORDINATE AND ROTATION SYSTEM DERIVATION
# -----------------------------------------------------------------------------
# POV-Ray uses a left-handed coordinate system:
#   +X: right, +Y: up, +Z: into the screen (forward/depth).
# Blender uses a right-handed coordinate system:
#   +X: right, +Y: into the screen (forward/depth), +Z: up.
#
# Position mapping:
#   Every POV point (x, y, z) maps to Blender (x, z, y) via P(v).
#   The change of basis matrix is M = [[1, 0, 0], [0, 0, 1], [0, 1, 0]], with det(M) = -1.
#   This reflection swaps the two axes and flips the handedness from left to right.
#
# Rotation mapping:
#   In POV-Ray, rotations follow the left-hand rule (clockwise looking along the positive axis).
#   In Blender, rotations follow the right-hand rule (counter-clockwise looking along positive axis).
#   For any transformation matrix R_pov, the equivalent matrix in Blender coordinates is:
#     R_bl = M * R_pov * M.
#
#   Conjugating each single-axis POV-Ray rotation matrix by M:
#     1. POV rotation around X by theta:
#        M * R_{x,pov}(theta) * M = R_{x,bl}(-theta).
#        In POV-Ray, Bloop leans forward with: rotate x * -A_LEANF.
#        Thus in Blender: rot_x = -(-A_LEANF) = +A_LEANF.
#        (Positive rotation around Blender +X tilts the head (+Z) towards -Y, which is forward).
#
#     2. POV rotation around Z by theta:
#        M * R_{z,pov}(theta) * M = R_{y,bl}(-theta).
#        In POV-Ray, Bloop leans sideways with: rotate z * A_LEANS.
#        Thus in Blender: rot_y = -A_LEANS.
#
#     3. POV rotation around Y by theta:
#        M * R_{y,pov}(theta) * M = R_{z,bl}(-theta).
#        In POV-Ray, Bloop yaws with: rotate y * A_YAW.
#        Thus in Blender: rot_z = -A_YAW.
#
#   Order of rotations:
#     In POV-Ray: rotate X, then rotate Z, then rotate Y:
#       R_pov = R_y * R_z * R_x.
#     Conjugated:
#       R_bl = (M * R_y * M) * (M * R_z * M) * (M * R_x * M)
#            = R_{z,bl}(-A_YAW) * R_{y,bl}(-A_LEANS) * R_{x,bl}(A_LEANF).
#     In Blender, an object with Euler rotation order 'XYZ' evaluates:
#       R = R_z * R_y * R_x.
#     This matches the transformed POV-Ray rotation order identically!
#
#   Yaw orientation:
#     At yaw=0, Bloop's face is oriented towards -Z in POV-Ray, which maps to -Y in Blender.
#     Since the camera is located at -Y relative to Bloop, Bloop faces the camera at yaw=0.
#     In frame 310, A_YAW = -35.0, so rot_z = +35.0 deg turns Bloop towards +X (directly
#     into the camera lens), exactly matching the POV-Ray reference render.
# -----------------------------------------------------------------------------


def P(x, y=None, z=None) -> mathutils.Vector:
    """Map POV-Ray coordinate (x, y, z) to Blender coordinate (x, z, y)."""
    if y is None and z is None:
        if isinstance(x, (tuple, list, mathutils.Vector)):
            x, y, z = x[0], x[1], x[2]
    return mathutils.Vector((float(x), float(z), float(y)))


# -----------------------------------------------------------------------------
# PALETTE COLORS (Linear, directly from film.pov)
# -----------------------------------------------------------------------------
InkC = lin((0.16, 0.07, 0.11))
BodyLit = lin((1.00, 0.60, 0.20))
BodyShd = lin((0.80, 0.30, 0.24))
FootLit = lin((0.93, 0.42, 0.15))
FootShd = lin((0.66, 0.20, 0.20))
EyeLit = lin((0.99, 0.98, 0.95))
EyeShd = lin((0.72, 0.74, 0.88))
GrassLit = lin((0.58, 0.80, 0.32))
GrassShd = lin((0.22, 0.46, 0.38))
DirtLit = lin((0.88, 0.74, 0.52))
DirtShd = lin((0.56, 0.42, 0.44))
StemLit = lin((0.50, 0.78, 0.30))
StemShd = lin((0.20, 0.45, 0.32))
GoldLit = lin((1.00, 0.86, 0.38))
GoldShd = lin((0.95, 0.55, 0.26))

IrisLit = lin((0.42, 0.22, 0.10))
IrisShd = lin((0.22, 0.10, 0.08))
PupilCol = lin((0.05, 0.02, 0.04))
BrowLit = lin((0.36, 0.14, 0.08))
BrowShd = lin((0.22, 0.08, 0.07))
CheekCol = lin((1.00, 0.45, 0.50))
MouthLit = lin((0.42, 0.08, 0.12))
MouthShd = lin((0.30, 0.04, 0.10))
TongueLit = lin((1.00, 0.48, 0.52))
TongueShd = lin((0.70, 0.25, 0.35))
MoundInk = lin((0.30, 0.20, 0.20))

SeedP_pov = (1.5, 0.0, 0.8)

# Cel ramp stop on the sun-only Lambert value (white albedo, sun strength pi -> 1.0 at N.L = 1).
# Just above zero so the terminator sits at N.L ~ 0 and cast shadows (value 0) fall in the shade band.
CEL_THRESHOLD = 0.02

# STYLE: 'toon' = the verified POV-Ray look; 'clay' = claymation look (every material is made through make_toon/make_flat_mat,
# so modules never need to know which style is active).
STYLE = os.environ.get('STYLE', 'toon')

# --- clay look parameters (only used when STYLE == 'clay'); tuned by eye on shot C
CLAY_SUN = float(os.environ.get('CLAY_SUN', '3.4'))      # sun strength (W/m2)
CLAY_SUN_ANGLE = float(os.environ.get('CLAY_SUN_ANGLE', '5.0'))   # degrees: soft shadow edges
CLAY_FILL = float(os.environ.get('CLAY_FILL', '0.5'))   # sky-as-fill-light strength (camera still sees the sky at 1.0)
CLAY_FSTOP = float(os.environ.get('CLAY_FSTOP', '1.6'))  # shallow miniature depth of field
CLAY_HAZE = float(os.environ.get('CLAY_HAZE', '0.30'))   # share of POV's ground fog kept in clay mode
CLAY_MOTTLE = float(os.environ.get('CLAY_MOTTLE', '0.10'))   # colour mottling of the clay (0 = flat)
CLAY_BOIL = float(os.environ.get('CLAY_BOIL', '0.008'))  # per-pose random offset of the bump noise (object units)
CLAY_VIEW = os.environ.get('CLAY_VIEW', 'Standard')           # colour management view transform in clay mode
HOLD = int(os.environ.get('HOLD', '2' if STYLE == 'clay' else '1'))   # stop-motion: every pose is held for HOLD frames
PATH_NOISE_GAIN = 2.0  # Blender's noise amplitude is about half of POV's f_noise3d

# POV-Ray outline fractions F (4th argument of Toon()/ToonV() in film.pov): ink band = F * local radius at grazing view angles.
F_BODY = 0.028
F_FOOT = 0.08
F_EYE = 0.10
F_IRIS = 0.25
F_LID = 0.09
F_BROW = 0.20
F_ARM = 0.10
F_TIP = 0.10
F_MOUND = 0.06
F_MOUTH = 0.14
F_TONGUE = 0.20
F_STEM = float(os.environ.get('F_STEM', '0.3'))   # film.pov: 0.30 (env var only for the calibration experiment, see stem_experiment.py)


# -----------------------------------------------------------------------------
# TOON SHADING & OUTLINE IMPLEMENTATION
# -----------------------------------------------------------------------------
# film.pov CelTex: the lit colour actually produced is Shd + max(Lit - Shd, 0.004) * LightCol.
# LightCol is the sun colour of the colour script at mood 0 (shot C is golden morning, mood 0 throughout).
LIGHT_COL0 = (1.00, 0.97, 0.88)

HAZE_RGB = []   # one RGB node (haze colour) and one Value node (fog distance) per haze-enabled material;
HAZE_DIST = []  # set_haze() updates all of them each frame from the mood.
SKY_K = []      # Value nodes: sky optical-depth constant k, see build_world_and_light().
HI_DIR = []     # CombineXYZ nodes holding HiDir (half vector of sun and view), set per frame by set_hi_dir().


def pov_lit(lit_rgb, shade_rgb):
    return tuple(shade_rgb[i] + max(lit_rgb[i] - shade_rgb[i], 0.004) * LIGHT_COL0[i] for i in range(3))


def _existing(name: str):
    """A material that was already built under this name. Rebuilding it would free nodes that the haze/cheek registries
    still point at (Blender then crashes on the stale reference), and every user of one name wants the same material."""
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.use_nodes and len(mat.node_tree.nodes) > 0:
        return mat
    return None


def _new_material(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def cel_step(nt):
    """Sun-only Lambert -> hard step. Returns a socket that is 1 where the sun lights the surface and 0 in shade
    (terminator at N.L = 0; cast shadows count as shade)."""
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = CEL_THRESHOLD
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(diff.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs[0], bw.inputs[0])
    nt.links.new(bw.outputs[0], ramp.inputs[0])
    return ramp.outputs["Color"]


def add_variation(nt, lit_rgb, var: float, scale):
    """film.pov CelTexV: low-frequency painterly patches. Returns a colour socket: the lit colour times a noise-driven tint
    (POV: P * <1-V, 1-.55V, 1-.15V> .. P .. P * <1+.25V, 1+.55V, 1-.25V>). Pattern is in world space; POV 'scale S' = feature size S."""
    pos = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.0 / max(sum(scale) / 3.0, 1e-3)
    noise.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"
    els = ramp.color_ramp.elements
    els[0].position = 0.25
    els[0].color = (1.0 - var, 1.0 - var * 0.55, 1.0 - var * 0.15, 1.0)
    els[1].position = 0.75
    els[1].color = (1.0 + var * 0.25, 1.0 + var * 0.55, 1.0 - var * 0.25, 1.0)
    els.new(0.5).color = (1.0, 1.0, 1.0, 1.0)
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = 'MULTIPLY'
    mul.inputs["Fac"].default_value = 1.0
    mul.inputs["Color1"].default_value = (lit_rgb[0], lit_rgb[1], lit_rgb[2], 1.0)
    nt.links.new(pos.outputs["Position"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mul.inputs["Color2"])
    return mul.outputs["Color"]


def add_haze(nt, color_socket):
    """Mix color_socket toward the haze colour by 1 - exp(-view_distance / fog_distance) (film.pov fog)."""
    cam = nt.nodes.new("ShaderNodeCameraData")
    dist = nt.nodes.new("ShaderNodeValue")
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = 'DIVIDE'
    neg = nt.nodes.new("ShaderNodeMath")
    neg.operation = 'MULTIPLY'
    neg.inputs[1].default_value = -1.0
    ex = nt.nodes.new("ShaderNodeMath")
    ex.operation = 'EXPONENT'
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    hz = nt.nodes.new("ShaderNodeRGB")
    mixn = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(cam.outputs["View Distance"], div.inputs[0])
    nt.links.new(dist.outputs[0], div.inputs[1])
    nt.links.new(div.outputs[0], neg.inputs[0])
    nt.links.new(neg.outputs[0], ex.inputs[0])
    nt.links.new(ex.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], mixn.inputs["Fac"])
    nt.links.new(color_socket, mixn.inputs["Color1"])
    nt.links.new(hz.outputs[0], mixn.inputs["Color2"])
    HAZE_RGB.append(hz)
    HAZE_DIST.append(dist)
    return mixn.outputs["Color"]


def set_haze(mood: float, cam_y: float = 1.0):
    """HazeCol and fog distance of the film.pov colour script, for the frame's mood (and the camera height for the sky)."""
    col = lin(mix3((0.86, 0.90, 0.92), (1.00, 0.86, 0.50), (0.98, 0.66, 0.50), mood))
    d = 95.0 + 70.0 * mood
    for n in HAZE_RGB:
        n.outputs[0].default_value = (col[0], col[1], col[2], 1.0)
    for n in HAZE_DIST:
        n.outputs[0].default_value = d
    # film.pov: fog_type 2 (ground fog) distance D, fog_offset 0.5, fog_alt 6. Optical depth of a ray to infinity at elevation e:
    # tau = alt / (D * (1 + (cam_y - offset) / alt)) / sin(e)   (density 1/(1+(y-offset)/alt)^2 above the offset)
    k = 6.0 / (d * (1.0 + max(cam_y - 0.5, 0.0) / 6.0))
    for n in SKY_K:
        n.outputs[0].default_value = k


def add_ink(nt, color_socket, ink_rgb, f: float):
    """film.pov aoi outline, reproduced exactly. POV paints ink where the angle theta between the surface normal and the view ray
    satisfies sin(theta) > 1 - F, i.e. |N.V| < sqrt(F * (2 - F)). On a sphere that is a band of width F * radius at the silhouette;
    being a SURFACE rule it also draws creases (the edge of an eyelid dome) that a hull outline cannot."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = 'DOT_PRODUCT'
    ab = nt.nodes.new("ShaderNodeMath")
    ab.operation = 'ABSOLUTE'
    lt = nt.nodes.new("ShaderNodeMath")
    lt.operation = 'LESS_THAN'
    lt.inputs[1].default_value = math.sqrt(f * (2.0 - f))
    mixn = nt.nodes.new("ShaderNodeMixRGB")
    mixn.inputs["Color2"].default_value = (ink_rgb[0], ink_rgb[1], ink_rgb[2], 1.0)
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    nt.links.new(dot.outputs["Value"], ab.inputs[0])
    nt.links.new(ab.outputs[0], lt.inputs[0])
    nt.links.new(lt.outputs[0], mixn.inputs["Fac"])
    nt.links.new(color_socket, mixn.inputs["Color1"])
    return mixn.outputs["Color"]


def set_hi_dir(sun_pov, cam_pos_pov, cam_look_pov):
    """film.pov: HiDir = vnormalize(SunDir + vnormalize(CamPos - CamLook)), converted to Blender coordinates."""
    sun = mathutils.Vector(sun_pov).normalized()
    to_cam = (mathutils.Vector(cam_pos_pov) - mathutils.Vector(cam_look_pov)).normalized()
    h = P((sun + to_cam).normalized())
    for n in HI_DIR:
        n.inputs["X"].default_value, n.inputs["Y"].default_value, n.inputs["Z"].default_value = h.x, h.y, h.z


def add_highlight(nt, lit_eff, lit_hi):
    """film.pov slope { HiDir } map [0.945 THi]: slope value = 1 - theta/pi > 0.945  <=>  angle(N, HiDir) < 9.9 deg.
    Returns the lit colour socket: lit_hi inside the highlight cap, lit_eff elsewhere."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    hd = nt.nodes.new("ShaderNodeCombineXYZ")
    HI_DIR.append(hd)
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = 'DOT_PRODUCT'
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = math.cos(math.radians(9.9))
    hm = nt.nodes.new("ShaderNodeMixRGB")
    hm.name = "HiMix"
    hm.inputs["Color1"].default_value = (lit_eff[0], lit_eff[1], lit_eff[2], 1.0)
    hm.inputs["Color2"].default_value = (lit_hi[0], lit_hi[1], lit_hi[2], 1.0)
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    nt.links.new(hd.outputs[0], dot.inputs[1])
    nt.links.new(dot.outputs["Value"], gt.inputs[0])
    nt.links.new(gt.outputs[0], hm.inputs["Fac"])
    return hm.outputs["Color"]


# ---------------------------------------------------------------------------------------------------------------------
# CLAY STYLE (STYLE == 'clay'): plasticine instead of the cel look. Same entry points (make_toon / make_flat_mat), so modules do not care.
# ---------------------------------------------------------------------------------------------------------------------
BOIL_MAP = []  # Mapping nodes whose Location is re-randomised for every pose: the surface "boils" like clay touched between frames
FILL_NODES = []  # world Background nodes that act as fill light in clay mode (strength follows the mood)


# Materials of the static set: nobody touches them between frames, so they must NOT boil (only characters and props do).
STATIC_PREFIXES = ('ground_mat', 'tree_', 'bush_', 'rock_', 'tuft_', 'flower_', 'hill_', 'cloud_', 'title')


def _clay_bump(nt, strength: float = 1.0, boil: bool = True):
    """Layered noise bump: big dents, thumb grain, fine grain. Returns the Normal socket. boil=False: surface identical in every pose."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    if boil:
        BOIL_MAP.append(mp)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    acc = None
    for scale, detail, weight in ((5.0, 2.0, 1.9), (22.0, 3.0, 0.22), (120.0, 2.0, 0.035)):
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = 0.6
        nt.links.new(mp.outputs[0], n.inputs["Vector"])
        w = nt.nodes.new("ShaderNodeMath")
        w.operation = 'MULTIPLY'
        w.inputs[1].default_value = weight
        nt.links.new(n.outputs["Fac"], w.inputs[0])
        if acc is None:
            acc = w.outputs[0]
        else:
            a = nt.nodes.new("ShaderNodeMath")
            a.operation = 'ADD'
            nt.links.new(acc, a.inputs[0])
            nt.links.new(w.outputs[0], a.inputs[1])
            acc = a.outputs[0]
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55 * strength
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(acc, bump.inputs["Height"])
    return bump.outputs["Normal"]


def _clay_shader(nt, lit_rgb=None, base_socket=None, var: float = CLAY_MOTTLE, rough: float = 0.62, glossy: bool = False, bump: float = 1.0, boil: bool = True):
    """Principled plasticine: mottled base colour, soft waxy sheen, noise bump. Returns the BSDF socket."""
    pb = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if base_socket is not None:
        nt.links.new(base_socket, pb.inputs["Base Color"])
    elif var > 0.0:
        nt.links.new(add_variation(nt, lit_rgb, var, (0.35, 0.35, 0.35)), pb.inputs["Base Color"])
    else:
        pb.inputs["Base Color"].default_value = (lit_rgb[0], lit_rgb[1], lit_rgb[2], 1.0)
    pb.inputs["Roughness"].default_value = 0.2 if glossy else rough
    pb.inputs["Specular IOR Level"].default_value = 0.45
    pb.inputs["Coat Weight"].default_value = 0.4 if glossy else 0.1
    pb.inputs["Coat Roughness"].default_value = 0.15 if glossy else 0.45
    if bump > 0.0:
        nt.links.new(_clay_bump(nt, bump, boil), pb.inputs["Normal"])
    return pb.outputs["BSDF"]


def add_haze_shader(nt, shader_socket, strength: float = 1.0):
    """Shader version of add_haze: mix the shader toward an emission of the haze colour by strength * (1 - exp(-dist / D))."""
    cam = nt.nodes.new("ShaderNodeCameraData")
    dist = nt.nodes.new("ShaderNodeValue")
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = 'DIVIDE'
    neg = nt.nodes.new("ShaderNodeMath")
    neg.operation = 'MULTIPLY'
    neg.inputs[1].default_value = -1.0
    ex = nt.nodes.new("ShaderNodeMath")
    ex.operation = 'EXPONENT'
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    sc_ = nt.nodes.new("ShaderNodeMath")
    sc_.operation = 'MULTIPLY'
    sc_.inputs[1].default_value = strength
    hz = nt.nodes.new("ShaderNodeRGB")
    emit = nt.nodes.new("ShaderNodeEmission")
    mixs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cam.outputs["View Distance"], div.inputs[0])
    nt.links.new(dist.outputs[0], div.inputs[1])
    nt.links.new(div.outputs[0], neg.inputs[0])
    nt.links.new(neg.outputs[0], ex.inputs[0])
    nt.links.new(ex.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], sc_.inputs[0])
    nt.links.new(sc_.outputs[0], mixs.inputs["Fac"])
    nt.links.new(hz.outputs[0], emit.inputs["Color"])
    nt.links.new(shader_socket, mixs.inputs[1])
    nt.links.new(emit.outputs[0], mixs.inputs[2])
    HAZE_RGB.append(hz)
    HAZE_DIST.append(dist)
    return mixs.outputs[0]


def make_clay(name: str, lit_rgb, haze: bool = False, var: float = CLAY_MOTTLE, rough: float = 0.62, glossy: bool = False, bump: float = 1.0):
    boil = not name.startswith(STATIC_PREFIXES)
    if _existing(name) is not None:
        return _existing(name)
    mat = _new_material(name)
    nt = mat.node_tree
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    sh = _clay_shader(nt, lit_rgb, None, var, rough, glossy, bump, boil)
    if haze:
        sh = add_haze_shader(nt, sh, CLAY_HAZE)
    nt.links.new(sh, out_n.inputs["Surface"])
    return mat


def make_toon(name: str, lit_rgb, shade_rgb, ink_rgb=None, ink_f=0.0, rim=0.0,
              var=0.0, var_scale=(1.0, 1.0, 1.0), haze=False, hi=0.0) -> bpy.types.Material:
    """film.pov Toon()/ToonV(): Diffuse(sun only) -> Shader to RGB -> hard step -> mix(shade, lit) -> [aoi ink] -> [haze] -> Emission.
    ink_f is POV's F (fraction of the local radius); 0 = no outline."""
    if STYLE == 'clay':
        return make_clay(name, lit_rgb, haze=haze, var=max(var, CLAY_MOTTLE), glossy=hi > 0.0)
    if _existing(name) is not None:
        return _existing(name)
    mat = _new_material(name)
    nt = mat.node_tree
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.inputs["Color1"].default_value = (shade_rgb[0], shade_rgb[1], shade_rgb[2], 1.0)
    lit_eff = pov_lit(lit_rgb, shade_rgb)
    if hi > 0.0:
        lit_hi = pov_lit(tuple(lit_rgb[i] + (1.0 - lit_rgb[i]) * 0.32 * hi for i in range(3)), shade_rgb)
        nt.links.new(add_highlight(nt, lit_eff, lit_hi), mix.inputs["Color2"])
    elif var > 0.0:
        nt.links.new(add_variation(nt, lit_eff, var, var_scale), mix.inputs["Color2"])
    else:
        mix.inputs["Color2"].default_value = (lit_eff[0], lit_eff[1], lit_eff[2], 1.0)
    nt.links.new(cel_step(nt), mix.inputs["Fac"])
    col = mix.outputs["Color"]
    if ink_f > 0.0 and ink_rgb is not None:
        col = add_ink(nt, col, ink_rgb, ink_f)
    if haze:
        col = add_haze(nt, col)
    nt.links.new(col, emit.inputs["Color"])
    nt.links.new(emit.outputs[0], out_n.inputs[0])
    mat["rim"] = float(rim)
    return mat


def make_flat_mat(name: str, rgb, haze: bool = True) -> bpy.types.Material:
    """Unlit flat emission material matching POV-Ray's FlatTex macro (POV's fog applies to flat surfaces too)."""
    if STYLE == 'clay' and max(rgb) <= 1.0:  # dark beads / lines become clay; values > 1 (glints, pollen, catchlights) stay emissive
        return make_clay(name, rgb, haze=haze, var=0.0, rough=0.5, glossy=max(rgb) < 0.12, bump=0.5)
    if _existing(name) is not None:
        return _existing(name)
    mat = _new_material(name)
    nt = mat.node_tree
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    if haze:
        col = nt.nodes.new("ShaderNodeRGB")
        col.outputs[0].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        nt.links.new(add_haze(nt, col.outputs[0]), emit.inputs["Color"])
    else:
        emit.inputs["Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    nt.links.new(emit.outputs[0], out_n.inputs[0])
    return mat


CHEEK_ALPHA = []  # Value nodes: opacity of the blush discs, 0.75 * blush (film.pov: rgbt <.., 1 - 0.75*A_BLUSH>)


def make_cheek_mat(name: str, rgb) -> bpy.types.Material:
    """Blush disc: flat colour with transparency (POV pigment rgbt), mixed over whatever is behind it."""
    if _existing(name) is not None:
        return _existing(name)
    mat = _new_material(name)
    nt = mat.node_tree
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    col = nt.nodes.new("ShaderNodeRGB")
    col.outputs[0].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    nt.links.new(add_haze(nt, col.outputs[0]), emit.inputs["Color"])
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    alpha = nt.nodes.new("ShaderNodeValue")
    mixs = nt.nodes.new("ShaderNodeMixShader")  # Fac 0 -> first shader (clear), 1 -> second (colour)
    nt.links.new(alpha.outputs[0], mixs.inputs["Fac"])
    nt.links.new(clear.outputs[0], mixs.inputs[1])
    nt.links.new(emit.outputs[0], mixs.inputs[2])
    nt.links.new(mixs.outputs[0], out_n.inputs[0])
    if STYLE == 'clay':  # pink clay instead of the emissive disc, same transparency mix
        for lk in list(nt.links):
            if lk.to_socket == mixs.inputs[2]:
                nt.links.remove(lk)
        nt.links.new(_clay_shader(nt, rgb, None, 0.0, 0.55, False, 0.4), mixs.inputs[2])
    CHEEK_ALPHA.append(alpha)
    return mat


def assign_toon(obj: bpy.types.Object, mat: bpy.types.Material):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


# ---------------------------------------------------------------------------------------------------------------------
# Tube mesh along a Catmull-Rom path with per-point radii: film.pov's sphere_sweep { cubic_spline ... } (the antenna).
# A bevelled curve object gave neither the aoi ink band (its normals) nor POV's smooth path/taper (POLY spline = polyline).
# ---------------------------------------------------------------------------------------------------------------------
TUBE_RINGS_PER_SEG = 6
TUBE_SIDES = 14


def _catmull_rom(pts, n_per_seg):
    """Uniform Catmull-Rom through pts (m, k), end points reflected; returns (m-1)*n_per_seg + 1 samples."""
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    t = np.arange(n_per_seg, dtype=np.float64) / n_per_seg
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        tt = t[:, None]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * tt + (2 * p0 - 5 * p1 + 4 * p2 - p3) * tt ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * tt ** 3))
    out.append(pts[-1][None, :])
    return np.vstack(out)


def make_tube(name: str, n_points: int):
    """Open smooth-shaded tube mesh, TUBE_SIDES around, rings along a Catmull-Rom path through n_points control points."""
    rings = (n_points - 1) * TUBE_RINGS_PER_SEG + 1
    faces = []
    for r in range(rings - 1):
        for k in range(TUBE_SIDES):
            a, b = r * TUBE_SIDES + k, r * TUBE_SIDES + (k + 1) % TUBE_SIDES
            faces.append((a, b, b + TUBE_SIDES, a + TUBE_SIDES))
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0.0, 0.0, 0.0)] * (rings * TUBE_SIDES), [], faces)
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def pose_tube(obj, pts_bl, radii):
    """pts_bl: (m, 3) control points in Blender coordinates, radii: (m,). Rewrites the vertices."""
    pts = np.asarray(pts_bl, dtype=np.float64)
    rad = np.asarray(radii, dtype=np.float64)[:, None]
    c = _catmull_rom(pts, TUBE_RINGS_PER_SEG)
    r = _catmull_rom(rad, TUBE_RINGS_PER_SEG)[:, 0]
    t = np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    ref0 = np.array([1.0, 0.0, 0.0]) if abs(t[0, 0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    n1 = np.empty_like(t)
    v0 = np.cross(t[0], ref0)
    n1[0] = v0 / (np.linalg.norm(v0) + 1e-12)
    for i in range(1, len(t)):
        v = n1[i - 1] - np.dot(n1[i - 1], t[i]) * t[i]      # parallel transport: previous normal projected into the new normal plane (no jumps)
        n1[i] = v / (np.linalg.norm(v) + 1e-12)
    n2 = np.cross(t, n1)
    a = np.linspace(0.0, 2.0 * np.pi, TUBE_SIDES, endpoint=False)
    ring = np.cos(a)[None, :, None] * n1[:, None, :] + np.sin(a)[None, :, None] * n2[:, None, :]
    co = c[:, None, :] + r[:, None, None] * ring
    obj.data.vertices.foreach_set('co', co.astype(np.float32).ravel())
    obj.data.update()


def _lump(obj, amp: float):
    """Clay mode: nothing hand-made is a perfect sphere. Low-frequency radial lumpiness, different for every object name."""
    import zlib
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(n, 3)
    r = np.linalg.norm(co, axis=1, keepdims=True)
    d = co / np.maximum(r, 1e-9)
    rng = np.random.default_rng(zlib.crc32(obj.name.encode()))
    noise = np.zeros((n, 1), dtype=np.float32)
    for w in (1.0, 0.6, 0.35):
        k = rng.uniform(1.5, 4.5, 3) * w * 1.6
        noise += (w * np.sin(d @ k + rng.uniform(0, 6.28)))[:, None]
    noise /= 1.95
    me.vertices.foreach_set('co', (co * (1.0 + amp * noise)).astype(np.float32).ravel())
    me.update()


def create_uv_sphere(name: str, radius: float = 1.0, segments: int = 64, ring_count: int = 32, radii=None, lumpy: float = 0.0) -> bpy.types.Object:
    """UV sphere, smooth shaded. radii=(rx, ry, rz) in BLENDER axis order bakes an ellipsoid into the mesh, so that the
    outline thickness stays uniform (object scale stays 1)."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=segments, ring_count=ring_count, location=(0, 0, 0))
    obj = bpy.context.object
    obj.name = name
    if radii is not None:
        obj.data.transform(mathutils.Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0)))
    if lumpy > 0.0 and STYLE == 'clay':
        _lump(obj, lumpy)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


# -----------------------------------------------------------------------------
# SCENE BUILDERS (Small, modular functions)
# -----------------------------------------------------------------------------
def build_ground() -> bpy.types.Object:
    """One huge plane; the dirt path and the grass are computed in the shader from the world position, exactly like
    film.pov (fPathD, noise wobble), as a HARD step so the path edge is crisp."""
    bpy.ops.mesh.primitive_plane_add(size=2000.0, location=(0, 0, 0))
    ground = bpy.context.object
    ground.name = "Ground"

    mat = _new_material("ground_mat")
    nt = mat.node_tree

    def math(op, a=None, b=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    x = sep.outputs["X"]
    zp = sep.outputs["Y"]  # Blender y is POV z

    # fPathD(x, z) = abs(z - (0.35 + 0.17*(x + 0.8) + 0.25*sin(0.5*x))) + max(0, x - 0.9)*2.5
    t1 = math('MULTIPLY', math('ADD', x, 0.8), 0.17)
    t2 = math('MULTIPLY', math('SINE', math('MULTIPLY', x, 0.5)), 0.25)
    curve = math('ADD', math('ADD', t1, t2), 0.35)
    d1 = math('ABSOLUTE', math('SUBTRACT', zp, curve))
    d2 = math('MULTIPLY', math('MAXIMUM', math('SUBTRACT', x, 0.9), 0.0), 2.5)
    d = math('ADD', d1, d2)

    # wobble: 0.26 * (f_noise3d(x*2.4, 0, z*2.4) - 0.5); Blender's noise has a smaller amplitude than POV's, hence NOISE_GAIN
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(math('MULTIPLY', x, 2.4), comb.inputs["X"])
    nt.links.new(math('MULTIPLY', zp, 2.4), comb.inputs["Z"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.0
    noise.inputs["Detail"].default_value = 1.0
    nt.links.new(comb.outputs[0], noise.inputs["Vector"])
    wob = math('MULTIPLY', math('SUBTRACT', noise.outputs["Fac"], 0.5), 0.26 * PATH_NOISE_GAIN)

    e = math('ADD', math('SUBTRACT', d, 0.34), wob)
    dirt = math('LESS_THAN', e, 0.0)  # 1 on the path (dirt), 0 on grass

    # lit colours with painterly variation (CelTexV), shade colours plain
    grass_lit = add_variation(nt, pov_lit(GrassLit, GrassShd), 0.28, (3.0, 1.0, 2.0))
    dirt_lit = add_variation(nt, pov_lit(DirtLit, DirtShd), 0.18, (1.2, 1.0, 0.8))
    lit = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(dirt, lit.inputs["Fac"])
    nt.links.new(grass_lit, lit.inputs["Color1"])
    nt.links.new(dirt_lit, lit.inputs["Color2"])
    shd = nt.nodes.new("ShaderNodeMixRGB")
    shd.inputs["Color1"].default_value = (*GrassShd, 1.0)
    shd.inputs["Color2"].default_value = (*DirtShd, 1.0)
    nt.links.new(dirt, shd.inputs["Fac"])

    if STYLE == 'clay':  # a slab of green clay with a dirt-coloured path laid in it
        out_c = nt.nodes.new("ShaderNodeOutputMaterial")
        sh = _clay_shader(nt, None, lit.outputs["Color"], rough=0.78, bump=1.4, boil=False)
        nt.links.new(add_haze_shader(nt, sh, CLAY_HAZE), out_c.inputs["Surface"])
        ground.data.materials.append(mat)
        return ground

    cel = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(cel_step(nt), cel.inputs["Fac"])
    nt.links.new(shd.outputs["Color"], cel.inputs["Color1"])
    nt.links.new(lit.outputs["Color"], cel.inputs["Color2"])

    emit = nt.nodes.new("ShaderNodeEmission")
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(add_haze(nt, cel.outputs["Color"]), emit.inputs["Color"])
    nt.links.new(emit.outputs[0], out_n.inputs[0])

    ground.data.materials.append(mat)
    return ground


def build_mound() -> bpy.types.Object:
    """Build the dirt mound sphere next to the seed spot."""
    mound = create_uv_sphere("Mound", radius=1.0, lumpy=0.05)
    mat = make_toon("mound_mat", DirtLit, DirtShd, MoundInk, ink_f=F_MOUND, rim=0.8, var=0.2, var_scale=(0.2, 0.2, 0.2), haze=True)
    assign_toon(mound, mat)
    mound.location = P(SeedP_pov)
    return mound


def build_world_and_light():
    """Build the world sky gradient background and directional sun light."""
    sc = bpy.context.scene

    # Sun Light
    light_data = bpy.data.lights.new(name="SunLight", type='SUN')
    # Sun strength pi: a white Lambert surface facing the sun has radiance 1.0 (L = albedo * E / pi), so the cel ramp
    # threshold can sit just above 0 and the lit/shade terminator lands at N.L = 0 like POV-Ray's brilliance-0 diffuse.
    light_data.energy = math.pi
    if STYLE == 'clay':
        light_data.energy = CLAY_SUN
        light_data.angle = math.radians(CLAY_SUN_ANGLE)
        light_data.use_shadow_jitter = True  # soft penumbra, resolved by the TAA samples
    light_obj = bpy.data.objects.new(name="SunLight", object_data=light_data)
    sc.collection.objects.link(light_obj)

    # World Sky Background
    world = bpy.data.worlds.new("ToonWorld")
    world.use_nodes = True
    sc.world = world
    nt = world.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    # The sky must be seen by camera rays only. If the world also lights the scene, ambient sky light lifts the
    # shadow side of every Diffuse->ShaderToRGB cel material above the ramp threshold and the two-tone look is lost.
    bg_dark = nt.nodes.new("ShaderNodeBackground")
    bg_dark.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bg_dark.inputs["Strength"].default_value = 0.0
    lpath = nt.nodes.new("ShaderNodeLightPath")
    cam_mix = nt.nodes.new("ShaderNodeMixShader")  # Fac 0 -> first shader (dark), 1 -> second (sky)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"

    # SkyHor at 0.0, SkyMid at 0.10, SkyZen at 0.45
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements.new(0.10)
    ramp.color_ramp.elements[1].position = 0.10
    ramp.color_ramp.elements.new(0.45)
    ramp.color_ramp.elements[2].position = 0.45

    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])

    def wmath(op, a=None, b=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    # POV ground fog also tints the sky near the horizon: tau = k / sin(elevation), haze fraction 1 - exp(-tau)
    k_node = nt.nodes.new("ShaderNodeValue")
    sky_haze_rgb = nt.nodes.new("ShaderNodeRGB")
    tau = wmath('DIVIDE', k_node.outputs[0], wmath('MAXIMUM', sep.outputs["Z"], 0.002))
    frac = wmath('SUBTRACT', 1.0, wmath('EXPONENT', wmath('MULTIPLY', tau, -1.0)))
    sky_mix = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(frac, sky_mix.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], sky_mix.inputs["Color1"])
    nt.links.new(sky_haze_rgb.outputs[0], sky_mix.inputs["Color2"])
    HAZE_RGB.append(sky_haze_rgb)
    SKY_K.append(k_node)
    nt.links.new(sky_mix.outputs["Color"], bg.inputs["Color"])
    nt.links.new(lpath.outputs["Is Camera Ray"], cam_mix.inputs["Fac"])
    nt.links.new(bg_dark.outputs[0], cam_mix.inputs[1])
    nt.links.new(bg.outputs[0], cam_mix.inputs[2])
    nt.links.new(cam_mix.outputs[0], out_n.inputs[0])
    if STYLE == 'clay':  # the sky is also the fill light: non-camera rays see the sky colours at CLAY_FILL strength instead of black
        nt.links.new(sky_mix.outputs["Color"], bg_dark.inputs["Color"])
        bg_dark.inputs["Strength"].default_value = CLAY_FILL
        FILL_NODES.append(bg_dark)

    return light_obj, ramp


def build_camera() -> bpy.types.Object:
    """Build the perspective camera configured for horizontal FOV."""
    cam_data = bpy.data.cameras.new("FilmCamera")
    cam_data.type = 'PERSP'
    cam_data.sensor_fit = 'HORIZONTAL'
    if STYLE == 'clay':
        cam_data.dof.use_dof = True
        cam_data.dof.aperture_fstop = CLAY_FSTOP
    cam_obj = bpy.data.objects.new("FilmCamera", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    return cam_obj


def build_eye(side_name: str, sign: int, parent_obj: bpy.types.Object) -> dict:
    """Build the eye rig for one side (-1 left, +1 right) parented to bloop_root."""
    parts = {}

    # Eyeball
    eyeball = create_uv_sphere(f"eyeball_{side_name}", radii=(0.165, 0.13, 0.215))
    eyeball.parent = parent_obj
    eye_mat = make_toon(f"eye_mat_{side_name}", EyeLit, EyeShd, InkC, ink_f=F_EYE, haze=True)
    assign_toon(eyeball, eye_mat)
    parts['eyeball'] = eyeball

    # Iris
    iris = create_uv_sphere(f"iris_{side_name}", radii=(0.088, 0.035, 0.098), segments=32, ring_count=16)
    iris.parent = parent_obj
    iris_mat = make_toon(f"iris_mat_{side_name}", IrisLit, IrisShd, InkC, ink_f=F_IRIS, haze=True)
    assign_toon(iris, iris_mat)
    parts['iris'] = iris

    # Pupil
    pupil = create_uv_sphere(f"pupil_{side_name}", radius=1.0)
    pupil.parent = parent_obj
    pupil_mat = make_flat_mat(f"pupil_mat_{side_name}", PupilCol)
    pupil.data.materials.append(pupil_mat)
    parts['pupil'] = pupil

    # Catchlights
    cl1 = create_uv_sphere(f"catchlight1_{side_name}", radius=1.0)
    cl1.parent = parent_obj
    cl1.data.materials.append(make_flat_mat("cl1_mat", (1.3, 1.3, 1.25)))
    parts['cl1'] = cl1
    cl1.visible_shadow = False

    cl2 = create_uv_sphere(f"catchlight2_{side_name}", radius=1.0)
    cl2.parent = parent_obj
    cl2.data.materials.append(make_flat_mat("cl2_mat", (1.1, 1.1, 1.1)))
    parts['cl2'] = cl2
    cl2.visible_shadow = False

    # Upper eyelid: film.pov intersection { sphere scaled LS; plane { -y, -Hc rotate z*(s*BrowT*-9) } }. The ellipsoid is built
    # once; each frame the vertices on the removed side of the cut plane are projected onto the plane (closed, flat cut).
    lid_obj = create_uv_sphere(f"lid_{side_name}", radii=(0.178, 0.165, 0.229), segments=48, ring_count=24)
    lid_obj.parent = parent_obj
    lid_mat = make_toon("bloop_lid_mat", BodyLit, BodyShd, InkC, ink_f=F_LID, haze=True)
    assign_toon(lid_obj, lid_mat)
    parts['lid'] = lid_obj
    nv = len(lid_obj.data.vertices)
    base = np.empty(nv * 3, dtype=np.float32)
    lid_obj.data.vertices.foreach_get('co', base)
    parts['lid_base'] = base.reshape(nv, 3)

    # Brow
    brow = create_uv_sphere(f"brow_{side_name}", radii=(0.105, 0.03, 0.03), segments=32, ring_count=16)
    brow.parent = parent_obj
    brow_mat = make_toon(f"brow_mat_{side_name}", BrowLit, BrowShd, InkC, ink_f=F_BROW, haze=True)
    assign_toon(brow, brow_mat)
    parts['brow'] = brow

    # Closed-eye curve (used when blink / EyeClosed)
    curve_data = bpy.data.curves.new(f"closed_eye_curve_{side_name}", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.bevel_depth = 0.014
    curve_data.bevel_resolution = 4
    curve_data.materials.append(make_flat_mat(f"closed_eye_mat_{side_name}", InkC))
    spline = curve_data.splines.new('POLY')
    spline.points.add(6)  # 7 points total
    closed_eye_obj = bpy.data.objects.new(f"closed_eye_{side_name}", curve_data)
    bpy.context.scene.collection.objects.link(closed_eye_obj)
    closed_eye_obj.parent = parent_obj
    closed_eye_obj.hide_render = True
    parts['closed_eye'] = closed_eye_obj
    closed_eye_obj.visible_shadow = False

    return parts


def build_arm(side_name: str, sign: int, parent_obj: bpy.types.Object) -> dict:
    """Build the arm rig (forearm segment and hand sphere) parented to bloop_root."""
    parts = {}
    body_mat = make_toon("bloop_arm_mat", BodyLit, BodyShd, InkC, ink_f=F_ARM, rim=1.0, haze=True)

    # Arm cylinder connecting shoulder Sh to hand Hd
    bpy.ops.mesh.primitive_cylinder_add(radius=0.065, depth=1.0, location=(0, 0, 0))
    arm_cyl = bpy.context.object
    arm_cyl.name = f"arm_cyl_{side_name}"
    arm_cyl.parent = parent_obj
    assign_toon(arm_cyl, body_mat)
    parts['cyl'] = arm_cyl

    # Hand sphere
    hand = create_uv_sphere(f"hand_{side_name}", radius=0.088)
    hand.parent = parent_obj
    assign_toon(hand, body_mat)
    parts['hand'] = hand

    return parts


def build_bloop() -> dict:
    """Build Bloop's complete object hierarchy with all channels supported."""
    bloop = {}

    # Root empty for global positioning, squashing, leaning and yawing
    root = bpy.data.objects.new("bloop_root", None)
    root.rotation_mode = 'XYZ'
    bpy.context.scene.collection.objects.link(root)
    bloop['root'] = root

    # Body sphere (radius BR = 0.62)
    body = create_uv_sphere("bloop_body", radius=0.62)
    body.parent = root
    body.location = (0.0, 0.0, 0.62)
    body_mat = make_toon("bloop_body_mat", BodyLit, BodyShd, InkC, ink_f=F_BODY, rim=1.0, haze=True)
    assign_toon(body, body_mat)
    bloop['body'] = body

    # Feet (left and right)
    foot_mat = make_toon("bloop_foot_mat", FootLit, FootShd, InkC, ink_f=F_FOOT, rim=1.0, haze=True)
    for s, name in [(-1, 'foot_l'), (1, 'foot_r')]:
        f_obj = create_uv_sphere(f"bloop_{name}", radii=(0.19, 0.26, 0.10))
        f_obj.parent = root
        assign_toon(f_obj, foot_mat)
        bloop[name] = f_obj

    # Eyes
    bloop['eye_l'] = build_eye('l', -1, root)
    bloop['eye_r'] = build_eye('r', 1, root)

    # Cheeks / blush
    cheek_mat = make_cheek_mat("bloop_cheek_mat", CheekCol)
    for s, name in [(-1, 'cheek_l'), (1, 'cheek_r')]:
        ch_obj = create_uv_sphere(f"bloop_{name}", radius=1.0)
        ch_obj.parent = root
        ch_obj.data.materials.append(cheek_mat)
        bloop[name] = ch_obj
        ch_obj.visible_shadow = False

    # Mouth: smile curve + open mouth cavity/tongue
    mouth_curve_data = bpy.data.curves.new("bloop_mouth_curve", type='CURVE')
    mouth_curve_data.dimensions = '3D'
    mouth_curve_data.bevel_depth = 0.019
    mouth_curve_data.bevel_resolution = 4
    mouth_curve_data.materials.append(make_flat_mat("mouth_ink_mat", InkC))
    mouth_spline = mouth_curve_data.splines.new('POLY')
    mouth_spline.points.add(6)  # 7 points total
    mouth_curve_obj = bpy.data.objects.new("bloop_mouth_curve", mouth_curve_data)
    bpy.context.scene.collection.objects.link(mouth_curve_obj)
    mouth_curve_obj.parent = root
    bloop['mouth_curve'] = mouth_curve_obj

    # Open mouth cavity and tongue
    mopen_cavity = create_uv_sphere("bloop_mopen_cavity", radius=1.0)
    mopen_cavity.parent = root
    mopen_cavity.data.materials.append(make_toon("mouth_cavity_mat", MouthLit, MouthShd, InkC, ink_f=F_MOUTH, haze=True))
    mopen_cavity.hide_render = True
    bloop['mopen_cavity'] = mopen_cavity
    nvc = len(mopen_cavity.data.vertices)
    cbase = np.empty(nvc * 3, dtype=np.float32)
    mopen_cavity.data.vertices.foreach_get('co', cbase)
    bloop['cavity_base'] = cbase.reshape(nvc, 3)

    mopen_tongue = create_uv_sphere("bloop_mopen_tongue", radius=1.0)
    mopen_tongue.parent = root
    mopen_tongue.data.materials.append(make_toon("mouth_tongue_mat", TongueLit, TongueShd, InkC, ink_f=F_TONGUE, haze=True))
    mopen_tongue.hide_render = True
    bloop['mopen_tongue'] = mopen_tongue

    # Arms (left and right)
    bloop['arm_l'] = build_arm('l', -1, root)
    bloop['arm_r'] = build_arm('r', 1, root)

    # Springy antenna
    ant_stem_mat = make_toon("bloop_ant_stem_mat", FootLit, FootShd, InkC, ink_f=F_STEM, rim=1.0, haze=True)
    ant_stem_obj = make_tube("bloop_antenna_stem", 5)
    ant_stem_obj.parent = root
    assign_toon(ant_stem_obj, ant_stem_mat)
    bloop['antenna_stem'] = ant_stem_obj

    ant_tip = create_uv_sphere("bloop_antenna_tip", radius=0.088)
    ant_tip.parent = root
    ant_tip_mat = make_toon("bloop_ant_tip_mat", lin((1.0, 0.86, 0.25)), lin((0.95, 0.55, 0.20)), InkC, ink_f=F_TIP, rim=1.0, haze=True, hi=1.0)
    assign_toon(ant_tip, ant_tip_mat)
    bloop['antenna_tip'] = ant_tip

    # Emanata lines (4 surprise lines)
    emanata_lines = []
    emanata_mat = make_flat_mat("bloop_emanata_mat", InkC)
    for k in range(4):
        cdata = bpy.data.curves.new(f"bloop_emanata_{k}", type='CURVE')
        cdata.dimensions = '3D'
        cdata.bevel_depth = 0.022
        cdata.bevel_resolution = 3
        cdata.materials.append(emanata_mat)
        sp = cdata.splines.new('POLY')
        sp.points.add(1)  # 2 points
        e_obj = bpy.data.objects.new(f"bloop_emanata_{k}", cdata)
        bpy.context.scene.collection.objects.link(e_obj)
        e_obj.parent = root
        e_obj.hide_render = True
        emanata_lines.append(e_obj)
        e_obj.visible_shadow = False
    bloop['emanata'] = emanata_lines

    return bloop


# -----------------------------------------------------------------------------
# PER-FRAME UPDATE / POSING
# -----------------------------------------------------------------------------
def stop_motion(frame: int, scene_data: dict):
    """Claymation: a new random 'touch' of the clay for every pose. The bump noise offset boils; Bloop and the mound get a tiny nudge.
    Only objects whose transform is set absolutely every frame may be jittered (no random walk)."""
    pose = (frame - 1) // HOLD
    rng = np.random.default_rng(1000 + pose)
    off = tuple(float(v) for v in rng.uniform(-1.0, 1.0, 3) * CLAY_BOIL)
    for mp in BOIL_MAP:
        mp.inputs["Location"].default_value = off
    root = scene_data['bloop']['root']
    root.location = root.location + mathutils.Vector(tuple(rng.normal(0.0, 0.0025, 3)))
    root.rotation_euler = tuple(r + float(d) for r, d in zip(root.rotation_euler, rng.normal(0.0, math.radians(0.35), 3)))
    k = 1.0 + float(rng.normal(0.0, 0.004))
    root.scale = (root.scale[0] * k, root.scale[1] * k, root.scale[2] * k)
    mound = scene_data['mound']
    mound.location = mound.location + mathutils.Vector(tuple(rng.normal(0.0, 0.002, 3)))


def update_frame(frame: int, chans: dict, scene_data: dict):
    """Update all object transforms, materials, curves and channels for the given frame."""
    T = chans.get('time', 0.0)
    M = chans.get('mood', 0.0)
    set_haze(M, chans.get('camy', 1.0))

    # 1. Update Camera
    cam = scene_data['camera']
    cam_pos = (chans.get('camx', 4.831), chans.get('camy', 1.076), chans.get('camz', -1.492))
    cam_look = (chans.get('lookx', 0.884), chans.get('looky', 0.541), chans.get('lookz', 0.850))
    cam_pos_bl = P(cam_pos)
    cam_look_bl = P(cam_look)
    cam.location = cam_pos_bl

    direction = cam_look_bl - cam_pos_bl
    if direction.length > 1e-4:
        cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    fov_deg = chans.get('fov', 44.0)
    cam.data.angle_x = math.radians(fov_deg)
    if STYLE == 'clay':  # focus on Bloop's face (film.pov / anim.py: face = (bx, by + 0.75, bz)); snail/both focus comes with the Sol module
        face = (chans.get('bx', 0.0), chans.get('by', 0.0) + 0.75, chans.get('bz', 0.0))
        cam.data.dof.focus_distance = max(0.3, math.dist(cam_pos, face))

    # 2. Update Light & Sky colours
    sun_dir_pov = mathutils.Vector((chans.get('keyx', 0.2), chans.get('keyy', 0.62), chans.get('keyz', -0.75))).normalized()
    sun_dir_bl = P(sun_dir_pov).normalized()
    light_obj = scene_data['light']
    light_obj.rotation_euler = (-sun_dir_bl).to_track_quat('-Z', 'Y').to_euler()

    set_hi_dir(sun_dir_pov, cam_pos, cam_look)
    if STYLE == 'clay':  # sunset glows instead of sulking: more sun, more fill, plus exposure, all following the mood channel
        light_obj.data.energy = CLAY_SUN * (1.0 + 0.9 * M)
        for n in FILL_NODES:
            n.inputs["Strength"].default_value = CLAY_FILL * (1.0 + 1.3 * M)
        bpy.context.scene.view_settings.exposure = float(os.environ.get('CLAY_SUNSET_EV', '0.7')) * M
    light_col = mix3((1.00, 0.97, 0.88), (1.06, 0.88, 0.52), (1.05, 0.66, 0.42), M)
    light_obj.data.color = light_col[:3]

    sky_hor = lin(mix3((0.96, 0.92, 0.80), (1.00, 0.84, 0.38), (1.00, 0.70, 0.42), M))
    sky_mid = lin(mix3((0.58, 0.78, 0.95), (0.96, 0.80, 0.36), (0.80, 0.42, 0.50), M))
    sky_zen = lin(mix3((0.30, 0.56, 0.90), (0.22, 0.46, 0.86), (0.20, 0.20, 0.50), M))

    sky_ramp = scene_data['sky_ramp']
    sky_ramp.color_ramp.elements[0].color = (*sky_hor, 1.0)
    sky_ramp.color_ramp.elements[1].color = (*sky_mid, 1.0)
    sky_ramp.color_ramp.elements[2].color = (*sky_zen, 1.0)
    sky_ramp.color_ramp.elements[3].color = (*sky_zen, 1.0)  # POV: [0.45 SkyZen] [1.00 SkyZen]

    # 3. Update Dirt Mound
    mound = scene_data['mound']
    a_mound = chans.get('mound', 0.0)
    a_bulge = chans.get('bulge', 0.0)
    if a_mound > 0.01:
        mound.hide_render = False
        m_scale_factor = 0.6 + 0.4 * min(1.0, a_mound)
        sx = 0.30 * m_scale_factor
        sy = (0.24 * a_mound + 0.14 * a_bulge) * m_scale_factor
        sz = 0.27 * m_scale_factor
        # Map POV scale (sx, sy, sz) to Blender (sx, sz, sy)
        mound.scale = (sx, sz, sy)
        shift_x = 0.025 * a_bulge * math.sin(math.radians(T * 90.0))
        mound.location = P(SeedP_pov[0] + shift_x, SeedP_pov[1], SeedP_pov[2])
    else:
        mound.hide_render = True

    # 4. Update Bloop Character
    bloop = scene_data['bloop']
    root = bloop['root']

    # Squash, smear, lean, yaw, position
    a_sq = chans.get('sq', 0.0)
    a_smear = chans.get('smear', 0.0)
    sy_body = max(0.35, 1.0 + a_sq)
    sxz_body = 1.0 / math.sqrt(sy_body)

    # Scale in Blender: X=sxz*(1+0.85*smear), Y=sxz, Z=sy*(1-0.18*smear)
    root.scale = (
        sxz_body * (1.0 + 0.85 * a_smear),
        sxz_body,
        sy_body * (1.0 - 0.18 * a_smear)
    )

    lean_f = chans.get('leanf', 0.0)
    lean_s = chans.get('leans', 0.0)
    yaw = chans.get('yaw', 0.0)

    # Rotations derived: rot_x = +leanf, rot_y = -leans, rot_z = -yaw
    root.rotation_euler = (
        math.radians(lean_f),
        math.radians(-lean_s),
        math.radians(-yaw)
    )

    bx = chans.get('bx', 0.0)
    by = chans.get('by', 0.0)
    bz = chans.get('bz', 0.0)
    root.location = P(bx, by, bz)

    # Feet
    foot_l = chans.get('footl', 0.0)
    foot_r = chans.get('footr', 0.0)
    for s, name, lift in [(-1, 'foot_l', foot_l), (1, 'foot_r', foot_r)]:
        f_obj = bloop[name]
        # POV translate <s*0.26, 0.08 + 0.17*Lift, -0.12> -> Blender P
        f_obj.location = P(s * 0.26, 0.08 + 0.17 * lift, -0.12)
        # POV rotate x*(-25*Lift) -> Blender rotate X by -(-25*Lift) = +25*Lift
        f_obj.rotation_euler = (math.radians(25.0 * lift), 0.0, 0.0)

    # Eyes & Brows
    a_lid = chans.get('lid', 0.0)
    a_lidl = chans.get('lidl', 0.0)
    a_lidr = chans.get('lidr', 0.0)
    a_blink = chans.get('blink', 0.0)
    lid_l = clamp01(max(a_lid + a_lidl, a_blink))
    lid_r = clamp01(max(a_lid + a_lidr, a_blink))

    a_eyex = chans.get('eyex', 0.0)
    a_eyey = chans.get('eyey', 0.0)
    a_pup = chans.get('pup', 1.0)
    a_lowlid = chans.get('lowlid', 0.0)

    BC_pov = mathutils.Vector((0.0, 0.62, 0.0))
    BR = 0.62
    LS_pov = mathutils.Vector((0.178, 0.229, 0.165))
    EX = a_eyex * 0.068
    EY = a_eyey * 0.085

    for s, eye_dict, lid_val, brow_h, brow_t in [
        (-1, bloop['eye_l'], lid_l, chans.get('browlh', 0.0), chans.get('browlt', 0.0)),
        (1, bloop['eye_r'], lid_r, chans.get('browrh', 0.0), chans.get('browrt', 0.0)),
    ]:
        D_pov = mathutils.Vector((0.34 * s, 0.30, -1.0)).normalized()
        EC_pov = BC_pov + 0.545 * D_pov
        EC_bl = P(EC_pov)

        Hc = LS_pov.y * (1.0 - 2.0 * lid_val)
        Lc = (-LS_pov.y + a_lowlid * 0.42) if a_lowlid > 0.01 else -LS_pov.y
        eye_closed = (lid_val >= 0.85) or (a_lowlid > 0.01 and Hc <= Lc + 0.015)

        if eye_closed:
            # Hide open eye components
            eye_dict['eyeball'].hide_render = True
            eye_dict['iris'].hide_render = True
            eye_dict['pupil'].hide_render = True
            eye_dict['cl1'].hide_render = True
            eye_dict['cl2'].hide_render = True
            eye_dict['lid'].hide_render = True

            # Closed eye curve
            closed_eye = eye_dict['closed_eye']
            closed_eye.hide_render = False
            smile_eye = (a_lowlid >= 0.30)
            dc_y = 0.27 if smile_eye else 0.22
            DC_pov = mathutils.Vector((0.34 * s, dc_y, -1.0)).normalized()
            Rt_pov = mathutils.Vector((-DC_pov.z, 0.0, DC_pov.x)).normalized()
            curve_amt = -0.022 if smile_eye else 0.018

            spline = closed_eye.data.splines[0]
            for i in range(-3, 4):
                uu = i / 2.0
                Q_pov = BC_pov + BR * DC_pov + Rt_pov * (uu * 0.095) + mathutils.Vector((0.0, curve_amt * (uu * uu) - curve_amt * 0.85, 0.0))
                pt_pov = BC_pov + (BR + 0.006) * (Q_pov - BC_pov).normalized()
                pt_bl = P(pt_pov)
                spline.points[i + 3].co = (pt_bl.x, pt_bl.y, pt_bl.z, 1.0)
        else:
            # Show open eye components
            eye_dict['eyeball'].hide_render = False
            eye_dict['iris'].hide_render = False
            eye_dict['pupil'].hide_render = False
            eye_dict['cl1'].hide_render = False
            eye_dict['cl2'].hide_render = False
            eye_dict['closed_eye'].hide_render = True

            # Eyeball: scale P(0.165, 0.215, 0.13)
            eye_dict['eyeball'].location = EC_bl

            # Iris
            eye_dict['iris'].location = EC_bl + P(EX, EY, -0.097)

            # Pupil
            eye_dict['pupil'].scale = (0.058 * a_pup, 0.035 * a_pup, 0.064 * a_pup)
            eye_dict['pupil'].location = EC_bl + P(EX, EY, -0.103)

            # Catchlights
            eye_dict['cl1'].scale = (0.030, 0.012, 0.034)
            eye_dict['cl1'].location = EC_bl + P(EX - 0.034, EY + 0.040, -0.136)

            eye_dict['cl2'].scale = (0.013, 0.010, 0.015)
            eye_dict['cl2'].location = EC_bl + P(EX + 0.030, EY - 0.032, -0.134)

            # Upper eyelid (scale LS_pov, cut plane at Hc)
            lid_obj = eye_dict['lid']
            if lid_val > 0.01:
                lid_obj.hide_render = False
                lid_obj.location = EC_bl
                # Kept side of the cut plane: x*sin(phi) + z*cos(phi) >= Hc, phi = +s*BrowT*9 deg
                # (POV: rotate z*(s*BrowT*-9) -> Blender rotate Y by the negative, see the derivation at the top).
                phi = math.radians(s * brow_t * 9.0)
                sp, cp = math.sin(phi), math.cos(phi)
                base = eye_dict['lid_base']
                height = base[:, 0] * sp + base[:, 2] * cp
                delta = np.maximum(Hc - height, 0.0)
                co = base + delta[:, None] * np.array([sp, 0.0, cp], dtype=np.float32)
                lid_obj.data.vertices.foreach_set('co', co.ravel())
                lid_obj.data.update()
            else:
                lid_obj.hide_render = True

        # Brow: BP = BC + (BR + 0.02) * vnormalize(BP - BC)
        BP_pov = EC_pov + mathutils.Vector((s * 0.01, 0.27 + brow_h * 0.075, 0.0))
        BP_pov = BC_pov + (BR + 0.02) * (BP_pov - BC_pov).normalized()
        brow_obj = eye_dict['brow']
        brow_obj.location = P(BP_pov)
        # POV rotate z*(s*BrowT*22) -> Blender rotate Y by -(s*BrowT*22)
        brow_obj.rotation_euler = (0.0, math.radians(-s * brow_t * 22.0), 0.0)

    # Cheeks / blush
    a_blush = chans.get('blush', 0.0)
    for n in CHEEK_ALPHA:
        n.outputs[0].default_value = 0.75 * a_blush
    for s, name in [(-1, 'cheek_l'), (1, 'cheek_r')]:
        ch_obj = bloop[name]
        if a_blush > 0.01:
            ch_obj.hide_render = False
            D_pov = mathutils.Vector((0.62 * s, -0.06, -0.78)).normalized()
            pos_pov = BC_pov + 0.615 * D_pov
            ch_obj.location = P(pos_pov)
            sc_factor = 0.6 + 0.4 * a_blush
            ch_obj.scale = (0.10 * sc_factor, 0.02 * sc_factor, 0.06 * sc_factor)
            ch_obj.rotation_euler = P(D_pov).to_track_quat('-Y', 'Z').to_euler()
        else:
            ch_obj.hide_render = True

    # Mouth
    a_mopen = chans.get('mopen', 0.0)
    a_mw = chans.get('mw', 0.75)
    a_msmile = chans.get('msmile', 0.0)
    a_mo = chans.get('mo', 0.0)
    MD_pov = mathutils.Vector((0.0, -0.16, -1.0)).normalized()
    MC_pov = BC_pov + BR * MD_pov

    if a_mopen < 0.04:
        # Closed smile curve
        bloop['mouth_curve'].hide_render = False
        bloop['mopen_cavity'].hide_render = True
        bloop['mopen_tongue'].hide_render = True
        spline = bloop['mouth_curve'].data.splines[0]
        for i in range(-3, 4):
            uu = i / 2.0
            Q_pov = MC_pov + mathutils.Vector((uu * 0.12 * a_mw, a_msmile * 0.055 * (uu * uu) - a_msmile * 0.025, 0.0))
            pt_pov = BC_pov + (BR + 0.006) * (Q_pov - BC_pov).normalized()
            pt_bl = P(pt_pov)
            spline.points[i + 3].co = (pt_bl.x, pt_bl.y, pt_bl.z, 1.0)
    else:
        # Open mouth cavity and tongue
        bloop['mouth_curve'].hide_render = True
        cavity = bloop['mopen_cavity']
        tongue = bloop['mopen_tongue']
        cavity.hide_render = False
        tongue.hide_render = False

        mw2 = 0.13 * a_mw * (1.0 - 0.45 * a_mo)
        mh = 0.03 + 0.13 * a_mopen
        y_shift = 0.0 if a_mo > 0.5 else 0.03

        cavity_pos = BC_pov + (BR - 0.055) * MD_pov + mathutils.Vector((0.0, y_shift, 0.0))
        cavity.location = P(cavity_pos)
        cavity.scale = (mw2, 0.08, mh * (0.85 if a_mo > 0.5 else 1.0))
        # film.pov: a_mo > 0.5 -> whole ellipsoid; else intersection { sphere; plane { y, 0.012 } } (keeps y <= 0.012, in unscaled units)
        co = bloop['cavity_base'].copy()
        if a_mo <= 0.5:
            co[:, 2] = np.minimum(co[:, 2], 0.012 / max(mh, 1e-3))
        cavity.data.vertices.foreach_set('co', co.ravel())
        cavity.data.update()

        tongue_pos = BC_pov + (BR - 0.025) * MD_pov - mathutils.Vector((0.0, mh * 0.45, 0.0))
        tongue.location = P(tongue_pos)
        tongue.scale = (mw2 * 0.55, 0.05, mh * 0.35)

    # Arms
    for s, name, raise_ch, fwd_ch in [
        (-1, 'arm_l', chans.get('armlr', 0.0), chans.get('armlf', 0.0)),
        (1, 'arm_r', chans.get('armrr', 0.0), chans.get('armrf', 0.0)),
    ]:
        arm_dict = bloop[name]
        Sh_pov = BC_pov + BR * 0.9 * mathutils.Vector((s * 0.95, -0.22, -0.06)).normalized()

        # POV vrotate(<0, -1, 0>, <Fwd, 0, s*Raise>)
        rfwd = math.radians(fwd_ch)
        rraise = math.radians(s * raise_ch)
        Dr_pov = mathutils.Vector((
            math.cos(rfwd) * math.sin(rraise),
            -math.cos(rfwd) * math.cos(rraise),
            -math.sin(rfwd)
        ))
        Hd_pov = Sh_pov + Dr_pov * 0.40

        Sh_bl = P(Sh_pov)
        Hd_bl = P(Hd_pov)

        # Hand sphere at Hd
        arm_dict['hand'].location = Hd_bl

        # Cylinder connecting Sh and Hd
        cyl = arm_dict['cyl']
        cyl.location = (Sh_bl + Hd_bl) * 0.5
        vec = Hd_bl - Sh_bl
        cyl.scale = (1.0, 1.0, vec.length)
        cyl.rotation_euler = vec.to_track_quat('Z', 'Y').to_euler()

    # Antenna & Glowing Tip
    AB_pov = BC_pov + mathutils.Vector((0.0, BR - 0.03, 0.0))
    a_perk = chans.get('perk', 0.0)
    droop = min(0.0, a_perk)
    a_antx = chans.get('antx', 0.0)
    a_anty = chans.get('anty', 0.0)
    a_antz = chans.get('antz', 0.0)

    AT_pov = AB_pov + mathutils.Vector((
        a_antx,
        0.44 * (1.0 + 0.12 * max(0.0, a_perk)) + a_anty + droop * 0.2,
        a_antz - droop * 0.22
    ))
    AM_pov = AB_pov + (AT_pov - AB_pov) * 0.5 + mathutils.Vector((
        a_antx * 0.25,
        0.02,
        a_antz * 0.25 - droop * 0.06
    ))

    # Control points for spline: p0, AB, AM, AT, p4
    pts_pov = [
        AB_pov - mathutils.Vector((0.0, 0.12, 0.0)),
        AB_pov,
        AM_pov,
        AT_pov,
        AT_pov + (AT_pov - AM_pov) * 0.6
    ]
    pose_tube(bloop['antenna_stem'], [tuple(P(p)) for p in pts_pov], [0.028, 0.028, 0.026, 0.024, 0.024])

    # Tip sphere at AT
    bloop['antenna_tip'].location = P(AT_pov)
    a_tipglow = chans.get('tipglow', 0.0)
    tip_lit = mix(lin((1.0, 0.86, 0.25)), (2.4, 2.0, 0.8), a_tipglow)
    tip_mat = bpy.data.materials.get("bloop_ant_tip_mat")
    if tip_mat and tip_mat.use_nodes:
        hm = tip_mat.node_tree.nodes.get("HiMix")
        if hm:
            shd = lin((0.95, 0.55, 0.20))
            eff = pov_lit(tip_lit, shd)
            hi_eff = pov_lit(tuple(tip_lit[i] + (1.0 - tip_lit[i]) * 0.32 for i in range(3)), shd)
            hm.inputs["Color1"].default_value = (eff[0], eff[1], eff[2], 1.0)
            hm.inputs["Color2"].default_value = (hi_eff[0], hi_eff[1], hi_eff[2], 1.0)

    # Emanata lines
    a_emanata = chans.get('emanata', 0.0)
    emanata_list = bloop['emanata']
    if a_emanata > 0.02:
        for k, e_obj in enumerate(emanata_list):
            e_obj.hide_render = False
            ang_deg = 38.0 + k * 35.0 + (34.0 if k > 1 else 0.0)
            ang_rad = math.radians(ang_deg)
            Dv_pov = mathutils.Vector((math.cos(ang_rad), math.sin(ang_rad), 0.0))
            p_start = BC_pov + Dv_pov * (BR * 1.32)
            p_end = BC_pov + Dv_pov * (BR * 1.32 + 0.2 * a_emanata)

            sp = e_obj.data.splines[0]
            sp_start = P(p_start)
            sp_end = P(p_end)
            sp.points[0].co = (sp_start.x, sp_start.y, sp_start.z, 1.0)
            sp.points[1].co = (sp_end.x, sp_end.y, sp_end.z, 1.0)
    else:
        for e_obj in emanata_list:
            e_obj.hide_render = True

    dressing.update(scene_data['dress'], chans)
    for mod, state in scene_data.get('mods', []):
        mod.update(state, chans)
    if STYLE == 'clay':
        stop_motion(frame, scene_data)


def make_api():
    """The helper namespace handed to dressing.build() and to every mod_*.py build(api).
    Modules: build(api) -> state, update(state, chans) once per frame. Create materials only through make_toon / make_flat_mat."""
    return types.SimpleNamespace(
        P=P, lin=lin, mix=mix, mix3=mix3, clamp01=clamp01, sstep=sstep,
        make_toon=make_toon, make_flat_mat=make_flat_mat, assign_toon=assign_toon, create_uv_sphere=create_uv_sphere,
        make_tube=make_tube, pose_tube=pose_tube, catmull_rom=_catmull_rom, dressing=dressing, STYLE=STYLE)


# -----------------------------------------------------------------------------
# MAIN CLI ENTRY POINT
# -----------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render Shot C frames using Blender 4.5 headless.")
    parser.add_argument("--frames", type=str, default="310", help="Comma-separated frame numbers")
    parser.add_argument("--res", type=str, default="480x270", help="Resolution WxH (e.g. 480x270)")
    parser.add_argument("--outdir", type=str, default="blender_spike/out", help="Output directory")
    parser.add_argument("--engine", type=str, default="eevee", choices=["eevee", "cycles"])
    args = parser.parse_args(argv)

    # Parse frames
    frame_list = []
    for item in args.frames.split(","):
        item = item.strip()
        if not item:
            continue
        if "-" in item:
            rng_part, _, step_part = item.partition(":")  # "a-b" or "a-b:step"
            start, end = map(int, rng_part.split("-"))
            frame_list.extend(range(start, end + 1, int(step_part) if step_part else 1))
        else:
            frame_list.append(int(item))

    # Parse resolution
    res_w, res_h = map(int, args.res.lower().split("x"))
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    # Reset scene to empty factory state
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    # Render settings
    sc.render.resolution_x = res_w
    sc.render.resolution_y = res_h
    sc.render.pixel_aspect_x = 1.0
    sc.render.pixel_aspect_y = 1.0
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'

    # Colour management: the factory default is AgX, which would wash out the flat palette.
    # 'Standard' = plain sRGB encoding, matching POV-Ray's PNGs (assumed_gamma 1.0 + Lin()).
    sc.view_settings.view_transform = CLAY_VIEW if STYLE == 'clay' else 'Standard'
    sc.view_settings.look = 'None'
    sc.display_settings.display_device = 'sRGB'

    # Configure render engine
    if args.engine == "eevee":
        ids = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"
        if hasattr(sc, "eevee"):
            sc.eevee.taa_render_samples = int(os.environ.get('CLAY_SAMPLES', '32')) if STYLE == 'clay' else 16
            sc.eevee.shadow_ray_count = 4   # smoother soft-shadow edges: the cel step turns shadow noise into jagged edges
            sc.eevee.shadow_step_count = 12
            sc.eevee.shadow_resolution_scale = float(os.environ.get('SHADOW_RES', '1.0'))  # 1 = default; finer = smoother cel edges on distant objects
    else:
        sc.render.engine = "CYCLES"
        sc.cycles.samples = 32
        sc.cycles.use_denoising = False

    # Build world ONCE
    ground = build_ground()
    mound = build_mound()
    light_obj, sky_ramp = build_world_and_light()
    cam = build_camera()
    bloop = build_bloop()
    api = make_api()
    dress = dressing.build(api)
    mods = []
    for name in [m.strip() for m in os.environ.get('SCENE_MODULES', '').split(',') if m.strip()]:
        mod = importlib.import_module(name)
        mods.append((mod, mod.build(api)))
        print(f"MODULE {name} built", flush=True)

    scene_data = {
        'ground': ground,
        'mound': mound,
        'light': light_obj,
        'sky_ramp': sky_ramp,
        'camera': cam,
        'bloop': bloop,
        'dress': dress,
        'mods': mods,
    }

    # Render each requested frame
    for f in frame_list:
        if os.environ.get('SKIP_EXISTING') and os.path.isfile(os.path.join(outdir, f"b{f:04d}.png")) and os.path.getsize(os.path.join(outdir, f"b{f:04d}.png")) > 1000:
            continue  # resumable long renders: frames already on disk are kept
        hold_frame = ((f - 1) // HOLD) * HOLD + 1  # stop-motion: all channels (camera included) are those of the pose's first frame
        inc_file = inc_path(hold_frame)
        if not os.path.isfile(inc_file):
            print(f"WARNING: Channel file not found for frame {f}: {inc_file}", file=sys.stderr)
            continue

        if os.path.isfile(os.path.join(outdir, 'STOP')):
            print('STOP file found: stopping after the last finished frame', flush=True)
            break
        try:
            chans = parse_inc(inc_file)
            t_u = time.perf_counter()
            update_frame(hold_frame, chans, scene_data)
            update_seconds = time.perf_counter() - t_u

            out_path = os.path.join(outdir, f"b{f:04d}.png")
            sc.render.filepath = out_path

            t0 = time.perf_counter()
            if not os.environ.get('NO_RENDER'):
                bpy.ops.render.render(write_still=True)
            render_seconds = time.perf_counter() - t0

            print(f"FRAME {f} RENDER_SECONDS {render_seconds:.2f} UPDATE_SECONDS {update_seconds:.2f}", flush=True)
            throttle = float(os.environ.get('THROTTLE', '0'))
            if throttle > 0:  # pacing: leave the GPU/CPU idle for throttle * render time after each frame (0.5 = about 67% duty cycle)
                time.sleep(render_seconds * throttle)
        except Exception:  # an unattended multi-hour render must survive one bad frame: log it, go on (the driver retries missing frames)
            import traceback
            traceback.print_exc()
            print(f"FRAME {f} FAILED", flush=True)


if __name__ == '__main__':
    main()
