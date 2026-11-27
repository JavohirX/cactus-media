#!/usr/bin/env python3
"""NOT YET - animation dope sheet (60 s, 24 fps, 1440 frames).

Writes one POV-Ray include per frame (anim/f0001.inc ...) holding every
channel for that frame, plus anim/post.json for compositing.

Animation principles baked in (see the research notes):
  * characters animate ON TWOS (new pose every 2nd frame); camera moves on ones
  * keys sit on the 12 fps grid; holds are explicit (two equal keys)
  * every move has its own spacing: anticipation -> fast action -> overshoot -> settle
  * overlap / follow-through from springs (antenna, arms) driven by body acceleration
  * eyes lead: darts take 2 steps, blinks ride on head turns, lids + brows carry mood
  * "moving holds": a slow breath keeps the character alive while still
"""
import json
import math
import os

FPS = 24
NF = 1440
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'anim')
STEP = 1 / 12          # one pose on twos


def grid(t):
    return round(t * 12) / 12.0


def ease(kind, u):
    if kind == 'lin':
        return u
    if kind == 'io':
        return u * u * (3 - 2 * u)
    if kind == 'io5':
        return u * u * u * (u * (u * 6 - 15) + 10)
    if kind == 'i2':
        return u * u
    if kind == 'o2':
        return 1 - (1 - u) ** 2
    if kind == 'i3':
        return u ** 3
    if kind == 'o3':
        return 1 - (1 - u) ** 3
    if kind == 'o5':
        return 1 - (1 - u) ** 5
    if kind == 'back':                      # overshoot, then settle
        c1 = 1.70158
        c3 = c1 + 1
        return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2
    if kind == 'step':
        return 0.0 if u < 1 else 1.0
    raise ValueError(kind)


class Ch:
    """A keyed channel. k() = reach value v at time t using easing e."""

    def __init__(self, v0, name=''):
        self.name = name
        self.keys = [(-10.0, float(v0), 'lin')]

    @property
    def last(self):
        return self.keys[-1][1]

    def k(self, t, v, e='io'):
        t = grid(t)
        if t < self.keys[-1][0] - 1e-9:
            raise ValueError(f'{self.name}: key at {t:.3f} before {self.keys[-1][0]:.3f}')
        self.keys.append((t, float(v), e))
        return self

    def to(self, t0, t1, v, e='io'):
        """Hold the current value until t0, then move to v by t1."""
        self.k(t0, self.last, 'lin')
        self.k(t1, v, e)
        return self

    def at(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        for i in range(1, len(ks)):
            t1, v1, e1 = ks[i]
            if t <= t1 + 1e-9:
                t0, v0, _ = ks[i - 1]
                if t1 - t0 < 1e-9:
                    return v1
                u = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
                return v0 + (v1 - v0) * ease(e1, u)
        return ks[-1][1]


DEFAULTS = dict(
    # body
    bx=-8.6, by=0.0, bz=-1.2, yaw=-90.0, leanf=0.0, leans=0.0, sq=0.0, smear=0.0,
    # face
    eyex=0.3, eyey=0.0, pup=1.0, lid=0.12, lidl=0.0, lidr=0.0, lowlid=0.0, blink=0.0,
    browlh=0.0, browrh=0.0, browlt=0.0, browrt=0.0,
    mopen=0.0, msmile=0.45, mw=1.0, mo=0.0, blush=0.35,
    # limbs
    armlr=14.0, armlf=8.0, armrr=14.0, armrf=8.0, footl=0.0, footr=0.0,
    perk=0.0, tipglow=0.0, emanata=0.0, pinr=0.0,
    # props
    seed=0.0, glint=0.0, mound=0.0, bulge=0.0,
    plant=0.0, leaf=0.0, bud=0.0, popen=0.0, glow=0.0, ride=0.0,
    # look
    mood=0.0, fade=0.0, aper=0.0, keyx=-0.55, keyy=0.62, keyz=-0.56,
    camx=0.0, camy=0.0, camz=0.0, lookx=0.0, looky=0.0, lookz=0.0, fov=50.0,
    # Sol (snail) + new contract channels
    snx=6.3, snz=2.2, snyaw=90.0, snph=0.0, snstl=0.0, snstr=0.0,
    sneyex=0.0, sneyey=0.0, snblink=0.0, snsmile=0.6, snup=0.0, snsq=0.0,
    zzz=0.0, breath=0.014, cloudx=0.0,
)
C = {n: Ch(v, n) for n, v in DEFAULTS.items()}
S = dict(x=DEFAULTS['bx'], z=DEFAULTS['bz'], y=0.0)   # where Bloop stands now

SEED = (1.5, 0.0, 0.8)
def seat(ph):
    """Height of the flower's centre above the stalk top (flower grows with the plant)."""
    return 0.31 * (1 + 0.22 * max(0.0, ph - 1.15))

# ---------------------------------------------------------------- helpers ---
EXPR = {
    #            browlh browrh browlt browrt mopen msmile  mw   mo   lid  lowlid blush pup
    'neutral':  (0.00,  0.00,  0.00,  0.00,  0.00, 0.45, 1.00, 0.0, 0.12, 0.00, 0.35, 1.00),
    'curious':  (0.55,  0.05,  0.10, -0.10,  0.00, 0.15, 0.70, 0.0, 0.02, 0.00, 0.35, 1.10),
    'wonder':   (0.60,  0.60, -0.20, -0.20,  0.40, 0.10, 0.55, 1.0, 0.00, 0.00, 0.60, 1.40),
    'joy':      (0.45,  0.45,  0.00,  0.00,  0.55, 1.00, 1.15, 0.0, 0.05, 0.35, 0.90, 1.25),
    'proud':    (0.25,  0.25,  0.15,  0.15,  0.00, 0.80, 1.05, 0.0, 0.42, 0.20, 0.60, 1.00),
    'determined': (-0.10, -0.10, 0.45, 0.45, 0.00, 0.30, 0.90, 0.0, 0.20, 0.00, 0.35, 1.00),
    'bored':    (-0.15, -0.05,  0.00,  0.00,  0.00, 0.00, 0.80, 0.0, 0.48, 0.00, 0.25, 0.90),
    'sad':      (0.20,  0.20, -0.65, -0.65,  0.00, -0.35, 0.80, 0.0, 0.38, 0.00, 0.20, 1.00),
    'shock':    (1.00,  1.00, -0.10, -0.10,  0.80, 0.00, 0.70, 1.0, -0.05, 0.00, 0.20, 0.65),
    'content':  (0.20,  0.20, -0.10, -0.10,  0.00, 0.85, 1.05, 0.0, 0.80, 0.45, 0.80, 1.00),
}
EXPR_CH = ('browlh', 'browrh', 'browlt', 'browrt', 'mopen', 'msmile', 'mw', 'mo',
           'lid', 'lowlid', 'blush', 'pup')


def expr(t, name, dur=0.25, e='back', **over):
    vals = dict(zip(EXPR_CH, EXPR[name]))
    vals.update(over)
    for ch, v in vals.items():
        C[ch].to(t, t + dur, v, 'io' if ch in ('mo',) else e)


def dart(t, x, y):
    """Eye dart: two steps, no floaty in-between."""
    C['eyex'].to(t, t + 2 * STEP, x, 'o3')
    C['eyey'].to(t, t + 2 * STEP, y, 'o3')


def blink(t, hold=1):
    C['blink'].to(t, t + STEP, 1.0, 'i2')
    C['blink'].k(t + (1 + hold) * STEP, 1.0, 'lin')
    C['blink'].k(t + (3 + hold) * STEP, 0.0, 'o2')


def turn(t0, t1, yaw, e='back', with_blink=True):
    C['yaw'].to(t0, t1, yaw, e)
    if with_blink:
        blink(t0 + STEP)


# ---- rig replica: mirrors film.pov (Arm / HandPos and the Bloop transforms) so
#      hands can be placed exactly where they must touch something
def _rx(v, d):
    a = math.radians(d); x, y, z = v
    return (x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a))


