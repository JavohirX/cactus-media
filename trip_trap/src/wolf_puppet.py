"""The wolf puppet (wolfp.py) in Blender: puppet_bl.Puppet bound to the wolf module (kept for open_s10's import)."""
import wolfp as W
from puppet_bl import Puppet


class WolfPuppet(Puppet):
    def __init__(self, coll=None, variants=3, fur=True, parent=None, base=None):
        super().__init__(W, coll=coll, variants=variants, fur=fur, parent=parent, base=base)
