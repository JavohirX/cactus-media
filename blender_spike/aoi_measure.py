"""Measure the ink fraction of each primitive in aoi_test.pov's render: along a horizontal scanline through each object, how much of
the half-width (radius) is ink (black) at the silhouette? usage: python blender_spike/aoi_measure.py <png> <F>"""
import math
import sys

from PIL import Image

path, F = sys.argv[1], float(sys.argv[2])
im = Image.open(path).convert("RGB")
W, H = im.size
px_per_unit = W / 10.0
print(f"F = {F}; sphere formula predicts ink band = F of the radius = {F:.3f} (cos threshold {math.sqrt(F * (2 - F)):.3f})")
for name, cx, y in (("sphere", -4, 0.0), ("cylinder", -2, 0.0), ("cone (r=1 -> 0.5)", 0, -0.6), ("sphere_sweep linear", 2, 0.0), ("sphere_sweep cubic", 4, 0.0)):
    row = int(H / 2 - y * (H / 3.0))
    x0 = int((cx + 5) * px_per_unit)
    # radius of this object at this height
    r = 1.0 if "cone" not in name else 1.0 - 0.5 * ((y + 1.4) / 2.8)
    left, right = int(x0 - r * px_per_unit), int(x0 + r * px_per_unit)
    xs = range(left + 2, right - 1)
    cols = [im.getpixel((x, row)) for x in xs]
    ink = [c[0] < 60 and c[1] < 60 for c in cols]
    red = [c[0] > 150 and c[1] < 80 for c in cols]
    if not any(red):
        print(f"{name:22s} no red body pixels found (fully ink?)  ink px {sum(ink)}/{len(ink)}")
        continue
    # ink run on the left of the first red pixel
    first_red = red.index(True)
    last_red = len(red) - 1 - red[::-1].index(True)
    left_ink = first_red
    right_ink = len(red) - 1 - last_red
    width = len(red)
    print(f"{name:22s} radius {r:.2f}: ink band left {left_ink / (width / 2):.3f} right {right_ink / (width / 2):.3f} of the radius; red core {sum(red) / width:.2f} of the width")
