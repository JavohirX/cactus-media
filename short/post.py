"""THE SEED - compositing pass.

Reads frames_color/cNNN.png (sRGB, 8 bit) + frames_depth/dNNN.png (16 bit, depth
encoded as exp(-d/25) by black fog) + anim/post.json (per-frame focus distance,
aperture, fade) and writes frames_final/fNNNN.png:

  * depth of field   - gather blur in layers, background and foreground separately,
                       so the sharp character never bleeds into the blurred backdrop
  * bloom            - soft-knee threshold, three gaussian octaves, stronger at sunset
  * vignette, grain  - subtle, the grain is animated (a new pattern every frame)
  * fade in / title  - 10 frame fade from black; "The Seed" over the closing fade

usage:  python post.py [first last] [--jobs N]
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
COLOR = os.path.join(HERE, 'frames_color', 'c{:03d}.png')
DEPTH = os.path.join(HERE, 'frames_depth', 'd{:03d}.png')
OUT = os.path.join(HERE, 'frames_final')
POST = json.load(open(os.path.join(HERE, 'anim', 'post.json')))['frames']
FADE_IN = 10                     # frames
DOF_SCALE = 1.5                  # aperture px (at 1080p) -> blur radius at infinity
LEVELS = [0.0, 1.0, 2.0, 3.5, 5.5, 8.0, 11.0, 15.0]

_title = None


# ------------------------------------------------------------------ helpers --
def disc(r):
    """Anti-aliased disc kernel of radius r, normalised."""
    n = int(math.ceil(r)) + 1
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32)
    k = np.clip(r + 0.5 - np.sqrt(xx * xx + yy * yy), 0, 1)
    return k / k.sum()


KERNELS = {r: disc(r) for r in LEVELS[1:]}
HALF = {r: disc(r / 2) for r in LEVELS[1:]}


def conv(img, r):
    """Disc blur; big radii are done at half resolution (4x cheaper, looks the same)."""
    if r < 3.5:
        return cv2.filter2D(img, -1, KERNELS[r], borderType=cv2.BORDER_REFLECT)
    h, w = img.shape[:2]
    small = cv2.resize(img, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    small = cv2.filter2D(small, -1, HALF[r], borderType=cv2.BORDER_REFLECT)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------- depth of field --
def depth_of_field(img, depth, focus, aper):
    """img linear float32 HxWx3, depth in scene units (inf for sky)."""
    rmax = DOF_SCALE * aper
    with np.errstate(divide='ignore', invalid='ignore'):
        rel = 1.0 - focus / depth                     # >0 behind focus, <0 in front
    rel = np.nan_to_num(rel, nan=1.0, posinf=1.0, neginf=-1.0)
    coc = np.clip(np.abs(rel) * rmax - 0.8, 0, min(rmax * 1.25, LEVELS[-1]))
    far = rel > 0
    coc_b = np.where(far, coc, 0).astype(np.float32)
    coc_n = np.where(far, 0, coc).astype(np.float32)

    # --- background: per level, only pixels that are themselves at least that
    #     blurry may contribute (no halo of the in-focus subject)
    layers = [img]
    for r in LEVELS[1:]:
        if r > rmax * 1.25 + 1:
            layers.append(layers[-1])
            continue
        w = smooth((coc_b - 0.35 * r) / (0.4 * r))[..., None]
        num = conv(img * w, r)
        den = conv(w, r)
        if den.ndim == 2:
            den = den[..., None]
        lay = np.where(den > 1e-3, num / np.maximum(den, 1e-3), img)
        layers.append(lay.astype(np.float32))
    out = img.copy()
    for i in range(len(LEVELS) - 1):
        lo, hi = LEVELS[i], LEVELS[i + 1]
        sel = (coc_b >= lo) & (coc_b < hi)
        if not sel.any():
            continue
        t = ((coc_b - lo) / (hi - lo))[..., None]
        mix = layers[i] * (1 - t) + layers[i + 1] * t
        out = np.where(sel[..., None], mix, out)
    top = coc_b >= LEVELS[-1]
    out = np.where(top[..., None], layers[-1], out)

    # --- foreground: near things blur outward over whatever is behind them
    a = smooth(coc_n / 2.0)
    if a.max() > 0.05:
        rn = float(np.percentile(coc_n[coc_n > 1.0], 90)) if (coc_n > 1.0).any() else 1.0
        rn = min(LEVELS[1:], key=lambda r: abs(r - rn))
        fa = conv(a, rn)[..., None]
        fg = conv(img * a[..., None], rn) / np.maximum(fa, 1e-3)
        fa = np.clip(fa * 1.15, 0, 1)
        out = out * (1 - fa) + fg * fa
    return out


# -------------------------------------------------------------------- bloom --
def bloom(img, strength):
    lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    knee = smooth((lum - 0.80) / 0.40)
    bright = img * knee[..., None]
    h, w = lum.shape
    small = cv2.resize(bright, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    acc = np.zeros_like(small)
    for sigma, wt in ((2.0, 0.45), (6.0, 0.35), (16.0, 0.2)):
        acc += wt * cv2.GaussianBlur(small, (0, 0), sigma)
    acc = cv2.resize(acc, (w, h), interpolation=cv2.INTER_LINEAR)
    return img + strength * acc


# -------------------------------------------------------------------- title --
def title_layer(w, h):
    """RGBA float layer with 'The Seed' (rendered once)."""
    global _title
    if _title is not None:
        return _title
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    fonts = 'C:/Windows/Fonts/'
    big = ImageFont.truetype(fonts + 'georgiaz.ttf', int(h * 0.15))
    small = ImageFont.truetype(fonts + 'georgiai.ttf', int(h * 0.028))
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = w // 2, int(h * 0.68)
    d.text((cx, cy), 'The Seed', font=big, fill=(255, 241, 214, 255), anchor='mm')
    sub = 'a  little  film  made  with  POV-Ray'
    d.text((cx, cy + int(h * 0.105)), sub, font=small, fill=(255, 226, 190, 210), anchor='mm')
    # soft shadow underneath
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sa = np.array(lay)[..., 3]
    sh.putalpha(Image.fromarray((sa * 0.55).astype(np.uint8)))
    sh = sh.filter(ImageFilter.GaussianBlur(h * 0.008))
    base = Image.new('RGBA', (w, h), (40, 14, 30, 0))
    base.putalpha(sh.getchannel('A'))
    comp = Image.alpha_composite(base, lay)
    _title = np.asarray(comp).astype(np.float32) / 255.0
    return _title


_vig = None


def vignette(w, h):
    global _vig
    if _vig is None:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx - w / 2) / (w / 2)) ** 2 * 0.8 + ((yy - h / 2) / (h / 2)) ** 2 * 0.8
        _vig = (1.0 - 0.13 * np.clip(r2, 0, 1.6) ** 1.25)[..., None]
    return _vig


# ------------------------------------------------------------------- frame --
def process(f):
    info = POST[f - 1]
    src = cv2.imread(COLOR.format(f), cv2.IMREAD_COLOR)
    if src is None:
        return f, 'missing colour'
    img = (src[..., ::-1].astype(np.float32) / 255.0) ** 2.2      # linear RGB
    h, w = img.shape[:2]

    if info['aper'] > 0:
        dep = cv2.imread(DEPTH.format(f), cv2.IMREAD_UNCHANGED)
        if dep is None:
            return f, 'missing depth'
        v = dep[..., 2].astype(np.float32) / 65535.0 if dep.ndim == 3 else dep.astype(np.float32) / 65535.0
        with np.errstate(divide='ignore'):
            depth = np.where(v > 1e-5, -25.0 * np.log(np.maximum(v, 1e-5)), np.inf)
        if depth.shape != (h, w):
            depth = cv2.resize(depth, (w, h), interpolation=cv2.INTER_NEAREST)
        img = depth_of_field(img, depth.astype(np.float32), info['focus'], info['aper'])

    img = bloom(img, 0.22 if info['shot'] < 7 else 0.42)

    # vignette
    img *= vignette(w, h)

    # back to display, then grain in display space (luminance only, mid-tone weighted)
    out = np.clip(img, 0, 1) ** (1 / 2.2)
    rng = np.random.default_rng(1000 + f)
    g = rng.standard_normal((h // 2, w // 2)).astype(np.float32)
    g = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
    lum = out.mean(axis=2)
    out += (0.010 * g * (0.5 + 2.0 * lum * (1 - lum)))[..., None]

    # fades and title
    k = 1.0
    if f <= FADE_IN:
        k = smooth((f - 1) / FADE_IN)
    fd = info['fade']
    k *= 1.0 - (0.5 * fd / 0.6 if fd <= 0.6 else 0.5 + 0.5 * (fd - 0.6) / 0.4)
    out *= k
    if info['fade'] > 0.01:
        lay = title_layer(w, h)
        a = lay[..., 3:] * smooth(info['fade'] / 0.6)
        out = out * (1 - a) + lay[..., :3] * a

    out = np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, f'f{f:04d}.png'), out[..., ::-1])
    return f, 'ok'


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    jobs = 4
    if '--jobs' in sys.argv:
        jobs = int(sys.argv[sys.argv.index('--jobs') + 1])
        args = [a for a in args if a != str(jobs)]
    first, last = (int(args[0]), int(args[1])) if len(args) >= 2 else (1, len(POST))
    os.makedirs(OUT, exist_ok=True)
    cv2.setNumThreads(2)
    with Pool(jobs) as pool:
        bad = []
        for i, (f, status) in enumerate(pool.imap_unordered(process, range(first, last + 1))):
            if status != 'ok':
                bad.append((f, status))
            if (i + 1) % 60 == 0:
                print(f'  {i + 1} frames composited', flush=True)
    print('done' if not bad else f'problems: {bad[:10]} ({len(bad)} total)')


if __name__ == '__main__':
    main()
