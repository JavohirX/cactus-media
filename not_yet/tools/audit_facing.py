"""Audit: for every frame where Bloop travels, compare body heading with travel direction.
Also prints the key channel values at a few story moments."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import anim  # noqa: E402

C = anim.C
print('SPOT', [round(c, 3) for c in anim.SPOT])
worst = []
for f in range(1, anim.NF):
    t0, t1 = (f - 1) / 24, (f + 1) / 24
    dx = C['bx'].at(t1) - C['bx'].at(t0)
    dz = C['bz'].at(t1) - C['bz'].at(t0)
    sp = math.hypot(dx, dz) * 12
    if sp > 1.0:                                  # moving faster than 1 unit/s
        hd = anim.heading(dx, dz)
        yw = C['yaw'].at(f / 24)
        off = (yw - hd + 180) % 360 - 180
        worst.append((abs(off), round(f / 24, 2), round(yw, 1), round(hd, 1), round(sp, 1)))
worst.sort(reverse=True)
print('largest facing errors while moving (|off|, t, yaw, heading, speed):')
for w in worst[:8]:
    print('  ', w)
for t in (1.5, 6.5, 8.08, 10.75, 11.92, 14.92, 17.42, 19.83, 21.92, 24.67, 29.5, 36.5, 42.0, 44.33, 47.25, 49.83, 55.0):
    snx, snz, snyaw, snph = anim.sol_path(t)
    print(t, 'yaw', round(C['yaw'].at(t), 1), 'eyex', round(C['eyex'].at(t), 2),
          'arms L', round(C['armlr'].at(t), 1), round(C['armlf'].at(t), 1),
          'R', round(C['armrr'].at(t), 1), round(C['armrf'].at(t), 1),
          'sol', round(snx, 2), round(snz, 2), round(snyaw, 1),
          'mood', round(C['mood'].at(t), 2), 'zzz', round(C['zzz'].at(t), 2))