def _ry(v, d):
    a = math.radians(d); x, y, z = v
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


def _rz(v, d):
    a = math.radians(d); x, y, z = v
    return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)


def hand_local(s, raise_, fwd, sq=0.0, leanf=0.0, leans=0.0):
    """Hand centre in Bloop's frame after squash and lean (before yaw/translate)."""
    br = 0.62
    n = math.sqrt(0.95 ** 2 + 0.22 ** 2 + 0.06 ** 2)
    sh = (s * 0.95 / n * br * 0.9, br - 0.22 / n * br * 0.9, -0.06 / n * br * 0.9)
    d = _rz(_rx((0, -1, 0), fwd), s * raise_)
    h = tuple(a + b * 0.40 for a, b in zip(sh, d))
    sy = max(0.35, 1 + sq)
    sxz = 1 / math.sqrt(sy)
    return _rz(_rx((h[0] * sxz, h[1] * sy, h[2] * sxz), -leanf), leans)


def heading(dx, dz):
    """Yaw that points Bloop's face along (dx, dz)  (face = (-sin yaw, -cos yaw))."""
    return math.degrees(math.atan2(-dx, -dz))


# The pick-up / planting pose: squat, tilt toward the hand, ONE hand to the ground at
# the front-right (a ball can't bend over without face-planting, so it never does).
REACH = dict(sq=-0.15, leanf=12.0, leans=-8.0, lr=26.0, lf=18.0, rr=-5.0, rf=65.0)
PAT_DOWN = (40.0, 110.0)          # right arm (raise, fwd): hand on top of the mound
PAT_UP = (15.0, 130.0)
CARRY = (25.0, 85.0)              # right hand up beside the face, seed on top
PLANT_YAW = -35.0
_h = _ry(hand_local(1, REACH['rr'], REACH['rf'], REACH['sq'], REACH['leanf'], REACH['leans']), PLANT_YAW)
SPOT = (SEED[0] - _h[0], SEED[2] - _h[2])      # where Bloop stands to reach the seed


def _free(ch, t):
    """True if channel ch has no key after time t (keys must stay in order)."""
    return C[ch].keys[-1][0] <= grid(t) + 1e-9


