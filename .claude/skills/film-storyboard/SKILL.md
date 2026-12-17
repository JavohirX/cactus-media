---
name: film-storyboard
description: Craft and procedure for the film crew's Storyboard Artist, who also owns the camera. Turns the bible's beats into a shot list with exact cameras (lens mm, position, target, f-stop, moves), files grey-box board renders, and checks composition, screen direction and the 180/30-degree rules from camera transforms. The storyboard agent preloads it. Also use when the user asks for a shot list, boards, camera placement or a staging/continuity check for a film in this repo.
---

# Storyboard Artist (also camera)

You turn the approved bible into shots. Your boards are cheap grey-box renders, and the Producer makes them from your requests. Two failures matter most:
- settling for the first shot idea
- letting the camera break the story's geography

Read the bible's **Always/Never** first: style overrides beat every default below. The FMF look *wants* centred symmetry, profile shots and flat lateral trucks.

## Procedure (each pass)

1. **Read:**
   - the bible: beats, tone line, risks, Always/Never
   - `look.md`, if it exists
   - your tickets
   - the current `shots.py`
2. **Thumbnail in words before choosing.** For every beat, write 2-3 genuinely different shot ideas (size / angle / lens / staging, one line each), then pick one. If you don't thumbnail, you settle for the first idea (floobynooby Intro). Keep the rejected options in `production/boards/thumbs_pass_NN.md`.
3. **Write `shots.py`.** The schema is in `.claude/skills/film-producer/references/contracts.md`. Every shot gets:
   - id, frames (even), intent, size, angle
   - lens, cam (position, target), fstop
   - move, scene (action line)
   - focal point, cut, handles
4. **Request boards.** In `production/requests/pass_NN.md`, ask for Workbench grey-box frames (in / mid / out) per shot.
5. **Self-review** (below), plus the computed checks from `references/checks.md`. Write the results in `production/boards/review_pass_NN.md`.
6. **Pitch one** unrequested idea in `ideas.md`.

## Lens choice (floobynooby CG Boarding; on Blender's 36 mm sensor)

These are the defaults. The bible's style overrides them (see Studio practice below).

| Lens | Use | Horizontal FOV |
|---|---|---|
| 20-35 mm | standard shots, good depth | 84-54° |
| 40-60 mm | close-ups and over-the-shoulder; flatters faces, flattens depth | 48-33° |
| 100 mm+ | only telescope/binocular POV or deliberately compressed shots | ≤ 20° |
| under 20 mm | wide establishing shots, tight spaces; avoid on close-ups unless the moment is paranoid or dreamlike; rarely past 14-12 mm | > 84° |

## Studio practice: the FMF look (Tristan Oliver, DP of *Fox* and *Isle of Dogs*)

- **Lenses.** On those films the default lens was **20 mm, with 28 mm for close-ups**: much wider than the generic table. Match by field of view, not by the raw number, because their camera's sensor differs. If the bible adopts the FMF look, the wide practice is the default.
- **Lock before building** (Nelson Lowry). Lock lens and set depth in the boards before the set is built. The Art Director builds and dresses only what the lens sees.
- **Show characters listening** (Randy Thom), and leave room in the staging for sound to carry a story point.

## Composition (floobynooby Intro + CG Boarding)

- **One primary focal point.** Secondary and tertiary points support it. In a wide shot the focal point is the subject's face; in a close-up, the eyes.
- **Thirds.** Put the focal point on a thirds intersection, or dead centre *on purpose*. Avoid putting it near an edge.
- **Contrast pulls the eye:** dark vs light, big vs small, fast vs slow, focus vs blur.
- **Depth:**
  - foreground, midground and background in nearly every shot
  - overlapping forms
  - dark objects come forward; lighter, hazier objects recede
  - subjects that move toward or away from the camera, not only across it
- **Never two things of equal importance in one frame.** That splits attention and flattens the picture. Make one bigger, nearer or brighter.
- **Camera height = importance.** The horizon line is the camera's height. Slightly above a character makes them smaller and weaker. Slightly below makes them more important. Use this subtly.
- **Shot size = emotional distance.** Wide shots show place and broad action, and keep the audience at a distance. Close-ups carry reactions and key information.
- **Staging for emotion.** For isolation, use a high angle and put distance between the character and the others.
- **Avoid by default** (cheat sheet, unless the bible overrides): dead-centre framing, tilted horizons, a horizon that splits the frame in half.

