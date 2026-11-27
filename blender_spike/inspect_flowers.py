"""Debug helper: build the scene (tiny render) and print per-mesh material-slot face counts for the merged flower/tuft meshes.
run: blender.exe -b --factory-startup -noaudio -P blender_spike/inspect_flowers.py
"""
import collections
import runpy
import sys

import bpy

sys.argv = ["scene.py", "--", "--frames", "310", "--res", "64x36", "--outdir", r"d:\source\pov-ray\blender_spike\out_t"]
runpy.run_path(r"d:\source\pov-ray\blender_spike\scene.py", run_name="__main__")
for me in bpy.data.meshes:
    if me.name.startswith(("flowers_", "tufts")):
        c = collections.Counter(p.material_index for p in me.polygons)
        print("MESH", me.name, "faces", len(me.polygons), "slots", dict(c), "materials", [m.name if m else None for m in me.materials])
for name in ("flower_stem_0", "flower_petal_0", "flower_gold_0"):
    m = bpy.data.materials.get(name)
    if m:
        em = [n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeMixRGB"]
        print("MAT", name, "mix nodes", len(em), [tuple(round(v, 2) for v in n.inputs["Color1"].default_value[:3]) + tuple(round(v, 2) for v in n.inputs["Color2"].default_value[:3]) for n in em[:1]])

# where do the polygons of each slot sit? (flowers_0, first instance only)
import numpy as np
me = bpy.data.meshes["flowers_0"]
nv = len(me.vertices)
co = np.empty(nv * 3, dtype=np.float32); me.vertices.foreach_get('co', co); co = co.reshape(nv, 3)
for slot in (0, 1, 2):
    zs, rs = [], []
    for p in list(me.polygons)[:900]:
        if p.material_index == slot:
            v = co[list(p.vertices)]
            zs.append(v[:, 2].min()); zs.append(v[:, 2].max())
    print("SLOT", slot, "z range (first 900 polys)", (round(float(min(zs)), 3), round(float(max(zs)), 3)) if zs else None)
print("first 12 polys:", [(p.index, p.material_index, len(p.vertices)) for p in list(me.polygons)[:12]])
print("faces per instance guess:", len(me.polygons) // 34)