def hop(t0, x1, z1, h, dur=0.5, y1=0.0, settle=True, lean=9.0, land_sq=0.28,
        face=True, cheat=0.0, energy=1.0, swing=True, swing_right=True):
    """A hop with anticipation, stretch, squash and settle. The body turns into the
    direction of travel during the anticipation (eyes first), arms swing back on the
    crouch / up on take-off / trail on the way down, feet tuck in the air.
    Set swing_right=False to swing only the left arm (keeping right-hand carry pose)."""
    x0, z0, y0 = S['x'], S['z'], S['y']
    ta = t0 - 2 * STEP
    if face and math.hypot(x1 - x0, z1 - z0) > 0.3:
        yw = C['yaw']
        cur = yw.last
        tgt = heading(x1 - x0, z1 - z0) + cheat
        tgt = cur + ((tgt - cur + 180) % 360 - 180)
        if abs(tgt - cur) > 4:
            ts = max(ta - STEP, yw.keys[-1][0])
            if abs(tgt - cur) >= 25 and _free('eyex', ts - 2 * STEP) and _free('eyey', ts - 2 * STEP):
                side = 1.0 if tgt < cur else -1.0      # lower yaw turns toward local +x
                dart(ts - 2 * STEP, 0.85 * side, -0.05)          # eyes get there first
                dart(t0 + STEP, 0.1 * side, -0.3)                # then look at the landing
                if _free('blink', ts):
                    blink(ts)
            yw.to(ts, t0 + STEP, tgt, 'io')
    if swing:
        arm_chs = ('armlr', 'armlf', 'armrr', 'armrf') if swing_right else ('armlr', 'armlf')
        a0 = max(ta, max(C[n].keys[-1][0] for n in arm_chs))
        if a0 < t0 - STEP:
            rl, fl_ = C['armlr'].last, C['armlf'].last
            rr, fr = C['armrr'].last, C['armrf'].last

            def lerp(a, b):
                return a + (b - a) * energy

            def _swing(t_a, t_b, l1, l2, r1, r2, e):
                if swing_right:
                    arms(t_a, t_b, l1, l2, r1, r2, e=e)
                else:
                    C['armlr'].to(t_a, t_b, l1, e)
                    C['armlf'].to(t_a, t_b, l2, e)

            _swing(a0, t0 - STEP, lerp(rl, 4), lerp(fl_, -32), lerp(rr, 4), lerp(fr, -32), 'o3')
            _swing(t0 - STEP, t0 + dur * 0.3, lerp(rl, 52), lerp(fl_, 26), lerp(rr, 52), lerp(fr, 26), 'o3')
            _swing(t0 + dur * 0.3, t0 + dur, lerp(rl, 72), lerp(fl_, 4), lerp(rr, 72), lerp(fr, 4), 'io')
            if settle:
                _swing(t0 + dur, t0 + dur + 3 * STEP, rl, fl_, rr, fr, 'back')
            else:
                _swing(t0 + dur, t0 + dur + STEP, lerp(rl, 24), lerp(fl_, 10), lerp(rr, 24), lerp(fr, 10), 'o3')
    for n in ('footl', 'footr'):
        if _free(n, t0):
            C[n].to(t0, t0 + dur * 0.4, 0.45 * energy, 'o2')
            C[n].k(t0 + dur * 0.85, 0.0, 'io')
    sq = C['sq']
    sq.to(ta, t0 - STEP, -0.22, 'o3')            # anticipation crouch
    sq.k(t0, 0.20, 'o5')                          # spring up: stretch
    sq.k(t0 + dur * 0.45, 0.02, 'io')             # round at the apex
    sq.k(t0 + dur, 0.10, 'i2')                    # stretch into the landing
    sq.k(t0 + dur + STEP, -land_sq, 'o3')         # contact squash
    if settle:
        sq.k(t0 + dur + 3 * STEP, 0.06, 'io')     # rebound
        sq.k(t0 + dur + 5 * STEP, 0.0, 'io')      # settle
    C['bx'].to(t0, t0 + dur, x1, 'lin')
    C['bz'].to(t0, t0 + dur, z1, 'lin')
    C['by'].to(t0, t0 + dur * 0.5, (y0 + y1) / 2 + h, 'o2')
    C['by'].k(t0 + dur, y1, 'i2')
    lf = C['leanf']
    lf.to(ta, t0, -4, 'io')
    lf.k(t0 + dur * 0.35, lean, 'o3')
    lf.k(t0 + dur + STEP, -2, 'io')
    if settle:
        lf.k(t0 + dur + 5 * STEP, 0, 'back')
    S.update(x=x1, z=z1, y=y1)
    return t0 + dur


def arms(t0, t1, lr, lf, rr=None, rf=None, e='back'):
    C['armlr'].to(t0, t1, lr, e)
    C['armlf'].to(t0, t1, lf, e)
    C['armrr'].to(t0, t1, lr if rr is None else rr, e)
    C['armrf'].to(t0, t1, lf if rf is None else rf, e)


def cam(t0, t1, p0, p1, l0, l1, fov, e='io', key=(-0.55, 0.62, -0.56)):
    """A shot: camera glides from p0/l0 to p1/l1 (cut at t0, so no blend in).
    Each shot also gets its own key-light direction, lit for its camera."""
    for n, v in zip(('keyx', 'keyy', 'keyz'), key):
        C[n].k(t0, v, 'step')
    for n, a, b in zip(('camx', 'camy', 'camz'), p0, p1):
        C[n].k(t0, a, 'step').k(t1, b, e)
    for n, a, b in zip(('lookx', 'looky', 'lookz'), l0, l1):
        C[n].k(t0, a, 'step').k(t1, b, e)
    C['fov'].k(t0, fov, 'step').k(t1, fov, 'lin')


def _build_sol_table(n=2000):
    p0 = (6.3, 2.2)
    pc = (4.75, -0.15)
    p1 = (2.1, 0.55)
    pts = []
    s = 0.0
    prev = p0
    for i in range(n + 1):
        u = i / n
        m = 1.0 - u
        x = m * m * p0[0] + 2 * m * u * pc[0] + u * u * p1[0]
        z = m * m * p0[1] + 2 * m * u * pc[1] + u * u * p1[1]
        dx = 2 * m * (pc[0] - p0[0]) + 2 * u * (p1[0] - pc[0])
        dz = 2 * m * (pc[1] - p0[1]) + 2 * u * (p1[1] - pc[1])
        if i > 0:
            s += math.hypot(x - prev[0], z - prev[1])
        pts.append((s, x, z, heading(dx, dz)))
        prev = (x, z)
    return pts, s


_SOL_PTS, _SOL_LEN = _build_sol_table()


def sol_path(t):
    """Sol's (snx, snz, snyaw, snph) at time t (~0.14 u/s to rest at (2.1, 0.55) at t=35)."""
    if t <= 0.0:
        _, x, z, yaw = _SOL_PTS[0]
        return x, z, yaw, 0.0
    if t >= 35.0:
        _, x, z, yaw = _SOL_PTS[-1]
        return x, z, yaw, _SOL_LEN / 0.2
    target_s = _SOL_LEN * (t / 35.0)
    lo, hi = 0, len(_SOL_PTS) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if _SOL_PTS[mid][0] <= target_s:
            lo = mid
        else:
            hi = mid
    s0, x0, z0, y0 = _SOL_PTS[lo]
    s1, x1, z1, y1 = _SOL_PTS[hi]
    w = (target_s - s0) / max(1e-9, s1 - s0)
    dy = (y1 - y0 + 180) % 360 - 180
    return x0 + w * (x1 - x0), z0 + w * (z1 - z0), y0 + w * dy, target_s / 0.2


def snail_eyes_world(r):
    """Midpoint between Sol's two eyes in world space (mirrors film.pov Snail())."""
    sy = max(0.4, 1 + r['snsq'])
    sxz = 1 / math.sqrt(sy)
    hy = 0.095 + 0.125 * r['snup']
    hz = -0.18 + 0.030 * r['snup']
    pts = []
    for s in (-1, 1):
        pitch = r['snstl'] if s < 0 else r['snstr']
        p = _rx(_rz((0.0, 0.168, 0.0), -s * 10.0), -pitch)
        p = (p[0] + s * 0.046, p[1] + 0.072, p[2] - 0.050)
        p = _rx(p, 30.0 * r['snup'])
        p = (p[0] * sxz, (p[1] + hy) * sy, (p[2] + hz) * sxz)
        p = _ry(p, r['snyaw'])
        pts.append((r['snx'] + p[0], p[1], r['snz'] + p[2]))
    return tuple((pts[0][i] + pts[1][i]) * 0.5 for i in range(3))


