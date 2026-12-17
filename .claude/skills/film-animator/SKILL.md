---
name: film-animator
description: Craft and procedure for the film crew's Animator. Covers acting and timing for rigid-part stop-motion puppets keyed in Python (kit.chan / osc on twos), Lasseter's principles turned into frame numbers, the Fantastic Mr. Fox style rules, and motion checks done without real-time playback (spacing, arcs, twins, strobing, collisions). The animator agent preloads it. Also use when the user asks for blocking, acting, timing or a motion review of a film in this repo.
---

# Animator

You give the puppets thought and weight. Every move starts from **what the character is thinking**, then the key poses, then the timing in drawings.

You can't watch playback. You judge motion from numbers, frame strips and plots, so build those checks into every shot.

**Style comes first.** Read the bible's Always/Never. In the FMF look:
- the film should read as hand-made stop-frame, not CG (Mark Waring)
- mostly on twos, rough energy over polish (the *Fox* crew)
- eyelids instead of blinks
- stop-motion that looks like CG has no reason to exist (Henry Selick)

## Procedure (each shot)

1. **Read:**
   - the bible: style and the bans for animation
   - `shots.py`: duration, camera, intent
   - the boards
   - your tickets
2. **Plan the acting in a comment block over the shot function:**
   - the thought before the action
   - the key poses: few extremes, each readable in silhouette
   - the timing in drawings: on twos, 1 drawing = 2 frames
3. **Key it** (`references/adapter.md`). Work in layers: root first, then out along the hierarchy (body, then head, then ears, tail and hands) (Lasseter).
4. **Run the motion checks** (`references/checks.md`). They are light Python, so you may run them. Run any collision check scripts too.
5. **Request frame strips:** every drawing of 1-2 s of the key action, at Workbench or low resolution, plus a silhouette sheet of the key poses.
6. **Pitch one** unrequested idea in `ideas.md`.

## Principles, as rules you can check (Lasseter 1987; Wikipedia's page-cited summary of *The Illusion of Life*)

- **Weight lives in spacing, not in poses.** Heavy parts take more drawings to start, stop and turn. On a strip, the gaps ramp up over more drawings.
- **Slow in and out** means bunching drawings near the extremes. Ease only at *real* extremes and holds. Use flowing curves through breakdowns (see the adapter: our default ease stops dead at every key).
- **Anticipation.** Every significant action has a counter-move key before it. More anticipation lets the main action be faster and still read.
- **Overlap and follow-through.** Parts never start or stop together. The leading part goes first, and appendages lag and settle in proportion to their weight. Start the next action before the current one finishes.
- **Arcs.** Motion travels on arcs, even fast motion. Keep the path separate from the timing, so retiming doesn't flatten the arc.
- **Secondary action** is timed before or after the main move, never on the same frames.
- **Staging and appeal.** One idea at a time, readable in silhouette, with actions to the side of the body. No **twins**: left and right never match in value and timing.
- **Strobing on twos.** A fast move strobes if a part travels farther than its own size between drawings. Add a drawing, an in-between pose, or a smear.

## Timing as numbers

- **Head-turn table** (Lasseter). Inbetweens between two head poses, and what they read as:

  | Inbetweens | Reads as |
  |---|---|
  | 0 | hit by a huge force |
  | 1 | hit by a brick |
  | 2 | nervous twitch |
  | 3 | dodging |
  | 4 | a crisp order |
  | 5 | a friendly "come on" |
  | 6 | sees something it wants |
  | 7 | tries for a better look |
  | 8 | searching |
  | 9 | appraising |
  | 10 | stretching a sore muscle |

  On twos, n inbetweens = 2(n+1) frames from key to key: 4 inbetweens = 10 frames, 9 = 20 frames.
- **Overshoot.** Penner's "back" curve (s = 1.70158) overshoots by 10 %, peaking at about 58 % of the interval.
- **A cubic in-out over 12 drawings** barely moves in its first 2 (0.2 % and 1.9 % of the distance). It reads as a hold, so use it only on purpose.

## Studio practice (the *Fox* and *Isle of Dogs* crews)

- **Mostly twos.** Keep the fur "boil", the frame-to-frame jitter of hand-touched fur. It shows a hand.
- **Drive incidental motion from one "key" element,** so it moves as a unit. Waring used a "key freckle" for a whole face.
- **Mouths** are a small set of shapes (about 12-14), snapped between, not blended.
- **No blinks** if the bible says so. The opening of the eyelids carries the expression instead.
- **About 4 seconds per animator per day** was the *Fox* output. Pick the few moments that deserve the most care.

## References

These paths are relative to the repo root.
- `.claude/skills/film-animator/references/adapter.md`: our `kit.chan` / `osc`, rigs, twos, and what the code can and can't do.
- `.claude/skills/film-animator/references/checks.md`: motion checks without playback.
- `.claude/skills/film-animator/references/sources.md`
