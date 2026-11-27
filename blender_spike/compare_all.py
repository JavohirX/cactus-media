"""Numeric comparison of the Blender render of shot C against the POV-Ray references, all frames.

usage: python blender_spike/compare_all.py [first=265] [last=384]
Reads out_shotC/b<n>.png and ref_pov_720/p<n>.png (1280x720). Writes compare_frames.csv and prints:
  - per-frame colour error (MAE on RGB) and edge error (MAE of Sobel magnitude: shape/line differences independent of colour),
  - the worst frames and in which grid cell the error concentrates,
  - temporal stability: how much more frame-to-frame jitter Blender has than POV (second differences; cameras move, so compare the two).
"""
import csv
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
first = int(sys.argv[1]) if len(sys.argv) > 1 else 265
last = int(sys.argv[2]) if len(sys.argv) > 2 else 384


def load(path):
    im = Image.open(path).convert("RGB")
    im = im.resize((im.width // 2, im.height // 2), Image.BOX)  # 640x360, averages out AA differences
    return np.asarray(im, dtype=np.float32)


def sobel_mag(a):
    g = a.mean(axis=2)
    gx = np.zeros_like(g); gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]
    gy[1:-1, :] = g[2:, :] - g[:-2, :]
    return np.hypot(gx, gy)


GRID_X, GRID_Y = 8, 4
rows, B, P = [], {}, {}
for n in range(first, last + 1):
    bp = os.path.join(HERE, "out_shotC", f"b{n:04d}.png")
    pp = os.path.join(HERE, "ref_pov_720", f"p{n:04d}.png")
    if not (os.path.exists(bp) and os.path.exists(pp)):
        print("missing", n)
        continue
    b, p = load(bp), load(pp)
    B[n], P[n] = b, p
    d = np.abs(b - p).mean(axis=2)
    e = np.abs(sobel_mag(b) - sobel_mag(p))
    h, w = d.shape
    cells = d.reshape(GRID_Y, h // GRID_Y, GRID_X, w // GRID_X).mean(axis=(1, 3))
    cy, cx = np.unravel_index(np.argmax(cells), cells.shape)
    rows.append(dict(frame=n, mae=float(d.mean()), big=float((d > 40).mean() * 100), edge=float(e.mean()),
                     worst_cell=f"r{cy}c{cx}", worst_cell_mae=float(cells[cy, cx])))

with open(os.path.join(HERE, "compare_frames.csv"), "w", newline="") as fh:
    wr = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    wr.writeheader()
    wr.writerows(rows)

mae = np.array([r["mae"] for r in rows]); edge = np.array([r["edge"] for r in rows]); big = np.array([r["big"] for r in rows])
print(f"frames compared: {len(rows)}")
print(f"colour MAE (0-255): mean {mae.mean():.2f}  median {np.median(mae):.2f}  p95 {np.percentile(mae, 95):.2f}  max {mae.max():.2f}")
print(f"pixels differing > 40: mean {big.mean():.2f}%  max {big.max():.2f}%")
print(f"edge MAE: mean {edge.mean():.2f}  p95 {np.percentile(edge, 95):.2f}  max {edge.max():.2f}")
print("\nworst 12 frames by colour MAE:")
for r in sorted(rows, key=lambda r: -r["mae"])[:12]:
    print(f"  f{r['frame']}  mae {r['mae']:.2f}  big {r['big']:.2f}%  edge {r['edge']:.2f}  worst cell {r['worst_cell']} ({r['worst_cell_mae']:.1f})")
print("\nworst 8 frames by edge error:")
for r in sorted(rows, key=lambda r: -r["edge"])[:8]:
    print(f"  f{r['frame']}  edge {r['edge']:.2f}  mae {r['mae']:.2f}  worst cell {r['worst_cell']}")

# temporal stability: second difference (a_t = x_{t+1} - 2 x_t + x_{t-1}); noise/flicker raises it, smooth camera motion barely does
print("\ntemporal jitter (mean |second difference|, Blender vs POV; ratio > 1.5 = flicker the original does not have):")
ns = sorted(B.keys())
ratios = []
for i in range(1, len(ns) - 1):
    a, b_, c = ns[i - 1], ns[i], ns[i + 1]
    if not (b_ == a + 1 and c == b_ + 1):
        continue
    jb = float(np.abs(B[c] - 2 * B[b_] + B[a]).mean())
    jp = float(np.abs(P[c] - 2 * P[b_] + P[a]).mean())
    ratios.append((b_, jb, jp, jb / max(jp, 1e-3)))
rb = np.array([r[1] for r in ratios]); rp = np.array([r[2] for r in ratios]); rr = np.array([r[3] for r in ratios])
print(f"  mean jitter Blender {rb.mean():.2f}  POV {rp.mean():.2f}  ratio of means {rb.mean() / rp.mean():.2f}  median per-frame ratio {np.median(rr):.2f}")
for f, jb, jp, r in sorted(ratios, key=lambda t: -t[3])[:8]:
    print(f"  f{f}: Blender {jb:.2f} vs POV {jp:.2f}  ratio {r:.2f}")