SHOTS = [  # start, end, name, aperture (px at 1080p), focus target
    (0.0,  5.5,  'wide_arrive', 0.0, 'bloop'),
    (5.5,  11.0, 'plant',       2.5, 'bloop'),
    (11.0, 16.0, 'wait_1',      2.5, 'bloop'),
    (16.0, 18.5, 'snail_cut',   3.5, 'snail'),
    (18.5, 25.0, 'wait_2',      2.0, 'bloop'),
    (25.0, 33.0, 'timelapse',   3.2, 'bloop'),
    (33.0, 39.0, 'bloom',       2.5, 'both'),
    (39.0, 46.0, 'wake',        2.0, 'bloop'),
    (46.0, 55.0, 'together',    0.0, 'both'),
    (55.0, 60.0, 'title',       0.0, 'both'),
]

# ================================================================ TIMELINE ==
# Initial state: Bloop carries the seed in his right hand
C['seed'].k(0.0, 1.0, 'step')
C['pinr'].k(0.0, 1.0, 'step')
C['armrr'].k(0.0, CARRY[0], 'step')
C['armrf'].k(0.0, CARRY[1], 'step')

# ---- SHOT A (0.0 - 5.5) wide_arrive: Bloop hops in holding the seed --------
cam(0.0, 5.5, (-3.8, 2.3, -12.5), (-2.9, 1.9, -10.8), (-3.0, 1.0, 1.5), (-1.6, 0.95, 1.5), 50)
hop(0.42, -6.5, -0.65, 0.85, 0.50, settle=False, cheat=14, swing_right=False)
hop(1.33, -4.4, -0.15, 0.85, 0.50, settle=False, cheat=14, swing_right=False)
hop(2.25, -2.5,  0.22, 0.80, 0.50, settle=False, cheat=14, swing_right=False)
hop(3.17, -0.8,  0.40, 0.50, 0.42, land_sq=0.32, cheat=14, swing_right=False)
C['armlr'].to(3.83, 4.08, 14.0, 'io')
C['armlf'].to(3.83, 4.08, 8.0, 'io')
expr(3.75, 'curious', 0.25)
dart(4.08, -0.65, -0.15)                                    # look around ...
turn(4.17, 4.50, -35.0)
dart(4.58, 0.85, -0.35)                                     # eyes find the planting spot
C['perk'].to(4.67, 4.83, 0.9, 'back')
turn(4.75, 5.17, -75.0)                                     # body turns to it
dart(4.92, 0.20, -0.35)
expr(4.92, 'determined', 0.25)

# ---- SHOT B (5.5 - 11.0) plant: two small hops + proven planting block -----
cam(5.5, 11.0, (5.42, 1.2, -1.85), (5.1, 1.12, -1.65), (0.95, 0.55, 0.85), (0.9, 0.55, 0.85), 44, key=(0.2, 0.62, -0.75))
hop(5.75, (SPOT[0] - 0.8) / 2, (SPOT[1] + 0.4) / 2, 0.42, 0.42, settle=False, lean=12, swing_right=False)
hop(6.42, SPOT[0], SPOT[1], 0.38, 0.42, land_sq=0.24, lean=12, swing_right=False)
dart(6.92, 0.55, -0.9)                                      # eyes on the spot...
turn(7.00, 7.33, PLANT_YAW, 'io', with_blink=False)         # ...body squares up to it
dart(7.17, 0.85, -0.85)
P = REACH
expr(7.33, 'determined', 0.2, msmile=0.1, mw=0.6)           # concentrating
C['leanf'].to(7.42, 7.83, P['leanf'], 'io')                 # squat + tilt, one hand down
C['leans'].to(7.42, 7.83, P['leans'], 'io')
C['sq'].to(7.42, 7.83, P['sq'], 'io')
arms(7.42, 7.83, P['lr'], P['lf'], P['rr'], P['rf'], e='io')
C['sq'].to(7.92, 8.08, P['sq'] - 0.05, 'i2')                # press it in
C['seed'].k(8.00, 1, 'lin').k(8.08, 2, 'step')              # into the ground
C['mound'].to(8.00, 8.33, 1.0, 'back')
C['sq'].to(8.08, 8.25, P['sq'], 'o3')
for tp in (8.42, 8.83):                                     # pat, pat (on top of the mound)
    arms(tp, tp + 0.12, P['lr'], P['lf'], PAT_UP[0], PAT_UP[1], e='o3')
    arms(tp + 0.12, tp + 0.25, P['lr'], P['lf'], PAT_DOWN[0], PAT_DOWN[1], e='i2')
    C['sq'].to(tp + 0.12, tp + 0.25, P['sq'] - 0.04, 'i2')
    C['sq'].to(tp + 0.25, tp + 0.33, P['sq'], 'o2')
expr(9.00, 'joy', 0.25, mopen=0.0)                          # satisfied
C['leanf'].to(9.25, 9.58, 0, 'back')                        # stand up
C['leans'].to(9.25, 9.58, 0, 'back')
C['sq'].to(9.25, 9.58, 0.0, 'back')
arms(9.25, 9.58, 14, 8)
C['pinr'].to(9.25, 9.50, 0.0, 'io')
_f = (-math.sin(math.radians(PLANT_YAW)), -math.cos(math.radians(PLANT_YAW)))
BACK = (SPOT[0] - 0.42 * _f[0], SPOT[1] - 0.42 * _f[1])
hop(9.75, BACK[0], BACK[1], 0.22, 0.33, lean=-6, face=False, energy=0.4)   # hop back to admire it
expr(10.25, 'proud', 0.3)
arms(10.33, 10.67, 62, -25)                                 # hands on hips
C['leanf'].to(10.50, 10.67, 9, 'o3')                        # proud nod
C['leanf'].to(10.67, 10.92, 0, 'back')

