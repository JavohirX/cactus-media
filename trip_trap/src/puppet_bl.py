"""puppet_bl: builds any kit puppet (a module like wolfp.py, see puppet_kit.py) in Blender from its cached parts, one object per
rig key (left/right copies share mesh and fur datablocks); apply(pose, variant) moves the rigid parts and picks the fur boil
variant.  base: a 4x4 placed in front of every part matrix (puppet space -> the parent's space, e.g. a set scaled 1/4.35).
Materials come from the module's MATS module (get(key)); fur uses its 'fur' material."""
import importlib
import numpy as np
import bpy
from mathutils import Matrix
import blib
import puppet_kit as K


class Puppet:
    def __init__(self, M, coll=None, variants=3, fur=True, parent=None, base=None, prefix=None):
        self.M = M
        self.mats = importlib.import_module(M.MATS)
        self.prefix = prefix or getattr(M, "PREFIX", M.NAME)
        self.coll = coll or bpy.context.scene.collection
        self.nvar = variants
        self.parent = parent
        self.base = np.eye(4) if base is None else np.asarray(base, float)
        self.P = K.load(M, fur)
        self.ob, self.fur, self._kids = {}, [], {}
        subs = (("mouth", "mouth"), ("nose", getattr(M, "NOSE_MAT", "nose")), ("claws", "claw"), ("stitches", "thread"))
        furmat = self.mats.get("fur")
        pre = self.prefix
        for key, pk in M.PART_OF.items():
            part = self.P.get(pk)
            if part is None:
                continue
            me_name = f"{pre}_{pk}_mesh"
            if me_name in bpy.data.meshes:                       # left / right copies share the datablocks
                o = bpy.data.objects.new(f"{pre}_{key}", bpy.data.meshes[me_name])
                self.coll.objects.link(o)
                self._copy_children(pk, o, key)
            elif isinstance(part, tuple):                        # a bare (V, F, N): a gloss part (teeth)
                o = blib.mesh_obj(f"{pre}_{key}", *part, mat=self.mats.get(getattr(M, "TUPLE_MAT", "tooth")), coll=self.coll)
                o.data.name = me_name
            else:
                o = blib.mesh_obj(f"{pre}_{key}", *part["mesh"], mat=self.mats.get(part["mat"]), uv=part.get("uv"), coll=self.coll)
                o.data.name = me_name
                kids = []
                for sub, mat in subs:
                    if part.get(sub) is not None and len(part[sub][0]):
                        c = blib.mesh_obj(f"{pre}_{key}_{sub}", *part[sub], mat=self.mats.get(mat), coll=self.coll)
                        c.parent = o
                        kids.append(c)
                if part.get("patch") is not None:
                    c = blib.mesh_obj(f"{pre}_{key}_patch", *part["patch"], mat=self.mats.get("burlap_patch"),
                                      uv=part["patch_uv"], coll=self.coll)
                    c.parent = o
                    kids.append(c)
                if part.get("fur"):
                    f = blib.curves_obj(f"{pre}_{key}_fur", part["fur"][:variants], furmat, coll=self.coll, parent=o)
                    self.fur.append(f)
                    kids.append(f)
                self._kids[pk] = kids
            o[f"{pre}_key"] = key
            if parent is not None:
                o.parent = parent
            self.ob[key] = o

    def _copy_children(self, pk, o, key):
        for c in self._kids.get(pk, []):
            n = bpy.data.objects.new(f"{self.prefix}_{key}_{c.name.split('_')[-1]}", c.data)
            self.coll.objects.link(n)
            if c.get("variants"):
                n["variants"] = c["variants"]
                self.fur.append(n)
            n.parent = o

    def apply(self, pose, variant=0):
        out = self.M.solve(pose)
        for key, o in self.ob.items():
            if out.get(key) is None:
                continue
            o.matrix_basis = Matrix((self.base @ out[key]).tolist())    # in the parent's space (or the world's, with no parent)
        for f in self.fur:
            blib.set_variant(f, variant)
        return out

    def objects(self):
        objs = list(self.ob.values())
        for o in list(objs):
            objs += [c for c in o.children]
        return objs
