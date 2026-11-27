"""Comparison images for frame diagnosis.

usage: python blender_spike/make_pairs.py <frame> [<frame> ...]
Writes blender_spike/pairs/pair_<n>.png  (Blender | POV-Ray | |difference| x4, each 640x360)
   and blender_spike/pairs/zoom_<n>.png  (the 1/8 x 1/4 grid cell with the largest error, Blender | POV, 4x)
from out_shotC/b<n>.png and ref_pov_720/p<n>.png.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "pairs"), exist_ok=True)


def lab(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 * len(text) + 8, 16], fill=(0, 0, 0))
    d.text((4, 2), text, fill=(255, 255, 255))
    return im


for n in (int(a) for a in sys.argv[1:]):
    b = Image.open(os.path.join(HERE, "out_shotC", f"b{n:04d}.png")).convert("RGB")
    p = Image.open(os.path.join(HERE, "ref_pov_720", f"p{n:04d}.png")).convert("RGB")
    bs, ps = b.resize((640, 360), Image.LANCZOS), p.resize((640, 360), Image.LANCZOS)
    diff = np.clip(np.abs(np.asarray(bs, np.float32) - np.asarray(ps, np.float32)) * 4, 0, 255).astype(np.uint8)
    strip = Image.new("RGB", (1920 + 20, 360), (20, 20, 20))
    strip.paste(lab(bs.copy(), f"f{n} Blender"), (0, 0))
    strip.paste(lab(ps.copy(), "POV-Ray"), (650, 0))
    strip.paste(lab(Image.fromarray(diff), "|diff| x4"), (1300, 0))
    strip.save(os.path.join(HERE, "pairs", f"pair_{n:04d}.png"))

    d = np.abs(np.asarray(b, np.float32) - np.asarray(p, np.float32)).mean(axis=2)
    h, w = d.shape
    gy, gx = 4, 8
    cells = d.reshape(gy, h // gy, gx, w // gx).mean(axis=(1, 3))
    cy, cx = np.unravel_index(np.argmax(cells), cells.shape)
    box = (cx * (w // gx), cy * (h // gy), (cx + 1) * (w // gx), (cy + 1) * (h // gy))
    # widen the crop a little so the context is visible
    pad = 40
    box = (max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, w), min(box[3] + pad, h))
    cb, cp = b.crop(box), p.crop(box)
    k = 3
    cb, cp = cb.resize((cb.width * k, cb.height * k), Image.LANCZOS), cp.resize((cp.width * k, cp.height * k), Image.LANCZOS)
    z = Image.new("RGB", (cb.width * 2 + 10, cb.height), (20, 20, 20))
    z.paste(lab(cb, f"f{n} Blender cell r{cy}c{cx}"), (0, 0))
    z.paste(lab(cp, "POV-Ray"), (cb.width + 10, 0))
    z.save(os.path.join(HERE, "pairs", f"zoom_{n:04d}.png"))
    print(n, "cell", f"r{cy}c{cx}", f"mae {cells[cy, cx]:.1f}")