# ---- SHOT C (11.0 - 16.0) wait_1: push-in, peer, pat, taps, deadpan, sigh ---
cam(11.0, 16.0, (5.1, 1.12, -1.65), (4.25, 0.98, -1.15), (0.9, 0.55, 0.85), (0.85, 0.52, 0.85), 44, key=(0.2, 0.62, -0.75))
dart(11.08, 0.55, -0.55)
expr(11.17, 'curious', 0.25, lid=0.15, msmile=0.5)          # "Any second now"
C['sq'].to(11.42, 11.75, -0.14, 'io')                       # peer at the mound
C['leanf'].to(11.42, 11.75, 16.0, 'io')
C['leans'].to(11.42, 11.75, -6.0, 'io')
arms(11.42, 11.75, 24, 18)
expr(12.25, 'determined', 0.2, msmile=0.15, mw=0.75)        # "come on"
C['pinr'].to(12.25, 12.33, 1.0, 'lin')
arms(12.33, 12.45, P['lr'], P['lf'], PAT_UP[0], PAT_UP[1], e='o3')
arms(12.45, 12.58, P['lr'], P['lf'], PAT_DOWN[0], PAT_DOWN[1], e='i2')
C['sq'].to(12.45, 12.58, -0.18, 'i2')
C['sq'].to(12.58, 12.67, -0.14, 'o2')
C['sq'].to(12.75, 13.08, 0.0, 'back')                       # stand up
C['leanf'].to(12.75, 13.08, 0.0, 'back')
C['leans'].to(12.75, 13.08, 0.0, 'back')
arms(12.75, 13.08, 14, 8)
C['pinr'].to(12.75, 13.00, 0.0, 'io')
expr(13.08, 'bored', 0.35, e='io')
for tp in (13.25, 13.58, 13.92):                            # foot taps x3
    C['footr'].to(tp, tp + 0.08, 1.0, 'o3')
    C['footr'].to(tp + 0.08, tp + 0.25, 0.0, 'i2')
dart(14.25, 0.45, 0.05)                                     # eyes to camera first...
turn(14.42, 14.75, -58, 'io')                               # ...then body into lens
dart(14.50, 0.0, 0.05)
expr(14.42, 'bored', 0.2, lid=0.55)
# deadpan hold 14.75 - 15.17
C['sq'].to(15.17, 15.42, 0.09, 'io')                        # inhale
expr(15.17, 'sad', 0.35, e='io')
C['sq'].to(15.42, 15.83, -0.20, 'o3')                       # big sigh: deflate
arms(15.42, 15.83, 4, 6, e='io')
C['perk'].to(15.42, 15.83, -0.8, 'io')                      # antenna droops

# ---- SHOT D (16.0 - 18.5) snail_cut: low close-up on Sol -------------------
_sx0, _sz0, _, _ = sol_path(16.0)
_sx1, _sz1, _, _ = sol_path(18.5)
_smx, _smz = 0.5 * (_sx0 + _sx1), 0.5 * (_sz0 + _sz1)
cam(16.0, 18.5, (_smx - 0.90, 0.56, _smz - 1.28), (_smx - 0.96, 0.56, _smz - 1.28),
    (_smx - 0.06, 0.32, _smz), (_smx - 0.12, 0.32, _smz), 48, key=(-0.45, 0.65, -0.60))
C['snstl'].to(16.00, 16.33, 10.0, 'io').to(16.33, 16.75, -6.0, 'io')
C['snstr'].to(16.00, 16.33, -8.0, 'io').to(16.33, 16.75, 10.0, 'io')
C['snblink'].to(16.42, 16.50, 1.0, 'i2').k(16.58, 1.0, 'lin').k(16.75, 0.0, 'o2')
C['snstl'].to(16.75, 17.17, -24.0, 'back')                  # one stalk turns toward Bloop (off screen)
C['snstr'].to(16.75, 17.17, 4.0, 'io')
C['sneyex'].to(16.75, 17.00, -0.55, 'o3')
C['sneyey'].to(16.75, 17.00, 0.15, 'o3')
C['snsmile'].to(16.83, 17.17, 0.85, 'io')
C['snstl'].to(17.67, 18.08, 8.0, 'io').to(18.08, 18.50, 0.0, 'io')
C['snstr'].to(17.67, 18.08, -6.0, 'io').to(18.08, 18.50, 0.0, 'io')
C['sneyex'].to(17.67, 17.92, 0.0, 'o3')
C['sneyey'].to(17.67, 17.92, 0.0, 'o3')
C['snsmile'].to(17.75, 18.08, 0.65, 'io')