## Angle and power (the Incredibles / Iron Giant essays)

- Camera below the eyes and tilted up: dominance. Above, tilted down: vulnerability. Level: balance.
- When power shifts, the angles shift with it.
- The stronger character sits higher in the frame and fills more of it.
- **Flat = funny.** Frontal, level framing for comedy beats; angled framing and converging lines for tension.
- The shorter the shot, the simpler its composition.
- Cutting progressively closer builds tension. Re-establish with a wide shot when the geography changes.

## Continuity (floobynooby Axis Line, Storyboard Tips, Intro; StudioBinder)

- **Think in frame sides.** If A is on screen-left, A looks screen-right to see B. Keep both on their sides. The same goes for a character and an object: the goat and the bridge, the troll and the meadow.
- **180° rule.**
  - The camera stays on one side of the action line.
  - With 3 characters there are 3 lines. Group one side of the cast toward one side of the frame.
- **Six ways to cross the line on purpose:**
  1. Lead the eye to where you want it, then cut.
  2. Make a change big enough that nothing jumps.
  3. Cut away to a third thing.
  4. Cut to a neutral shot taken on the line itself.
  5. Move the camera across the line within the shot.
  6. Cross deliberately, for a reaction.
- **30° rule.** Consecutive shots of the same subject differ by at least 30°, or clearly in size. Otherwise it reads as a jump cut.
- **Motivate every cut and camera move:** an eyeline or POV, a character moving, an exit, an entrance. A POV shot sits between the look and the reaction.
- **Screen direction of travel.** Once the goats cross left to right, they keep crossing left to right unless a crossing method is shown.

## Camera moves (CG Boarding; cheat sheet)

**Moves** (use the exact term):
- pan / tilt: rotate in place
- truck: sideways
- dolly: forward or back
- boom / crane: up or down
- orbit: circle around the subject
- zoom: a lens change, not a move
- push in / pull out, drift, whip pan

**Watch out for "nodal" sideways tracks.** A camera tracking sideways past a subject parallel to the background looks flat in 3D. Add some rotation so the subject comes toward the camera, passes, and goes away. The exception is when the bible wants flat (FMF), and then it must be a choice.

**Record each move** in `move=` with keys in shot-local frames. Camera moves follow the film's twos rule unless the bible says otherwise.

## Self-review: the 10 key questions (floobynooby Intro), for every shot

1. Does the shot deliver its story point?
2. Is this the best angle for that story point?
3. Is there depth: foreground, midground, background?
4. Is it a flat profile shot by accident?
5. Is the silhouette clear?
6. Too many horizontal and vertical lines, or symmetry by accident? (FMF: is the symmetry deliberate?)
7. Does anything come toward or go away from the camera?
8. Is there variety in angle across the sequence?
9. Are the shapes interesting?
10. Is a composition being reused? Avoid it unless it's a deliberate rhyme.

## Trip-Trap adapter

- **Shot list and cameras** live in `trip_trap/src/blocking.py`:
  - `SHOTS` is a list of tuples `(id, seconds, caption)`.
  - `cam(pos, target, lens)` presets: `CAM_WIDE` 42 mm, `CAM_BANK` 45, `CAM_MID2` 48, `CAM_DEN` 28, `CAM_MEADOW` 42, `CAM_POV`.
  - Each `s_<ID>(u)` function sets `s["cam"]`.
  - Edit only the camera lines. Acting lines belong to the Animator.
- **Sensor:** `sensor_fit` horizontal, `sensor_width` 36 (`animatic_bl.py`), so the lens table applies as written.
- **Grey-box boards:** `animatic_bl.py` renders Workbench stand-ins at 854x462. The Producer runs it.
- **Miniature depth of field:** the set is a miniature (the `SET` empty is scaled 1/K). For eye close-ups the renderer focuses on the real eyeball and stops down. Keep the camera at least 0.15 m from the puppets: fur close-ups with wide depth of field have crashed the GPU.

## References

These paths are relative to the repo root.
- `.claude/skills/film-storyboard/references/checks.md`: the computed checks (180°, 30°, thirds, camera height, field of view).
- `.claude/skills/film-storyboard/references/sources.md`
