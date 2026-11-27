"""Channel file parser and pure-math animation helpers for the POV-Ray -> Blender port.

No bpy imports here - this module can be imported in any standard Python environment.
"""

import os
import re

_CHANNEL_RE = re.compile(r'^\s*#declare\s+A_([A-Za-z0-9_]+)\s*=\s*([^;]+);')


def inc_path(frame: int) -> str:
    """Return the absolute path of not_yet/anim/fNNNN.inc for a given frame number."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, '..', 'not_yet', 'anim', f'f{int(frame):04d}.inc'))


def parse_inc(path: str) -> dict:
    """Parse a POV-Ray channel .inc file into a dictionary.

    Keys are lowercase channel names without the 'A_' prefix, mapped to float values.
    """
    chans = {}
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line_str = line.strip()
            if not line_str:
                continue
            m = _CHANNEL_RE.match(line_str)
            if m:
                key = m.group(1).lower()
                val = float(m.group(2).strip())
                chans[key] = val
    return chans


def clamp01(v: float) -> float:
    """Clamp a float value to the [0.0, 1.0] interval."""
    return min(1.0, max(0.0, float(v)))


def mix(a, b, t: float):
    """Linear interpolation between a and b by factor t.

    Supports float scalars, tuples, or lists.
    """
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t


def mix3(a, mid, b, t: float):
    """Piecewise linear interpolation over [0, 1] through mid at t=0.5.

    Matches POV-Ray's Mix3(A, Mid, B, T) macro:
      u = clamp01(T)
      u < 0.5 ? mix(A, Mid, u*2) : mix(Mid, B, (u - 0.5)*2)
    Supports float scalars, tuples, or lists.
    """
    u = clamp01(t)
    if u < 0.5:
        return mix(a, mid, u * 2.0)
    else:
        return mix(mid, b, (u - 0.5) * 2.0)


def lin(c):
    """Convert gamma 2.2 color(s) to linear, matching POV-Ray's Lin(C) macro.

    Supports a single float or a 3-tuple / 3-list RGB.
    """
    if isinstance(c, (tuple, list)):
        return tuple(pow(max(0.0, float(x)), 2.2) for x in c)
    return pow(max(0.0, float(c)), 2.2)


def sstep(a: float, b: float, v: float) -> float:
    """Hermite smoothstep interpolation between a and b for value v."""
    if b == a:
        return 0.0
    t = clamp01((v - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)