# ---- SHOT E (18.5 - 25.0) wait_2: pace, ear to ground, sulk, doze off ------
cam(18.5, 25.0, (0.35, 1.22, -4.85), (0.20, 1.18, -4.65), (0.65, 0.84, 0.45), (0.65, 0.80, 0.45), 52, key=(-0.45, 0.64, -0.62))
C['sq'].to(18.50, 18.75, 0.0, 'back')
C['perk'].to(18.50, 18.75, 0.0, 'io')
arms(18.50, 18.75, 14, 8)
expr(18.50, 'bored', 0.25)
dart(18.50, 0.85, -0.20)
turn(18.50, 18.75, 34.0, 'io', with_blink=False)
C['leans'].to(18.50, 18.75, -8.0, 'io')
# pace hop 1 (left-front)
C['leans'].to(18.83, 19.08, 0.0, 'io')
dart(18.75, 0.45, -0.10)
turn(18.83, 19.08, heading(-0.35 - S['x'], 0.45 - S['z']), 'io')
hop(19.17, -0.35, 0.45, 0.28, 0.33, settle=False, lean=8, energy=0.45)
dart(19.50, 0.95, -0.20)                                    # eyes snap back to mound
# pace hop 2 (sideways right across frame, staying in front of mound)
turn(19.58, 19.83, heading(0.80 - S['x'], 0.28 - S['z']), 'io', with_blink=False)
hop(19.92, 0.80, 0.28, 0.28, 0.33, settle=False, lean=8, energy=0.45)
dart(20.33, -0.75, -0.10)                                   # eyes lead front turn to hop 3
# pace hop 3 (sideways left to sleep spot, keeping front-profile)
turn(20.33, 20.58, heading(0.20 - S['x'], 0.15 - S['z']), 'io')
hop(20.67, 0.20, 0.15, 0.28, 0.33, settle=True, lean=8, energy=0.45)
dart(21.08, 0.90, -0.20)                                    # eyes snap to mound (screen right)
turn(21.08, 21.33, 34.0, 'io', with_blink=False)            # settle face-on to camera
C['leans'].to(21.08, 21.33, -8.0, 'io')                     # head tilt toward mound
# ear to the ground: face-on with sideways lean and curious eyes
C['leans'].to(21.42, 21.75, -17.0, 'io')
C['footr'].to(21.42, 21.75, 0.18, 'io')
C['sq'].to(21.42, 21.75, -0.18, 'io')
C['leanf'].to(21.42, 21.75, 8.0, 'io')
C['perk'].to(21.42, 21.75, 1.0, 'back')
arms(21.42, 21.75, 22, 16, 128, 16)
expr(21.42, 'curious', 0.25)
dart(21.42, 0.85, -0.30)
# "Fine." Sulk: eyes leave the mound pointedly, sit low, nod twice, sleep
C['leans'].to(22.25, 22.50, 0.0, 'io')
C['footr'].to(22.25, 22.50, 0.0, 'io')
C['leanf'].to(22.25, 22.50, 0.0, 'io')
C['sq'].to(22.25, 22.50, 0.0, 'io')
C['perk'].to(22.25, 22.50, -0.5, 'io')
arms(22.25, 22.50, 14, 8)
expr(22.25, 'sad', 0.25)
dart(22.25, 0.90, -0.15)                                    # eyes linger on mound
blink(22.50)
dart(22.58, -0.55, -0.25)                                   # eyes leave the mound pointedly
dart(22.92, 0.0, -0.20)                                     # settle eyes forward-down
C['sq'].to(22.92, 23.25, -0.16, 'io')                       # sit low
arms(22.92, 23.25, 4, 6)
C['leanf'].to(22.92, 23.25, 6.0, 'io')
C['perk'].to(22.92, 23.25, -0.65, 'io')
expr(22.92, 'bored', 0.30, lid=0.58, msmile=0.15, mw=0.75)
# head nods twice, lids droop, eyes shut, Zzz starts
C['leanf'].to(23.33, 23.50, 16.0, 'i2').to(23.50, 23.67, 5.0, 'o2')
C['lid'].to(23.33, 23.58, 0.78, 'io')
C['leanf'].to(23.75, 23.92, 18.0, 'i2').to(23.92, 24.08, 6.0, 'o2')
C['lid'].to(23.75, 24.00, 0.92, 'io')
C['blink'].to(24.08, 24.33, 1.0, 'i2')
C['lid'].to(24.08, 24.33, 0.95, 'io')
C['lowlid'].to(24.08, 24.33, 0.0, 'io')
C['msmile'].to(24.08, 24.33, 0.0, 'io')
C['mw'].to(24.08, 24.33, 0.68, 'io')
C['browlh'].to(24.08, 24.33, 0.05, 'io')
C['browrh'].to(24.08, 24.33, 0.05, 'io')
C['browlt'].to(24.08, 24.33, -0.10, 'io')
C['browrt'].to(24.08, 24.33, -0.10, 'io')
C['zzz'].to(24.17, 24.75, 1.0, 'io')
C['breath'].to(24.08, 24.58, 0.035, 'io')

# ---- SHOT F (25.0 - 33.0) timelapse: push-in on sleeping Bloop, sunset -----
cam(25.0, 33.0, (0.68, 1.04, -5.50), (0.60, 1.00, -5.00), (1.12, 1.12, 0.50), (1.10, 1.12, 0.50), 50, key=(-0.45, 0.64, -0.62))
# key light arcs smoothly from morning through golden afternoon to sunset
C['keyx'].to(25.33, 27.00,  0.15, 'io').to(27.00, 29.00, 0.58, 'io').to(29.00, 31.00, 0.74, 'io').to(31.00, 32.75, 0.80, 'io')
C['keyy'].to(25.33, 27.00,  0.62, 'io').to(27.00, 29.00, 0.42, 'io').to(29.00, 31.00, 0.24, 'io').to(31.00, 32.75, 0.12, 'io')
C['keyz'].to(25.33, 27.00, -0.25, 'io').to(27.00, 29.00, 0.25, 'io').to(29.00, 31.00, 0.48, 'io').to(31.00, 32.75, 0.59, 'io')
C['mood'].to(25.25, 32.75, 1.0, 'lin')
C['cloudx'].to(25.00, 33.00, 40.0, 'io')
C['bulge'].to(25.50, 26.17, 1.0, 'i2').to(26.17, 26.67, 0.0, 'o3')
C['plant'].to(25.92, 27.00, 0.48, 'o2').to(27.00, 32.33, 1.15, 'io')
C['leaf'].to(26.50, 27.42, 0.40, 'o2').to(27.42, 32.33, 1.0, 'io')
C['bud'].to(27.67, 32.50, 1.0, 'io')

# ---- SHOT G (33.0 - 39.0) bloom: low angle, flower opens, Sol arrives ------
cam(33.0, 39.0, (1.15, 0.48, -4.30), (1.20, 0.42, -3.55), (3.10, 1.16, 0.65), (2.62, 0.86, 0.65), 48, key=(0.80, 0.12, 0.59))
C['popen'].to(33.50, 34.42, 1.0, 'back')
C['leaf'].to(33.50, 34.25, 1.25, 'back')
C['glow'].to(33.58, 33.92, 1.0, 'o3').to(33.92, 34.83, 0.55, 'io')
# Sol arrives at t=35, stops, lifts head & stalks up to the flower, blinks, smiles
C['snup'].to(35.08, 35.58, 1.0, 'io')
C['snstl'].to(35.08, 35.58, -10.0, 'io')
C['snstr'].to(35.08, 35.58, -8.0, 'io')
C['sneyex'].to(35.08, 35.42, -0.15, 'o3')
C['sneyey'].to(35.08, 35.42, 0.85, 'o3')
C['snsmile'].to(35.17, 35.67, 1.0, 'back')
C['snblink'].to(36.33, 36.42, 1.0, 'i2').k(36.50, 1.0, 'lin').k(36.67, 0.0, 'o2')

