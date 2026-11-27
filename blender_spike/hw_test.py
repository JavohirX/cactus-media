"""Spike step 1: does headless Blender render on this GPU, and how fast?

Usage:  blender -b -P hw_test.py -- <eevee|cycles> <width> <height> <renders> [out.png]
Prints one RESULT line per render so the numbers can be grepped.
"""
import sys, time, math
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
engine = argv[0] if argv else "eevee"
W = int(argv[1]) if len(argv) > 1 else 1280
H = int(argv[2]) if len(argv) > 2 else 720
N = int(argv[3]) if len(argv) > 3 else 3
out = argv[4] if len(argv) > 4 else f"hw_{engine}_{W}x{H}.png"

print("BLENDER", bpy.app.version_string)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = 100
sc.render.filepath = out
sc.render.image_settings.file_format = "PNG"

# ---- engine -------------------------------------------------------------
if engine == "eevee":
    ids = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    print("ENGINES", ids)
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
else:
    sc.render.engine = "CYCLES"
    cp = bpy.context.preferences.addons["cycles"].preferences
    cp.compute_device_type = "CUDA"
    cp.get_devices()
    for d in cp.devices:
        d.use = d.type == "CUDA"
        print("DEVICE", d.type, d.name, "use=", d.use)
    sc.cycles.device = "GPU"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = False
print("ENGINE", sc.render.engine)

# ---- scene: toon sphere on a ground plane, one sun ------------------------
def toon_mat(name, lit, shade):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    if engine == "eevee":
        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        s2r = nt.nodes.new("ShaderNodeShaderToRGB")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[0].color = shade
        ramp.color_ramp.elements[1].color = lit
        ramp.color_ramp.elements[1].position = 0.35
        emit = nt.nodes.new("ShaderNodeEmission")
        sep = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(diff.outputs[0], s2r.inputs[0])
        nt.links.new(s2r.outputs[0], sep.inputs[0])
        nt.links.new(sep.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], emit.inputs[0])
        nt.links.new(emit.outputs[0], out_n.inputs[0])
    else:
        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        diff.inputs[0].default_value = lit
        nt.links.new(diff.outputs[0], out_n.inputs[0])
    return m

bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0, 1), segments=64, ring_count=32)
ball = bpy.context.object
bpy.ops.object.shade_smooth()
ball.data.materials.append(toon_mat("ball", (0.9, 0.3, 0.3, 1), (0.35, 0.1, 0.25, 1)))
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
gr = bpy.context.object
gr.data.materials.append(toon_mat("ground", (0.5, 0.8, 0.4, 1), (0.2, 0.45, 0.35, 1)))
bpy.ops.object.light_add(type="SUN", location=(3, -3, 5), rotation=(math.radians(50), 0, math.radians(35)))
bpy.ops.object.camera_add(location=(0, -6, 2.2), rotation=(math.radians(80), 0, 0))
sc.camera = bpy.context.object
sc.world = bpy.data.worlds.new("w")
sc.world.color = (0.55, 0.75, 0.95)

# ---- time N renders (first one includes shader compile) -------------------
for i in range(N):
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t0
    print(f"RESULT engine={engine} res={W}x{H} render#{i + 1} seconds={dt:.2f}")
print("DONE", out)
