# Computed camera checks

These checks run in plain Python on `shots.py` (or on the Trip-Trap `state_at(f)` camera dicts). They use no `bpy` and need no render.

Conventions:
- World space has z up.
- A camera is `(C, T)`: its position and its target.
- The view direction is `d = normalize(T - C)`.

## Horizontal field of view

```
hfov = 2 * atan(36 / (2 * lens_mm))   # Blender, sensor_fit HORIZONTAL, sensor_width 36
```

| Lens | 20 mm | 28 | 35 | 40 | 50 | 60 | 100 |
|---|---|---|---|---|---|---|---|
| Horizontal FOV | 84.0° | 65.5° | 54.4° | 48.5° | 39.6° | 33.4° | 20.4° |

## 180°: which side of the action line

The scene's action line runs from `P` to `Q` in xy.

```
side(C) = sign( (Q.x-P.x)*(C.y-P.y) - (Q.y-P.y)*(C.x-P.x) )   # +1 = left of P->Q, -1 = right
```

- Every camera in a scene shares one side, unless the shot logs a crossing method (one of the six).
- For a moving camera, check the first and last key, and every key where `side` flips.

## 30°: consecutive shots of the same subject

```
angle = degrees(acos(dot(d1, d2)))   # view directions of shot k and k+1
```

- If `angle < 30` and the size changes by less than 2 steps (`EWS WS FS MS MCU CU ECU`), flag it as a jump cut.
- If the subject differs between the two shots, the check doesn't apply.

## Thirds and focal point

Project the focal point `F` into normalized frame coordinates `(u, v)` in `[0, 1]`:

```
r = right = normalize(cross(d, z_up)) ; up = cross(r, d)
x = dot(F-C, r) ; y = dot(F-C, up) ; z = dot(F-C, d)
u = 0.5 + (x / z) * (lens / 36)          # horizontal fit
v = 0.5 + (y / z) * (lens / 36) * aspect # aspect = width / height
```

- Distance to the nearest thirds point, (1/3 or 2/3, 1/3 or 2/3): at most 0.08 is OK.
- If `F` is within 0.05 of centre, it passes only when the shot says "centred by intent".
- Within 0.06 of any edge: flag it as cramped.

## Camera height vs the subject's eyes

```
dz = C.z - eye.z     # < 0: up shot (power); > 0: down shot (vulnerability); about 0: level
pitch = degrees(asin(d.z))
```

The shot's `angle` field must agree with the sign of `dz`.

## Lens vs size

- Flag close-ups (CU or ECU) on lenses under 20 mm, unless the intent says paranoid or dream.
- Flag lenses of 100 mm or more, unless it's a POV or a deliberately compressed shot.
- Under a bible that adopts the FMF wide practice, the flags use FOV-matched values instead.

## Report format

Write to `production/boards/review_pass_NN.md`, one line per finding:

```
A3 | 30deg | vs A2: 12deg, size MS->MS | jump-cut risk -> change angle or size
```