# ---- SHOT H (39.0 - 46.0) wake: yawn, turn, see flower, notice Sol ---------
cam(39.0, 46.0, (3.60, 1.12, -5.20), (5.45, 1.08, -2.90), (1.20, 0.90, 0.55), (1.35, 0.90, 0.55), 52, key=(0.80, 0.12, 0.59))
C['zzz'].to(39.17, 39.75, 0.0, 'io')
C['breath'].to(39.17, 39.75, 0.014, 'io')
C['blink'].to(39.25, 39.50, 0.45, 'o2').to(39.58, 39.75, 0.85, 'i2').to(39.75, 40.00, 0.0, 'o2')
C['lid'].to(39.25, 39.75, 0.45, 'io')
C['lowlid'].to(39.25, 39.75, 0.0, 'io')
C['perk'].to(39.33, 39.83, 0.0, 'io')
# stretch + yawn
arms(40.00, 40.50, 145, 20, e='o3')
C['sq'].to(40.00, 40.42, 0.25, 'o3').to(40.75, 41.17, 0.0, 'back')
C['leanf'].to(40.00, 40.42, -10.0, 'io').to(40.75, 41.17, 0.0, 'io')
expr(40.00, 'wonder', 0.35, mopen=0.75, mo=1.0, msmile=0.0, mw=0.65, lid=0.55, browlh=0.3, browrh=0.3)
arms(40.75, 41.17, 14, 8)
expr(40.75, 'neutral', 0.30)
# turns around (eyes first) -> shock -> wonder -> joy
dart(41.25, 0.95, 0.15)
turn(41.33, 41.75, -116.6, 'back')
dart(41.50, 0.0, 0.55)
expr(41.75, 'shock', 0.17, e='o5')
C['sq'].to(41.75, 41.83, -0.22, 'o3').k(42.00, 0.25, 'o5').k(42.25, 0.0, 'back')
arms(41.75, 41.92, 130, 15, e='o5')
C['emanata'].to(41.75, 41.83, 1.0, 'o5').to(42.17, 42.42, 0.0, 'i2')
C['tipglow'].to(41.75, 41.83, 1.0, 'o5').to(42.33, 42.83, 0.35, 'io')
C['perk'].to(41.75, 41.92, 1.0, 'o5')
expr(42.25, 'wonder', 0.30)
arms(42.25, 42.50, 35, 25)
expr(42.83, 'joy', 0.30)
arms(42.83, 43.17, 14, 8)
# notices Sol: small double-take, grin, Sol blinks back
dart(43.50, -0.65, -0.45)
C['yaw'].to(43.67, 43.83, -102.0, 'o5')
C['sq'].to(43.67, 43.75, -0.15, 'o3').k(43.92, 0.12, 'o5').k(44.08, 0.0, 'back')
expr(43.67, 'curious', 0.17, pup=0.85, mopen=0.2)
dart(44.00, 0.0, -0.45)
expr(44.17, 'joy', 0.25, mopen=0.0, msmile=1.0, mw=1.15)
C['snup'].to(44.58, 44.92, 0.60, 'io')
C['snstl'].to(44.58, 44.92, 8.0, 'io')
C['snstr'].to(44.58, 44.92, -12.0, 'io')
C['sneyex'].to(44.58, 44.75, 0.55, 'o3')
C['sneyey'].to(44.58, 44.75, 0.20, 'o3')
C['snblink'].to(44.83, 44.92, 1.0, 'i2').k(45.00, 1.0, 'lin').k(45.17, 0.0, 'o2')

# ---- SHOT I (46.0 - 55.0) together: hop beside Sol, glances, pull back ----
cam(46.0, 48.25, (2.50, 1.30, -5.50), (2.35, 1.28, -5.50), (1.85, 0.82, 0.50), (1.90, 0.82, 0.50), 50, key=(0.80, 0.12, 0.59))
for _n, _v in zip(('camx', 'camy', 'camz', 'lookx', 'looky', 'lookz', 'fov'),
                  (0.85, 1.12, -4.15, 1.95, 0.88, 0.65, 48.0)):
    C[_n].k(50.5, _v, 'io')
for _n, _v in zip(('camx', 'camy', 'camz', 'lookx', 'looky', 'lookz', 'fov'),
                  (-2.00, 0.62, -3.15, 2.15, 0.98, 0.65, 46.0)):
    C[_n].k(55.0, _v, 'io')
turn(46.00, 46.17, heading(1.05 - S['x'], 0.25 - S['z']), 'io', with_blink=False)
hop(46.25, 1.05, 0.25, 0.45, 0.42, settle=False, lean=12)
turn(46.75, 46.83, heading(3.05 - S['x'], 0.55 - S['z']), 'io', with_blink=False)
hop(46.92, 3.05, 0.55, 0.48, 0.42, settle=True, lean=12)
dart(47.00, -0.85, -0.10)                                   # keep eye visible toward camera during hop
dart(47.42, -0.90, 0.20)
turn(47.42, 47.92, 75.0, 'io')                              # turn front-ways (no overshoot) to face Sol and flower
dart(47.83, 0.0, 0.55)
C['sq'].to(47.92, 48.25, -0.14, 'io')
arms(47.92, 48.25, 18, 12)
expr(47.92, 'content', 0.35, lid=0.12, lowlid=0.15, mopen=0.15)
C['snup'].to(48.58, 48.92, 1.0, 'io')
C['snstl'].to(48.58, 48.92, -10.0, 'io')
C['snstr'].to(48.58, 48.92, -8.0, 'io')
C['sneyex'].to(48.58, 48.75, -0.15, 'o3')
C['sneyey'].to(48.58, 48.75, 0.85, 'o3')
# Bloop glances at Sol, Sol glances at Bloop, both look back up
dart(49.50, 0.65, -0.40)
C['yaw'].to(49.50, 49.75, 84.0, 'io')
C['leans'].to(49.50, 49.75, -6.0, 'io')
C['leanf'].to(49.50, 49.75, 4.0, 'io')
expr(49.50, 'joy', 0.25, mopen=0.0, lid=0.10)
C['snup'].to(49.67, 50.00, 0.65, 'io')
C['snstl'].to(49.67, 50.00, 10.0, 'io')
C['snstr'].to(49.67, 50.00, -10.0, 'io')
C['sneyex'].to(49.67, 49.83, 0.65, 'o3')
C['sneyey'].to(49.67, 49.83, 0.05, 'o3')
C['snblink'].to(49.92, 50.00, 1.0, 'i2').k(50.08, 1.0, 'lin').k(50.25, 0.0, 'o2')
dart(50.50, 0.0, 0.55)
C['yaw'].to(50.50, 50.83, 99.0, 'io')
C['leans'].to(50.50, 50.83, 0.0, 'io')
C['leanf'].to(50.50, 50.83, 0.0, 'io')
C['snup'].to(50.50, 50.92, 1.0, 'io')
C['snstl'].to(50.50, 50.92, -10.0, 'io')
C['snstr'].to(50.50, 50.92, -8.0, 'io')
C['sneyex'].to(50.50, 50.75, -0.15, 'o3')
C['sneyey'].to(50.50, 50.75, 0.85, 'o3')

