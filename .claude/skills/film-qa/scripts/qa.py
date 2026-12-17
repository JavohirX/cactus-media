"""QA toolkit for the film crew: look at frames closely and measure them.  Pure PIL + numpy, no rendering.

Run with python -I.  Paths may be absolute or relative to the current directory.

  sheet OUT IMG [IMG ...] [--cols 4] [--w 480]           labelled grid (label = parent folder / file stem)
  strip OUT DIR --frames 392-430[:2] [--box B] [--w 320] [--cols 6]
                                                          consecutive drawings fNNNN.png from DIR, optional crop box
  crop OUT IMG --box B [--scale 2]                        close crop at 100 % (or scaled up, nearest neighbour)
  stats IMG [--box B]                                     L median / p10 / % under L35 / % under L45, saturation median
  diff OUT A B [--thr 8]                                  heat map of |A-B| and % of pixels that differ by more than thr
  grid OUT IMG [--step 0.1]                               the image with a labelled 10 % grid, to name boxes for crop/stats

A box B is x0,y0,x1,y1: all values <= 1 means fractions of width/height, otherwise pixels.
L is Rec.709 luma of the sRGB-encoded values on 0-255 (0.2126 R + 0.7152 G + 0.0722 B), the scale the pass-18 lessons use
(black bark was RGB 40/38/15; targets: lit grass/wood median >= 45-70, < 3 % of ground pixels under L35).
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

YEL = (255, 230, 0)


def load(p):
    return Image.open(p).convert("RGB")


def box_px(b, w, h):
    v = [float(t) for t in b.split(",")]
    if len(v) != 4:
        sys.exit("box needs x0,y0,x1,y1")
    if max(v) <= 1.0:
        v = [v[0] * w, v[1] * h, v[2] * w, v[3] * h]
    x0, y0, x1, y1 = (int(round(t)) for t in v)
    x0, x1 = sorted((max(0, x0), min(w, x1)))
    y0, y1 = sorted((max(0, y0), min(h, y1)))
    if x1 - x0 < 2 or y1 - y0 < 2:
        sys.exit("box is empty after clipping: %s" % b)
    return x0, y0, x1, y1


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 7 * len(text) + 8, 16), fill=(0, 0, 0))
    d.text((4, 2), text, fill=YEL)
    return im


def fit(im, w):
    if im.width == w:
        return im
    return im.resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS)


def grid_of(ims, cols):
    W = max(i.width for i in ims)
    H = max(i.height for i in ims)
    rows = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (W * min(cols, len(ims)), H * rows), (20, 20, 20))
    for k, im in enumerate(ims):
        S.paste(im, ((k % cols) * W, (k // cols) * H))
    return S


def save(S, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    S.save(out)
    print("wrote %s (%dx%d)" % (os.path.abspath(out), S.width, S.height))


def cmd_sheet(a):
    ims = []
    for p in a.imgs:
        im = fit(load(p), a.w)
        ims.append(label(im, "%s/%s" % (os.path.basename(os.path.dirname(os.path.abspath(p))), os.path.splitext(os.path.basename(p))[0])))
    save(grid_of(ims, a.cols), a.out)


def frame_list(spec):
    step = 2
    if ":" in spec:
        spec, s = spec.split(":")
        step = int(s)
    if "-" in spec:
        f0, f1 = (int(t) for t in spec.split("-"))
        return list(range(f0, f1 + 1, step))
    return [int(t) for t in spec.split(",")]


def cmd_strip(a):
    ims = []
    for f in frame_list(a.frames):
        p = os.path.join(a.dir, "f%04d.png" % f)
        if not os.path.exists(p):
            print("missing %s" % p)
            continue
        im = load(p)
        if a.box:
            im = im.crop(box_px(a.box, im.width, im.height))
        ims.append(label(fit(im, a.w), "f%04d" % f))
    if not ims:
        sys.exit("no frames found")
    save(grid_of(ims, a.cols), a.out)


def cmd_crop(a):
    im = load(a.img)
    x0, y0, x1, y1 = box_px(a.box, im.width, im.height)
    c = im.crop((x0, y0, x1, y1))
    if a.scale != 1:
        c = c.resize((c.width * a.scale, c.height * a.scale), Image.NEAREST)
    save(label(c, "%s %d,%d-%d,%d x%d" % (os.path.basename(a.img), x0, y0, x1, y1, a.scale)), a.out)


def luma(arr):
    return arr.astype(np.float32) @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def cmd_stats(a):
    im = load(a.img)
    if a.box:
        im = im.crop(box_px(a.box, im.width, im.height))
    arr = np.asarray(im)
    L = luma(arr).ravel()
    mx = arr.max(axis=2).astype(np.float32)
    mn = arr.min(axis=2).astype(np.float32)
    S = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0).ravel()
    rgb = np.median(arr.reshape(-1, 3), axis=0)
    print("%s box=%s n=%d  L median %.1f p10 %.1f p90 %.1f | under L35 %.1f %% under L45 %.1f %% | sat median %.2f | median RGB %d/%d/%d"
          % (os.path.basename(a.img), a.box or "full", L.size, np.median(L), np.percentile(L, 10), np.percentile(L, 90),
             100.0 * np.mean(L < 35), 100.0 * np.mean(L < 45), np.median(S), *rgb))


def cmd_diff(a):
    A = np.asarray(load(a.a)).astype(np.int16)
    B = np.asarray(load(a.b)).astype(np.int16)
    if A.shape != B.shape:
        sys.exit("sizes differ: %s vs %s" % (A.shape, B.shape))
    D = np.abs(A - B).max(axis=2)
    pct = 100.0 * np.mean(D > a.thr)
    heat = np.clip(D * 4, 0, 255).astype(np.uint8)
    H = Image.fromarray(np.stack([heat, heat // 3, 255 - heat], axis=2))
    save(label(H, "diff>%d: %.2f %%" % (a.thr, pct)), a.out)
    print("pixels differing by more than %d: %.3f %%  (max %d)" % (a.thr, pct, int(D.max())))


def cmd_grid(a):
    im = load(a.img)
    d = ImageDraw.Draw(im)
    n = int(round(1.0 / a.step))
    for k in range(1, n):
        x = int(im.width * k * a.step)
        y = int(im.height * k * a.step)
        d.line((x, 0, x, im.height), fill=YEL)
        d.line((0, y, im.width, y), fill=YEL)
        d.text((x + 2, 2), "%.1f" % (k * a.step), fill=YEL)
        d.text((2, y + 2), "%.1f" % (k * a.step), fill=YEL)
    save(im, a.out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("sheet"); p.add_argument("out"); p.add_argument("imgs", nargs="+"); p.add_argument("--cols", type=int, default=4); p.add_argument("--w", type=int, default=480)
    p = sp.add_parser("strip"); p.add_argument("out"); p.add_argument("dir"); p.add_argument("--frames", required=True); p.add_argument("--box"); p.add_argument("--w", type=int, default=320); p.add_argument("--cols", type=int, default=6)
    p = sp.add_parser("crop"); p.add_argument("out"); p.add_argument("img"); p.add_argument("--box", required=True); p.add_argument("--scale", type=int, default=1)
    p = sp.add_parser("stats"); p.add_argument("img"); p.add_argument("--box")
    p = sp.add_parser("diff"); p.add_argument("out"); p.add_argument("a"); p.add_argument("b"); p.add_argument("--thr", type=int, default=8)
    p = sp.add_parser("grid"); p.add_argument("out"); p.add_argument("img"); p.add_argument("--step", type=float, default=0.1)
    a = ap.parse_args()
    {"sheet": cmd_sheet, "strip": cmd_strip, "crop": cmd_crop, "stats": cmd_stats, "diff": cmd_diff, "grid": cmd_grid}[a.cmd](a)


if __name__ == "__main__":
    main()
