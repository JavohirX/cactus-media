#!/usr/bin/env python3
"""THE SEED - animation dope sheet (30 s, 24 fps, 720 frames).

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
NF = 720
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
        face=True, cheat=0.0, energy=1.0, swing=True):
    """A hop with anticipation, stretch, squash and settle. The body turns into the
    direction of travel during the anticipation (eyes first), arms swing back on the
    crouch / up on take-off / trail on the way down, feet tuck in the air."""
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
        a0 = max(ta, max(C[n].keys[-1][0] for n in ('armlr', 'armlf', 'armrr', 'armrf')))
        if a0 < t0 - STEP:
            rl, fl_, rr, fr = (C[n].last for n in ('armlr', 'armlf', 'armrr', 'armrf'))

            def lerp(a, b):
                return a + (b - a) * energy
            arms(a0, t0 - STEP, lerp(rl, 4), lerp(fl_, -32), lerp(rr, 4), lerp(fr, -32), e='o3')
            arms(t0 - STEP, t0 + dur * 0.3, lerp(rl, 52), lerp(fl_, 26), lerp(rr, 52), lerp(fr, 26), e='o3')
            arms(t0 + dur * 0.3, t0 + dur, lerp(rl, 72), lerp(fl_, 4), lerp(rr, 72), lerp(fr, 4), e='io')
            if settle:
                arms(t0 + dur, t0 + dur + 3 * STEP, rl, fl_, rr, fr, e='back')
            else:
                arms(t0 + dur, t0 + dur + STEP, lerp(rl, 24), lerp(fl_, 10), lerp(rr, 24), lerp(fr, 10), e='o3')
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


SHOTS = [  # start, end, name, aperture (px of background blur at 1080p)
    (0.0, 4.5, 'wide_arrive', 0.0),
    (4.5, 8.5, 'notice', 2.5),
    (8.5, 11.5, 'closeup_seed', 6.0),
    (11.5, 17.5, 'plant_and_wait', 2.5),
    (17.5, 22.0, 'sprout_take', 2.0),
    (22.0, 26.0, 'bloom_lift', 3.0),
    (26.0, 30.0, 'sunset_vista', 0.0),
]

# ================================================================ TIMELINE ==
# ---- SHOT 1 (0 - 4.5) wide: Bloop hops in along the path ------------------
cam(0.0, 4.5, (-3.8, 2.3, -12.5), (-2.9, 1.9, -10.8), (-3.0, 1.0, 1.5), (-1.6, 0.95, 1.5), 50)
hop(0.42, -6.5, -0.65, 0.85, 0.5, settle=False, cheat=14)
hop(1.25, -4.4, -0.15, 0.85, 0.5, settle=False, cheat=14)
hop(2.08, -2.5, 0.22, 0.80, 0.5, settle=False, cheat=14)
t = hop(2.92, -0.8, 0.40, 0.50, 0.42, land_sq=0.32, cheat=14)       # last, smaller hop
expr(2.5, 'neutral')
dart(3.58, -0.6, 0.15)                                    # look around ...
turn(3.67, 4.0, -28)                                      # eyes lead, body follows
dart(4.08, 0.7, 0.0)
C['perk'].to(3.4, 3.6, 0.0)

# ---- SHOT 2 (4.5 - 8.5) medium: the glint ---------------------------------
cam(4.5, 8.5, (3.0, 1.2, -4.75), (2.75, 1.12, -4.4), (-0.2, 0.62, 0.55), (0.25, 0.58, 0.6), 44, key=(0.45, 0.66, -0.6))
C['glint'].to(4.6, 4.85, 1.0, 'o3')
dart(4.92, 1.0, -0.35)                                    # eyes snap to it first
C['perk'].to(4.95, 5.12, 1.0, 'back')                     # antenna perks (overlap)
expr(5.0, 'curious', 0.33)
turn(5.08, 5.42, -88)                                     # body turns after the eyes
dart(5.17, 0.12, -0.45)
C['leanf'].to(5.5, 5.92, 13, 'io')                        # peer
C['leans'].to(5.75, 6.08, 9, 'back')                      # curious head tilt
C['leans'].to(6.17, 6.33, 0, 'io')
C['perk'].to(6.0, 6.2, 0.6)
hop(6.45, (SPOT[0] - 0.8) / 2, (SPOT[1] + 0.4) / 2, 0.42, 0.42, settle=False, lean=12)
hop(7.05, SPOT[0], SPOT[1], 0.38, 0.42, land_sq=0.24, lean=12)
dart(7.5, 0.55, -0.9)                                     # eyes on the seed...
turn(7.58, 7.92, PLANT_YAW, 'io', with_blink=False)       # ...body squares up to it
dart(7.75, 0.85, -0.85)                                   # eyes stay locked on it
C['leanf'].to(7.92, 8.33, 10, 'io')                       # leans in to look (gently)
C['leans'].to(7.92, 8.33, -6, 'io')                       # head tilt toward it
expr(7.92, 'wonder', 0.33)

# ---- SHOT 3 (8.5 - 11.5) close-up: picking up the seed --------------------
cam(8.5, 11.5, (3.04, 0.82, -2.43), (2.9, 0.84, -2.25), (0.95, 0.45, 0.85), (0.95, 0.55, 0.85), 41, key=(0.75, 0.55, -0.4))
C['pup'].to(8.6, 8.85, 1.45, 'back')
C['blush'].to(8.75, 9.0, 0.95)
expr(9.0, 'joy', 0.3, pup=1.45)
P = REACH
C['pinr'].to(9.08, 9.17, 1.0, 'lin')                     # right hand works: no flop
C['leanf'].to(9.17, 9.5, P['leanf'], 'io')                # squat + tilt, one hand down
C['leans'].to(9.17, 9.5, P['leans'], 'io')
C['sq'].to(9.17, 9.5, P['sq'], 'io')
arms(9.17, 9.5, P['lr'], P['lf'], P['rr'], P['rf'], e='io')
dart(9.17, 0.9, -0.95)
C['seed'].k(9.58, 0, 'lin').k(9.67, 1, 'step')            # in hand
C['glint'].to(9.58, 9.75, 0.4)
C['leanf'].to(9.75, 10.17, -4, 'back')                    # stand, lift it up beside the face
C['leans'].to(9.75, 10.17, 4, 'back')
C['sq'].to(9.75, 10.17, 0.07, 'back')
arms(9.75, 10.17, 20, 10, CARRY[0], CARRY[1])
dart(9.83, 0.9, -0.45)                                    # eyes ride up with the seed
C['sq'].to(10.42, 10.58, -0.05, 'io')                     # happy little bounce
C['sq'].to(10.58, 10.75, 0.04, 'o3')
C['sq'].to(10.75, 10.92, 0.0, 'io')
expr(10.92, 'determined', 0.25)
dart(10.95, -0.75, -0.35)                                 # where shall it go? ... there?
C['leans'].to(10.92, 11.25, 0, 'io')
C['leanf'].to(10.92, 11.25, 4)
dart(11.25, 0.9, -0.9)                                    # ... HERE.

# ---- SHOT 4 (11.5 - 17.5) side: planting, waiting, giving up --------------
cam(11.5, 17.5, (5.42, 1.2, -1.85), (5.1, 1.12, -1.65), (0.95, 0.55, 0.85), (0.9, 0.55, 0.85), 44, key=(0.2, 0.62, -0.75))
C['leanf'].to(11.58, 12.0, P['leanf'], 'io')              # same squat + one-hand reach
C['leans'].to(11.58, 12.0, P['leans'], 'io')
C['sq'].to(11.58, 12.0, P['sq'], 'io')
arms(11.58, 12.0, P['lr'], P['lf'], P['rr'], P['rf'], e='io')
expr(11.67, 'determined', 0.2, msmile=0.1, mw=0.6)        # concentrating
C['sq'].to(12.08, 12.25, P['sq'] - 0.05, 'i2')            # press it in
C['seed'].k(12.17, 1, 'lin').k(12.25, 2, 'step')          # into the ground
C['mound'].to(12.17, 12.5, 1.0, 'back')
C['glint'].to(12.17, 12.33, 0.0)
C['sq'].to(12.25, 12.42, P['sq'], 'o3')
for tp in (12.58, 13.0):                                  # pat, pat (on top of the mound)
    arms(tp, tp + 0.12, P['lr'], P['lf'], PAT_UP[0], PAT_UP[1], e='o3')
    arms(tp + 0.12, tp + 0.25, P['lr'], P['lf'], PAT_DOWN[0], PAT_DOWN[1], e='i2')
    C['sq'].to(tp + 0.12, tp + 0.25, P['sq'] - 0.04, 'i2')
    C['sq'].to(tp + 0.25, tp + 0.33, P['sq'], 'o2')
expr(13.17, 'joy', 0.25, mopen=0.0)                       # satisfied
C['leanf'].to(13.42, 13.75, 0, 'back')                    # stand up
C['leans'].to(13.42, 13.75, 0, 'back')
C['sq'].to(13.42, 13.75, 0.0, 'back')
arms(13.42, 13.75, 14, 8)
C['pinr'].to(13.42, 13.67, 0.0, 'io')
_f = (-math.sin(math.radians(PLANT_YAW)), -math.cos(math.radians(PLANT_YAW)))
BACK = (SPOT[0] - 0.42 * _f[0], SPOT[1] - 0.42 * _f[1])
hop(13.92, BACK[0], BACK[1], 0.22, 0.33, lean=-6, face=False, energy=0.4)   # hop back to admire it
expr(14.42, 'proud', 0.3)
arms(14.5, 14.83, 62, -25)                                 # hands on hips
C['leanf'].to(14.67, 14.83, 9, 'o3')                      # proud nod
C['leanf'].to(14.83, 15.08, 0, 'back')
# ... and wait (moving hold)
dart(15.0, 0.55, -0.55)
expr(15.25, 'bored', 0.5, e='io')
arms(15.25, 15.58, 14, 8)
for tp in (15.42, 15.75, 16.08):                          # tap, tap, tap
    C['footr'].to(tp, tp + 0.08, 1.0, 'o3')
    C['footr'].to(tp + 0.08, tp + 0.25, 0.0, 'i2')
dart(16.33, 0.45, 0.05)                                   # eyes to camera first...
turn(16.5, 16.83, -58, 'io')                              # ...then the body (into the lens)
dart(16.58, 0.0, 0.05)
expr(16.42, 'bored', 0.2, lid=0.55)
# deadpan hold 16.83 - 17.08
C['sq'].to(17.08, 17.33, 0.09, 'io')                      # inhale
expr(17.08, 'sad', 0.4, e='io')
C['sq'].to(17.33, 17.75, -0.2, 'o3')                      # big sigh: deflate
arms(17.33, 17.75, 4, 6, e='io')
C['perk'].to(17.33, 17.75, -0.8, 'io')                    # antenna droops

# ---- SHOT 5 (17.5 - 22.0) wide: walking away... POP -----------------------
cam(17.5, 22.0, (-3.7, 1.15, -6.5), (-3.35, 1.08, -6.05), (-0.55, 0.85, 0.2), (-0.35, 0.9, 0.2), 50)
turn(17.83, 18.17, 52)                                    # turns to leave
dart(17.92, -0.15, -0.6)                                  # eyes drop: sad walk
C['sq'].to(17.83, 18.0, 0.0)
hop(18.25, -0.55, -0.1, 0.22, 0.38, settle=False, lean=4, land_sq=0.18, energy=0.25)
hop(18.92, -1.35, -0.55, 0.22, 0.38, settle=False, lean=4, land_sq=0.18, energy=0.25)
C['leanf'].to(19.42, 19.67, 0, 'back')
C['bulge'].to(18.67, 19.17, 1.0, 'i2')                    # the mound swells (anticipation)
C['bulge'].to(19.17, 19.33, 0.0, 'o5')
C['plant'].to(19.17, 19.67, 1.15, 'back')                 # POP!
C['bud'].to(19.25, 19.75, 1.0, 'back')
C['leaf'].to(19.42, 19.92, 1.0, 'back')
C['perk'].to(19.25, 19.42, 1.0, 'o5')                     # antenna hears it first
C['sq'].to(19.42, 19.5, 0.03, 'lin')                      # freeze
dart(19.58, 1.0, 0.0)
turn(19.67, 19.92, -35, 'back', with_blink=False)         # casual glance back...
expr(19.67, 'neutral', 0.2)
turn(20.17, 20.42, 40, 'io')                              # ...and away again
dart(20.17, -0.2, 0.0)
expr(20.5, 'shock', 0.17, mopen=0.15, pup=0.75)           # wait. WHAT.
blink(20.58, 0)
# the double take: snap turn with a smear, squash, then a huge stretch
C['yaw'].to(20.75, 20.92, -5, 'o5')
C['smear'].to(20.75, 20.83, 1.0, 'lin').k(20.92, 0.0, 'lin')
dart(20.75, 1.0, 0.2)
C['sq'].to(20.83, 20.92, -0.3, 'o3')
C['sq'].to(20.92, 21.08, 0.42, 'o5')
expr(20.92, 'shock', 0.12, e='o5')
arms(20.92, 21.08, 150, 10, e='o5')
C['emanata'].to(20.92, 21.0, 1.0, 'o5')
C['tipglow'].to(20.92, 21.0, 1.0, 'o5')
C['sq'].to(21.08, 21.42, 0.12, 'back')
C['emanata'].to(21.33, 21.58, 0.0, 'i2')
C['tipglow'].to(21.4, 21.8, 0.25)
arms(21.42, 21.58, 14, 8)
expr(21.42, 'wonder', 0.25)
hop(21.75, -0.55, -0.15, 0.45, 0.4, settle=False, lean=14)  # rush back

# ---- SHOT 6 (22.0 - 26.0) low angle: the flower opens, the lift ----------
cam(22.0, 24.83, (3.9, 0.5, -2.95), (3.7, 0.52, -2.75), (0.95, 1.0, 0.55), (1.0, 1.1, 0.55), 46, key=(0.55, 0.6, -0.58))
hop(22.42, 0.55, 0.35, 0.4, 0.4, lean=14)
turn(22.83, 23.08, -95)
dart(22.83, 0.45, 0.6)
C['popen'].to(23.08, 23.75, 1.0, 'back')
C['glow'].to(23.17, 23.42, 1.0, 'o3')
C['glow'].to(23.42, 24.0, 0.55, 'io')
expr(23.17, 'wonder', 0.2, lid=0.32)                      # squint at the light
expr(23.67, 'joy', 0.3)
C['tipglow'].to(23.5, 23.8, 0.8)
C['leaf'].to(23.5, 23.83, 1.25, 'back')
seat_y = 1.15 + seat(1.15)
hop(24.17, SEED[0], SEED[2], 0.6, 0.45, y1=seat_y, lean=12)  # jump into the flower
C['ride'].k(24.62, 0, 'lin').k(24.67, 1, 'step')
C['plant'].to(25.0, 25.75, 6.5, 'i3')                     # WHOOSH
C['sq'].to(25.0, 25.25, -0.24, 'o3')                      # g-force
C['sq'].to(25.67, 25.83, 0.15, 'o5')
C['sq'].to(25.83, 26.0, 0.0, 'back')
arms(25.0, 25.25, 120, 20, e='o5')
expr(25.0, 'shock', 0.17, mopen=0.6, pup=1.2, msmile=0.6)
dart(25.0, 0.0, -0.8)
C['glow'].to(25.0, 25.5, 0.25)

# ---- SHOT 7 (26.0 - 30.0) sunset vista ------------------------------------
cam(26.0, 30.0, (-3.2, 5.75, -5.1), (-4.0, 6.05, -6.3), (1.92, 7.11, 0.9), (1.85, 7.2, 0.85), 44, key=(0.80, 0.12, 0.59))
C['mood'].k(25.99, 0, 'lin').k(26.0, 1, 'step')
C['yaw'].to(26.0, 26.08, -112, 'lin')
C['glow'].to(26.0, 26.08, 0.0, 'lin')
arms(26.0, 26.08, 30, 25, e='lin')
expr(26.0, 'joy', 0.08, e='lin', mopen=0.25)
dart(26.0, 0.3, 0.25)
C['sq'].to(26.0, 26.08, -0.04, 'lin')
C['perk'].to(26.0, 26.08, 0.2, 'lin')
C['tipglow'].to(26.0, 26.08, 0.5, 'lin')
turn(27.33, 27.92, 15, 'io')
dart(27.25, -0.2, 0.0)
expr(27.92, 'content', 0.5, e='io')                       # eyes close: ^ ^
C['sq'].to(28.0, 28.33, 0.05, 'io')                       # contented sigh
C['sq'].to(28.33, 28.92, -0.06, 'io')
C['fade'].to(28.5, 29.0, 0.6, 'io')                       # title over the image
C['fade'].to(29.42, 30.0, 1.0, 'io')                      # then to black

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

    # Bloop rides the flower once he lands in it
    for f, r in enumerate(raw):
        if r['ride'] > 0.5:
            r['bx'], r['bz'] = SEED[0], SEED[2]
            r['by'] = r['plant'] + seat(r['plant'])

    # breathing: a slow moving hold so a still Bloop never goes dead
    for f, r in enumerate(raw):
        r['sq'] += 0.014 * math.sin(2 * math.pi * f / FPS / 2.3)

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
        # camera + post on ones
        for n in ('camx', 'camy', 'camz', 'lookx', 'looky', 'lookz', 'fov', 'mood', 'fade'):
            r[n] = raw[f][n]
        t = f / FPS
        shot = shot_at(t)
        # shot 6: the camera cranes up after Bloop (follow with a little lag)
        if shot == 5 and t >= 24.83:
            lag = raw[max(f - 2, 0)]
            w = ease('io', min(1, (t - 24.83) / 0.5))
            r['camy'] = 0.52 + (lag['by'] - seat_y) * 0.18
            # aim drifts from the stalk to Bloop's body, then follows him up
            r['looky'] = (1 - w) * (1.1 + lag['by'] - seat_y) + w * (lag['by'] + 0.5)
            r['lookx'] = 0.95 + 0.5 * min(1, (t - 24.83) / 0.6)
            r['lookz'] = 0.55 + 0.25 * min(1, (t - 24.83) / 0.6)
        r['time'] = t
        r['ctime'] = fc / FPS
        r['shot'] = shot + 1
        r['frame'] = f + 1
        # focus on Bloop's face for the depth-of-field pass
        face = (r['bx'], r['by'] + 0.75, r['bz'])
        focus = math.dist((r['camx'], r['camy'], r['camz']), face)
        post.append(dict(frame=f + 1, shot=shot + 1, focus=focus,
                         aper=SHOTS[shot][3], fade=r['fade']))
        with open(os.path.join(OUT, f'f{f + 1:04d}.inc'), 'w') as fh:
            for k in sorted(r):
                fh.write(f'#declare A_{k.upper()} = {r[k]:.6f};\n')
    with open(os.path.join(OUT, 'post.json'), 'w') as fh:
        json.dump(dict(fps=FPS, shots=SHOTS, frames=post), fh)
    print(f'wrote {NF} frames of animation data to {OUT}')


if __name__ == '__main__':
    main()
