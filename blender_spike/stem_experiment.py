"""Which F for the antenna stem minimises the error against POV-Ray over many frames?
usage: python blender_spike/stem_experiment.py   (renders sample frames with F_STEM = 0.3 / 0.6 / 1.0 via the F_STEM env var, ~1 min)
Compares the antenna region (x 600..760, y 0..200 at 1280x720) with ref_pov_720/p<n>.png.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FRAMES = [270, 285, 300, 315, 330, 345, 360, 372, 378, 384]
BOX = (560, 0, 800, 220)  # generous, the antenna sways
exe = os.path.join(HERE, "blender", "blender.exe")
res = {}
for f_stem in ("0.3", "0.6", "1.0"):
    out = os.path.join(HERE, f"out_stem_{f_stem}")
    env = dict(os.environ, F_STEM=f_stem)
    subprocess.run([exe, "-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "-P", os.path.join(HERE, "scene.py"), "--",
                    "--frames", ",".join(map(str, FRAMES)), "--res", "1280x720", "--outdir", out],
                   env=env, check=True, capture_output=True)
    errs = []
    for n in FRAMES:
        b = np.asarray(Image.open(os.path.join(out, f"b{n:04d}.png")).convert("RGB").crop(BOX), np.float32)
        p = np.asarray(Image.open(os.path.join(HERE, "ref_pov_720", f"p{n:04d}.png")).convert("RGB").crop(BOX), np.float32)
        errs.append(float(np.abs(b - p).mean()))
    res[f_stem] = errs
    print(f"F_STEM={f_stem}: mean antenna-region error {np.mean(errs):.2f}  per frame " + " ".join(f"{e:.1f}" for e in errs), flush=True)
best = min(res, key=lambda k: np.mean(res[k]))
print("best:", best)
