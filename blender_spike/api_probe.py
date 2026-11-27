"""Ground truth for the Blender build we pinned. Run once, keep the output (api_dump.txt) as the reference for agy and reviews.

  blender.exe -b --factory-startup -noaudio --python-exit-code 1 -P blender_spike/api_probe.py > blender_spike/api_dump.txt

Prints: version, GPU/backend actually used by a tiny EEVEE render, the state read_factory_settings(use_empty=True) leaves,
every RNA property (name:type[enum items]) of the structs we use, and for each shader node type we use whether it exists
and its input/output sockets (index, name, type, enabled). Section markers start with '##'.
"""
import sys
import bpy

def sec(t):
    print(f"\n## {t}")

sec("VERSION")
print("blender", bpy.app.version_string, "| python", sys.version.split()[0])

sec("FACTORY EMPTY STATE")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
print("scene:", sc.name, "| view_layer:", bpy.context.view_layer.name, "| active collection:", bpy.context.collection.name)
print("worlds:", [w.name for w in bpy.data.worlds], "| cameras:", len(bpy.data.cameras), "| objects:", len(bpy.data.objects))
print("engine:", sc.render.engine, "| view_transform:", sc.view_settings.view_transform, "| look:", sc.view_settings.look,
      "| display_device:", sc.display_settings.display_device, "| filter_size:", sc.render.filter_size)
print("engines:", [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items])
print("view_transforms:", [e.identifier for e in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items])

sec("RNA STRUCTS (property:type [enum items])")
STRUCTS = ["RenderSettings", "SceneEEVEE", "ColorManagedViewSettings", "ColorManagedDisplaySettings", "ImageFormatSettings",
           "Material", "Light", "SunLight", "Camera", "World", "SolidifyModifier", "Curve", "Spline", "SplinePoint",
           "ColorRamp", "ColorRampElement", "Mesh", "MeshPolygon", "Object", "FreestyleSettings", "ViewLayer"]
for name in STRUCTS:
    cls = getattr(bpy.types, name, None)
    if cls is None:
        print(f"{name}: MISSING"); continue
    items = []
    for p in cls.bl_rna.properties:
        if p.identifier == "rna_type":
            continue
        t = p.type
        if t == "ENUM":
            t += "[" + ",".join(e.identifier for e in p.enum_items) + "]"
        items.append(f"{p.identifier}:{t}")
    print(f"{name}: " + " ".join(items))

sec("SHADER NODE TYPES (exists? sockets)")
mat = bpy.data.materials.new("probe")
mat.use_nodes = True
nt = mat.node_tree
NODES = ["ShaderNodeOutputMaterial", "ShaderNodeBsdfDiffuse", "ShaderNodeShaderToRGB", "ShaderNodeRGBToBW", "ShaderNodeValToRGB",
         "ShaderNodeEmission", "ShaderNodeMix", "ShaderNodeMixRGB", "ShaderNodeMixShader", "ShaderNodeVertexColor",
         "ShaderNodeColorAttribute", "ShaderNodeAttribute", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeFresnel",
         "ShaderNodeTexNoise", "ShaderNodeSeparateXYZ", "ShaderNodeTexCoord", "ShaderNodeMath", "ShaderNodeVectorMath",
         "ShaderNodeBackground", "ShaderNodeOutputWorld", "ShaderNodeBsdfToon", "ShaderNodeBsdfTransparent", "ShaderNodeGeometry",
         "ShaderNodeNewGeometry", "ShaderNodeRGB", "ShaderNodeValue", "ShaderNodeMapRange", "ShaderNodeSeparateColor",
         "ShaderNodeCombineColor", "ShaderNodeHueSaturation", "ShaderNodeBrightContrast"]
for idn in NODES:
    try:
        n = nt.nodes.new(idn)
    except Exception as e:
        print(f"{idn}: MISSING ({str(e).splitlines()[0][:80]})"); continue
    ins = ", ".join(f"{i}:{s.name}/{s.type}{'' if s.enabled else '(hidden)'}" for i, s in enumerate(n.inputs))
    outs = ", ".join(f"{i}:{s.name}/{s.type}{'' if s.enabled else '(hidden)'}" for i, s in enumerate(n.outputs))
    extra = ""
    if idn == "ShaderNodeMix":
        extra = " | data_type=" + n.data_type + " blend_type=" + n.blend_type + " factor_mode=" + n.factor_mode
    if idn == "ShaderNodeValToRGB":
        extra = f" | default ramp elements={len(n.color_ramp.elements)} positions={[round(e.position, 3) for e in n.color_ramp.elements]}"
    print(f"{idn}: IN[{ins}] OUT[{outs}]{extra}")

sec("MATERIAL / LIGHT / MODIFIER DEFAULTS")
m2 = bpy.data.materials.new("m2")
print("material backface props:", [p for p in dir(m2) if "backface" in p or "render_method" in p or "blend" in p or "shadow" in p])
ld = bpy.data.lights.new("sun", "SUN")
print("sun defaults: energy", ld.energy, "angle", ld.angle, "use_shadow", ld.use_shadow, "| props:", [p for p in dir(ld) if "shadow" in p or "angle" in p or "contact" in p])
print("scene.eevee props with shadow/ray/sample/fast:", [p for p in dir(sc.eevee) if any(k in p for k in ("shadow", "ray", "sample", "fast", "gtao", "bloom", "ssr", "volumetric"))])

sec("GPU / BACKEND ACTUALLY USED (renders a 16x16 EEVEE frame first so the GPU context exists)")
try:
    ids = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"
    sc.render.resolution_x = sc.render.resolution_y = 16
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (0, -3, 0); cam.rotation_euler = (1.5708, 0, 0)
    sc.render.filepath = "//api_probe_tiny.png"
    bpy.ops.render.render(write_still=False)
    import gpu
    p = gpu.platform
    print("vendor:", p.vendor_get(), "| renderer:", p.renderer_get(), "| version:", p.version_get(), "| backend:", p.backend_type_get(), "| device:", p.device_type_get())
except Exception as e:
    print("GPU PROBE FAILED:", type(e).__name__, e)

sec("CYCLES DEVICES")
try:
    cp = bpy.context.preferences.addons["cycles"].preferences
    for dt in ("CUDA", "OPTIX", "HIP", "ONEAPI", "METAL"):
        try:
            cp.compute_device_type = dt
            cp.get_devices()
            print(dt, [(d.name, d.type) for d in cp.devices])
        except Exception as e:
            print(dt, "unavailable:", str(e).splitlines()[0][:80])
except Exception as e:
    print("cycles probe failed:", e)
print("\n## END")
