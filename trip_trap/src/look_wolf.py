"""The wolf's turnaround: look_puppet.py with --module wolfp (kept so earlier commands still work).
blender -b --factory-startup -P look_wolf.py -- --out DIR [--pose sit|stand] [look_puppet.py options]"""
import os
import runpy
import sys

if "--module" not in sys.argv:
    sys.argv += ["--module", "wolfp"] if "--" in sys.argv else ["--", "--module", "wolfp"]
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "look_puppet.py"), run_name="__main__")
