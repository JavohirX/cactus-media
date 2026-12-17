# The Trip-Trap animation code

## Channels: `trip_trap/src/kit.py`

```python
chan(keys, f, default=0.0)   # keys: [(frame, value[, ease]), ...] sorted; value may be a tuple
osc(f, period, amp=1.0, phase=0.0)   # sine
pulse(f, start, length)
```

- **The ease belongs to the segment that ENDS at the key.**

  | Kind | Curve | Behaviour |
  |---|---|---|
  | `"io"` (default) | smoothstep | starts and ends at zero speed: a full stop at **both** keys |
  | `"o"` | 1-(1-u)³ | leaves fast, lands soft |
  | `"i"` | u³ | leaves soft, arrives fast |
  | `"lin"` | linear | constant speed |
  | `"step"` | step | holds the previous value until this key |

- **What's wrong with that.** Eases are per segment, so speed is never carried through a key. With `io` every key is a dead stop. With `o` followed by another `o`, speed jumps at the key.
- **So today:**
  - Use `io` only at real extremes and holds.
  - For breakdowns that should flow, use `lin` into the breakdown and `o` out of it. Check the velocity plot for jumps.
- **Planned upgrades.** These aren't built yet: check `kit.py` before using any of them.
  - a `"flow"` kind: a Catmull-Rom/Hermite curve with continuous speed through keys
  - `"back"` and `"elastic"` kinds: Penner's overshoot and settle
  - a clamp option so smooth curves don't push contacts through the floor
  - a moving-hold helper

  After any change to `kit.py`, old shots must produce identical values when they don't use the new kinds. Verify by comparing `state_at` output for every frame of the film.

## Dope sheet: `trip_trap/src/blocking.py`

- **Shot functions.** `s_<ID>(u)` returns the state for shot-local frame `u`.
  - Goats are built with `goat(**kw)`. Channels: `vis pos yaw head_pitch head_yaw walk stride lift fore_l fore_r tremble chew blink fat body_pitch`.
  - `lineup(u, ...)` gives the three goats in a row with `idle()` motion.
  - `walk(keys, u, scale)` returns x, gait phase and stride. `on_deck(x, sag=...)` puts a goat on the bridge.
- **The troll.** The Bog Gourmand: `gourmand.solve(pose)` turns a pose into part matrices. Its puppet API keeps `TrollPuppet`'s interface.
- **Shared file.** In `blocking.py` the cameras belong to the Storyboard Artist and the `SFX` / `AMB` / `STEP` tables belong to Sound. Edit only the acting lines.

## Twos

`film_bl.py --step 2` renders every second frame and holds it. Every channel is therefore sampled on the same even frames.
- Don't add per-channel stepping: mixing ones and twos makes a puppet jitter.
- If a moment truly needs ones, ask the Director. It's a bible-level choice (Selick doesn't insist on ones; Waring kept mostly twos).

## Checks you can run (light, allowed)

- `python -I trip_trap/src/check_troll.py`: a CPU collision check of every troll frame against the deck, rails, posts, den, tub, stump and horn. Run it after any change to blocking.
- Import `blocking` in plain Python and sample `state_at(f)` to build the plots and checks in `checks.md`. No Blender is needed.
  - `python -I` drops the script's own folder from `sys.path`. Start your check scripts with `sys.path.insert(0, "<repo>/trip_trap/src")`, as `check_troll.py` does.
  - Keep check scripts in `production/anim/`, not in `src/`.