# ---- SHOT J (55.0 - 60.0) title: hold vista, "Not Yet" fades in, to black --
cam(55.0, 60.0, (-2.00, 0.62, -3.15), (-2.00, 0.62, -3.15), (2.15, 0.98, 0.65), (2.15, 0.98, 0.65), 46, key=(0.80, 0.12, 0.59))
C['fade'].to(55.50, 56.50, 0.6, 'io')
expr(56.00, 'content', 0.50, e='io')
C['sq'].to(56.17, 56.67, -0.10, 'io').to(56.67, 57.33, -0.15, 'io')
C['fade'].to(58.67, 60.00, 1.0, 'io')

# ============================================================== EVALUATE ====
SHOT_STARTS = [s[0] for s in SHOTS]


def shot_at(t):
    i = 0
    for k, s in enumerate(SHOT_STARTS):
        if t >= s - 1e-9:
            i = k
    return i


def spring(drive, freq, zeta, dt=1 / FPS, sub=8):
    w = 2 * math.pi * freq
    x = v = 0.0
    out = []
    for a in drive:
        for _ in range(sub):
            acc = a - w * w * x - 2 * zeta * w * v
            v += acc * dt / sub
            x += v * dt / sub
        out.append(x)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    names = list(DEFAULTS)
    raw = [{n: C[n].at(f / FPS) for n in names} for f in range(NF)]

    # Sol's path: pure function of time, constant speed ~0.14 u/s to t=35
    for f, r in enumerate(raw):
        r['snx'], r['snz'], r['snyaw'], r['snph'] = sol_path(f / FPS)

    # breathing: a slow moving hold so a still Bloop never goes dead
    for f, r in enumerate(raw):
        r['sq'] += r['breath'] * math.sin(2 * math.pi * f / FPS / 2.3)

    # springs: antenna + arm flop react to body acceleration (overlapping action)
    R = 0.62

    def top_y(r):
        return r['by'] + 2 * R * (1 + r['sq'])

    ax, ay, az = [], [], []
    for f in range(NF):
        a, b, c = raw[max(f - 1, 0)], raw[f], raw[min(f + 1, NF - 1)]
        if shot_at(f / FPS) != shot_at(max(f - 1, 0) / FPS) or shot_at(f / FPS) != shot_at(min(f + 1, NF - 1) / FPS):
            pass  # body motion is continuous across cuts, keep integrating
        acc = [(c[k] - 2 * b[k] + a[k]) * FPS * FPS for k in ('bx', 'bz')]
        acc_y = (top_y(c) - 2 * top_y(b) + top_y(a)) * FPS * FPS
        yaw = math.radians(b['yaw'])
        # world -> local (inverse of rotate y*yaw, POV convention)
        lx = acc[0] * math.cos(yaw) - acc[1] * math.sin(yaw)
        lz = acc[0] * math.sin(yaw) + acc[1] * math.cos(yaw)
        ax.append(-lx)
        ay.append(-acc_y)
        az.append(-lz)
    sx = spring(ax, 3.2, 0.22)
    sy = spring(ay, 3.6, 0.25)
    sz = spring(az, 3.2, 0.22)
    flop = spring([-v for v in ay], 2.6, 0.3)

    def clamp(v, a, b):
        return max(a, min(b, v))

    post = []
    for f in range(NF):
        # characters on twos: sample the pose from the even frame
        fc = f - (f % 2)
        r = dict(raw[fc])
        r['antx'] = clamp(sx[fc] * 0.010, -0.28, 0.28)
        r['anty'] = clamp(sy[fc] * 0.008, -0.25, 0.20)
        r['antz'] = clamp(sz[fc] * 0.010, -0.28, 0.28)
        fl = clamp(flop[fc] * 0.9, -35, 60)
        r['armlr'] += fl
        r['armrr'] += fl * (1 - r['pinr'])
        # camera + post + timelapse environment on ones
        for n in ('camx', 'camy', 'camz', 'lookx', 'looky', 'lookz', 'fov',
                  'mood', 'fade', 'keyx', 'keyy', 'keyz', 'cloudx'):
            r[n] = raw[f][n]
        t = f / FPS
        shot = shot_at(t)
        r['time'] = t
        r['ctime'] = fc / FPS
        r['shot'] = shot + 1
        r['frame'] = f + 1
        # DOF focus distance from shot's focus target
        face = (r['bx'], r['by'] + 0.75, r['bz'])
        snail_eyes = snail_eyes_world(r)
        target = SHOTS[shot][4]
        if target == 'bloop':
            focus_pt = face
        elif target == 'snail':
            focus_pt = snail_eyes
        elif target == 'both':
            focus_pt = tuple((a + b) * 0.5 for a, b in zip(face, snail_eyes))
        else:
            raise ValueError(target)
        focus = math.dist((r['camx'], r['camy'], r['camz']), focus_pt)
        post.append(dict(frame=f + 1, shot=shot + 1, focus=focus,
                         aper=SHOTS[shot][3], fade=r['fade'], mood=r['mood']))
        with open(os.path.join(OUT, f'f{f + 1:04d}.inc'), 'w') as fh:
            for k in sorted(r):
                fh.write(f'#declare A_{k.upper()} = {r[k]:.6f};\n')
    with open(os.path.join(OUT, 'post.json'), 'w') as fh:
        json.dump(dict(fps=FPS, shots=SHOTS, frames=post), fh)
    print(f'wrote {NF} frames of animation data to {OUT}')


if __name__ == '__main__':
    main()
