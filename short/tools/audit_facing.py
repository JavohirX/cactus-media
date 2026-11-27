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
for t in (1.0, 6.6, 7.2, 9.5, 10.4, 12.0, 12.75, 18.6, 21.9, 22.6, 24.3):
    print(t, 'yaw', round(C['yaw'].at(t), 1), 'eyex', round(C['eyex'].at(t), 2),
          'arms L', round(C['armlr'].at(t), 1), round(C['armlf'].at(t), 1),
          'R', round(C['armrr'].at(t), 1), round(C['armrf'].at(t), 1))
