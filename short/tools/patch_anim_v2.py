"""One-off patch: anim.py v1 -> v2 (hops face their direction, one-hand pick-up/plant)."""
import os

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'anim.py')
s = open(p, encoding='utf-8').read()


def rep(a, b):
    global s
    assert s.count(a) == 1, ('NOT FOUND/UNIQUE', a[:80])
    s = s.replace(a, b)


# ---------------------------------------------------------------- defaults
rep("bx=-8.6, by=0.0, bz=-1.2, yaw=-62.0,", "bx=-8.6, by=0.0, bz=-1.2, yaw=-90.0,")

# ---------------------------------------------------------------- rig replica + new hop
rep('''def hop(t0, x1, z1, h, dur=0.5, y1=0.0, settle=True, lean=9.0, land_sq=0.28):
    x0, z0, y0 = S['x'], S['z'], S['y']
    ta = t0 - 2 * STEP
    sq = C['sq']''', '''# ---- rig replica: mirrors film.pov (Arm / HandPos and the Bloop transforms) so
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
REACH = dict(sq=-0.15, leanf=12.0, leans=-8.0, lr=35.0, lf=15.0, rr=-5.0, rf=65.0)
PAT_DOWN = (40.0, 110.0)          # right arm (raise, fwd): hand on top of the mound
PAT_UP = (15.0, 130.0)
CARRY = (25.0, 85.0)              # right hand up beside the face, seed on top
PLANT_YAW = -60.0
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
    sq = C['sq']''')

# ---------------------------------------------------------------- S1: cheat toward camera
for a in ("hop(0.42, -6.5, -0.65, 0.85, 0.5, settle=False",
          "hop(1.25, -4.4, -0.15, 0.85, 0.5, settle=False",
          "hop(2.08, -2.5, 0.22, 0.80, 0.5, settle=False",
          "hop(2.92, -0.8, 0.40, 0.50, 0.42, land_sq=0.32"):
    rep(a + ")", a + ", cheat=14)")

# ---------------------------------------------------------------- S2: face the glint, hop to SPOT
rep("turn(5.08, 5.42, -62)", "turn(5.08, 5.42, -88)")
rep("dart(5.17, 0.25, -0.4)", "dart(5.17, 0.12, -0.45)")
rep("""hop(6.45, 0.0, 0.52, 0.42, 0.42, settle=False, lean=12)
hop(7.05, 0.75, 0.6, 0.38, 0.42, land_sq=0.24, lean=12)
C['leanf'].to(7.92, 8.33, 22, 'io')                       # leans down to look
dart(7.67, 0.15, -0.9)
expr(7.92, 'wonder', 0.33)""",
"""hop(6.45, (SPOT[0] - 0.8) / 2, (SPOT[1] + 0.4) / 2, 0.42, 0.42, settle=False, lean=12)
hop(7.05, SPOT[0], SPOT[1], 0.38, 0.42, land_sq=0.24, lean=12)
dart(7.5, 0.55, -0.9)                                     # eyes on the seed...
turn(7.58, 7.92, PLANT_YAW, 'io', with_blink=False)       # ...body squares up to it
dart(7.75, 0.85, -0.85)                                   # eyes stay locked on it
C['leanf'].to(7.92, 8.33, 10, 'io')                       # leans in to look (gently)
C['leans'].to(7.92, 8.33, -6, 'io')                       # head tilt toward it
expr(7.92, 'wonder', 0.33)""")

# ---------------------------------------------------------------- S3: one-hand pick-up, carry by the face
rep("""C['leanf'].to(9.17, 9.5, 30, 'io')                        # reach
C['sq'].to(9.17, 9.5, -0.10, 'io')
arms(9.17, 9.5, 18, 68)
C['seed'].k(9.58, 0, 'lin').k(9.67, 1, 'step')            # in hand
C['glint'].to(9.58, 9.75, 0.4)
C['leanf'].to(9.75, 10.17, -6, 'back')                    # lift it up to the face
C['sq'].to(9.75, 10.17, 0.07, 'back')
arms(9.75, 10.17, 6, 48)""",
"""P = REACH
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
arms(9.75, 10.17, 20, 10, CARRY[0], CARRY[1])""")
rep("dart(9.83, 0.0, -0.55)                                    # admire it",
    "dart(9.83, 0.9, -0.45)                                    # eyes ride up with the seed")
rep("""dart(11.0, 0.6, -0.6)                                     # where shall it go?
C['leanf'].to(10.92, 11.25, 4)""",
"""dart(10.95, -0.75, -0.35)                                 # where shall it go? ... there?
C['leans'].to(10.92, 11.25, 0, 'io')
C['leanf'].to(10.92, 11.25, 4)
dart(11.25, 0.9, -0.9)                                    # ... HERE.""")

# ---------------------------------------------------------------- S4: plant with one hand, pat on the mound
rep("""C['leanf'].to(11.58, 12.0, 32, 'io')                      # kneel down
C['sq'].to(11.58, 12.0, -0.16, 'io')
arms(11.58, 12.0, 10, 80)
C['seed'].k(12.17, 1, 'lin').k(12.25, 2, 'step')          # into the ground
C['mound'].to(12.17, 12.5, 1.0, 'back')
C['glint'].to(12.17, 12.33, 0.0)
expr(12.17, 'determined', 0.2)
for tp in (12.58, 13.0):                                  # pat, pat
    arms(tp, tp + 0.08, 10, 60, e='o3')
    arms(tp + 0.08, tp + 0.25, 10, 82, e='i2')
    C['sq'].to(tp + 0.08, tp + 0.25, -0.2, 'i2')
    C['sq'].to(tp + 0.25, tp + 0.33, -0.15, 'o2')
C['leanf'].to(13.42, 13.75, 0, 'back')                    # stand up
C['sq'].to(13.42, 13.75, 0.0, 'back')
arms(13.42, 13.75, 14, 8)
hop(13.92, 0.35, 0.45, 0.22, 0.33, lean=-6)               # little hop backwards""",
"""C['leanf'].to(11.58, 12.0, P['leanf'], 'io')              # same squat + one-hand reach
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
_f = (-math.sin(math.radians(PLANT_YAW)), -math.cos(math.radians(PLANT_YAW)))
BACK = (SPOT[0] - 0.42 * _f[0], SPOT[1] - 0.42 * _f[1])
hop(13.92, BACK[0], BACK[1], 0.22, 0.33, lean=-6, face=False, energy=0.4)   # hop back to admire it""")

# ---------------------------------------------------------------- S5: sad hops (low energy), rush back faces the plant
rep("turn(17.83, 18.17, 62)", "turn(17.83, 18.17, 52)")
rep("hop(18.25, -0.55, -0.1, 0.22, 0.38, settle=False, lean=4, land_sq=0.18)",
    "hop(18.25, -0.55, -0.1, 0.22, 0.38, settle=False, lean=4, land_sq=0.18, energy=0.25)")
rep("hop(18.92, -1.35, -0.55, 0.22, 0.38, settle=False, lean=4, land_sq=0.18)",
    "hop(18.92, -1.35, -0.55, 0.22, 0.38, settle=False, lean=4, land_sq=0.18, energy=0.25)")
rep("arms(21.42, 21.67, 14, 8)", "arms(21.42, 21.58, 14, 8)")

# ---------------------------------------------------------------- S6: keep facing the plant (small camera cheat)
rep("turn(22.83, 23.08, -80)", "turn(22.83, 23.08, -95)")
rep("dart(22.83, 0.6, 0.45)", "dart(22.83, 0.45, 0.6)")

open(p, 'w', encoding='utf-8').write(s)
print('patched anim.py')
