# Motion checks without playback

Sample the dope sheet in plain Python (no Blender) on the drawings that will actually render: f = 0, 2, 4, ... For a part's world position, use the rig's output, or the root plus channel values when that's close enough.

## Plots to make (save PNGs in production/anim/pass_NN/)

1. **Spacing chart.** For each key action, plot the part's position per drawing as tick marks along its path. Bunching shows ease; even gaps show linear motion.
2. **Velocity per channel** (the difference between drawings).
   - A jump in speed at a key means the segments don't connect: an `o` followed by an `o`.
   - Speed hitting zero at a key that isn't marked as an extreme or hold means a dead stop that should flow.
3. **Motion trail.** Plot the world xy/xz path of the head, a hand or hoof, and the tail tip, over a still of the shot. A straight-line path on an organic move gets flagged: it needs an arc.
4. **Silhouette sheet.** Request the key poses rendered flat black on white. If a pose doesn't read as an action, it fails.

## Asserts (print a line per failure)

| Check | Rule |
|---|---|
| Floor and set collision | no contact goes below the deck or floor; run `check_troll.py` and the equivalents |
| Twins | at a key pose, matching left/right channels (`fore_l` / `fore_r`, ears, arms) can't be equal in value **and** timing |
| Everything at once | no drawing where every moving part reverses direction on the same frame |
| Unmarked stops | velocity of 0 at a key is allowed only for keys marked as extreme or hold in the shot's comment block |
| Strobing | on twos, a part's travel between drawings must not exceed its own size; if it does, add a drawing or a breakdown pose |
| Anticipation | every main move has a reversed key 2-8 drawings before it, unless the intent says "snap" |
| Overshoot | interpolated values stay within the key range unless overshoot is intended; contacts never overshoot into the floor |
| Secondary action | no secondary channel starts on the same drawing as the main move |

## Reading a frame strip (from the Producer's dailies)

- **Read it like flipping a book.** Does each drawing advance the thought?
- **Holds.** Are they alive, with a tiny settle or breath? Or frozen dead?
- **Contacts.** Do feet stay planted when they should, with no sliding?
- **Eyes lead.** The eyes move first, then the head, then the body.
