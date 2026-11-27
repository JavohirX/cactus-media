"""Persistent-error map: where does Blender differ from POV-Ray in (almost) every frame?

usage: python blender_spike/error_map.py [top_k=8] [first=265] [last=384]
Averages |Blender - POV| over all frames on a 16x9 grid (80x80 px cells at 1280x720), prints the top cells, writes
blender_spike/pairs/error_map.png (heat map over the Blender mid frame) and, for each top cell, crops of three sample frames
(Blender left, POV right, 4x) to blender_spike/pairs/region_r<R>c<C>_f<N>.png.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
top_k = int(sys.argv[1]) if len(sys.argv) > 1 else 8
first = int(sys.argv[2]) if len(sys.argv) > 2 else 265
last = int(sys.argv[3]) if len(sys.argv) > 3 else 384
GX, GY, CELL = 16, 9, 80
os.makedirs(os.path.join(HERE, "pairs"), exist_ok=True)

acc = np.zeros((GY, GX), np.float64)
n = 0
for f in range(first, last + 1):
    bp, pp = os.path.join(HERE, "out_shotC", f"b{f:04d}.png"), os.path.join(HERE, "ref_pov_720", f"p{f:04d}.png")
    if not (os.path.exists(bp) and os.path.exists(pp)):
        continue
    d = np.abs(np.asarray(Image.open(bp).convert("RGB"), np.float32) - np.asarray(Image.open(pp).convert("RGB"), np.float32)).mean(axis=2)
    acc += d.reshape(GY, CELL, GX, CELL).mean(axis=(1, 3))
    n += 1
acc /= n
print(f"frames: {n}; mean cell error {acc.mean():.2f}; max {acc.max():.2f}")
order = np.dstack(np.unravel_index(np.argsort(-acc, axis=None), acc.shape))[0]
print(f"top {top_k} persistent-error cells (row, col -> x0..x1, y0..y1): mean |diff| over all frames")
top = []
for r, c in order[:top_k]:
    print(f"  r{r}c{c}  x {c * CELL}..{(c + 1) * CELL}  y {r * CELL}..{(r + 1) * CELL}   {acc[r, c]:.1f}")
    top.append((int(r), int(c)))

# heat map over a mid frame
mid = (first + last) // 2
base = Image.open(os.path.join(HERE, "out_shotC", f"b{mid:04d}.png")).convert("RGB")
heat = np.clip(acc / max(acc.max(), 1e-3), 0, 1)
ov = Image.new("RGB", base.size, (255, 0, 0))
mask = Image.fromarray((np.kron(heat, np.ones((CELL, CELL))) * 200).astype(np.uint8))
out = Image.composite(ov, base, mask)
dr = ImageDraw.Draw(out)
for r in range(GY):
    for c in range(GX):
        dr.text((c * CELL + 3, r * CELL + 2), f"{acc[r, c]:.0f}", fill=(255, 255, 255))
out.resize((960, 540), Image.LANCZOS).save(os.path.join(HERE, "pairs", "error_map.png"))

samples = [first + 5, (first + last) // 2, last - 5]
pad = 30
for r, c in top:
    for f in samples:
        b = Image.open(os.path.join(HERE, "out_shotC", f"b{f:04d}.png")).convert("RGB")
        p = Image.open(os.path.join(HERE, "ref_pov_720", f"p{f:04d}.png")).convert("RGB")
        box = (max(c * CELL - pad, 0), max(r * CELL - pad, 0), min((c + 1) * CELL + pad, 1280), min((r + 1) * CELL + pad, 720))
        cb, cp = b.crop(box), p.crop(box)
        k = 4
        cb, cp = cb.resize((cb.width * k, cb.height * k), Image.LANCZOS), cp.resize((cp.width * k, cp.height * k), Image.LANCZOS)
        z = Image.new("RGB", (cb.width * 2 + 10, cb.height), (20, 20, 20))
        z.paste(cb, (0, 0)); z.paste(cp, (cb.width + 10, 0))
        z.save(os.path.join(HERE, "pairs", f"region_r{r}c{c}_f{f}.png"))
print("wrote pairs/error_map.png and region crops for", len(top), "cells x", len(samples), "frames")
