# QA rules for every film

Each rule is distilled from a note the user gave on an earlier film. The film's own instances live in `<film>/production/qa/regressions.md`. Format: rule, what to check, origin.

## Contact and physics
- **C1 Held means touching.** Anything held, carried or eaten touches its holder on every drawing. Check a 2x crop at the first, middle and last held drawing, plus a numeric contact distance where the rig allows it. (Trip-Trap tuft 5-10 cm from the mouth.)
- **C2 Nothing passes through anything.** No prop, blade, horn or costume through a face, body or set piece. Check 2x crops of every contact on a strip. (Straws through the nostrils.)
- **C3 One holder at a time.** A prop changes holder only on a visible contact drawing; it never teleports or switches by visibility. (One Too Many: the nut moving "via space and continuum".)
- **C4 Separated parts are separate bodies.** From the drawing they separate, they fall under gravity and come to rest. They never ride along with the part they left. (The mud clod moving with the grass.)
- **C5 Eaten means consumed.** Food gets smaller bite by bite and is gone at the swallow; it never floats or bobs full-size at the mouth.
- **C6 Planted feet don't slide.** Drift over a stance at most 0.075 head lengths; nothing below the ground.
- **C7 Anatomy first.** An animal reaches with its neck; legs stay straight; the torso doesn't pump ("push-ups").
- **C8 Costumes sit on the body.** No gap between a scarf or vest and the fur on any visible side.
- **C9 Effects obey the world.** Smoke drifts with the wind; no armature, rod or seam inside an effect. (The "kebab" smoke.)
- **C10 Falling things have a visible source and landing.** (The apple falling "from nowhere to nowhere".)
- **C11 Only light sources emit.** No glowing chimney or prop; every object obeys the same key light, shadows and ambient occlusion. (The chimney "radiating light"; a bridge "not living with the shader laws".)

## Shape, land and set
- **G1 No 90° cuts** where land meets water, or a bank meets a structure. Slopes at most about 35°; edges meander. Applies to option sheets and look-dev images too. (Broken three times after the rule was given.)
- **G2 Rivers, roads and paths never end in view.** They leave the frame or go behind something; bends are gentle.
- **G3 No ruler-straight natural edges,** no card seen edge-on, no visible plate seam, no hard-edged reflection plate.
- **G4 Everything on screen can be named.** If you can't say what an object is, probe it (`TT_RAYCAST`) before passing. (Leftover corbels under the bridge, a stone stool on a crate, a grey cone.)
- **G5 No black fills** where a space should be (under a bridge, inside a door).
- **G6 Trees are trees.** Trunks taper and fork, branches show, leaf clusters vary, no two trees alike; never a cylinder with leaves stuck on it, planks taped together, or a floating piece of a tree. Groups are scattered, not lined up along an edge.
- **G7 Ground reads as ground.** Relief, several materials blended, no visible tiling at 2x, no black. Lit grass and wood median L at least 45-70, under 3 % of ground pixels below L35.
- **G8 Living things look alive.** Bark and leaves not greyer or darker than the approved reference trees.
- **G9 Built things are whole.** No prop punched through a hero structure; a structure's odd feature has its reason in the same frame.

## Scale
- **S1 Every prop is checked against the scale table.** More than about 1.5x off is a FAIL unless it is a scripted gag. (Apples 5x, a root too big twice, a bridge too small for its monster.)
- **S2 Characters sit at their staged distances.** Nobody looms 1-3 m from the lens by accident; the hero stays readable in the wide.

## Staging, acting and cutting
- **E1 Moves finish, then hold.** A head turn or reach completes and holds 1-2 s before the cut, unless the script says to cut early.
- **E2 Every cut has a reason on screen.** No camera change "just for showing" with nothing happening; an in-between shot shows an action, such as noticing.
- **E3 One coherent map.** A POV looks where the character looked in the shot before (within about 20°); positions and facing agree with the master plan.
- **E4 An action has its object.** A grazing animal has grass under its muzzle; eating needs food.
- **E5 Focus is on the subject.** The hero's head is sharper than the background unless a rack focus is scripted. Check with Laplacian variance on head and background boxes.
- **E6 Speeds are plausible.** Walk and run timing within the reference ranges; nothing swims or glides.
- **E7 A story prop's reason is in the same frame.** If you can't tell why it's there, it's a FAIL for the cold viewer to confirm. (The golden thing on the bridge, the chimney in the middle.)

## Approved work
- **A1 Approved shots stay approved.** A changed render of an approved shot must match the approved frames except where a change was requested (`qa.py diff`; render noise only).

## Showing the user
- **P1 Show an element whole** before asking for a verdict on it (a look-dev view, not only a 60 px strip in a shot).
- **P2 Full absolute paths** for every file the user should open.
- **P3 No dot previews or numpy splats as progress.** Only real renders.
- **P4 After one rejection, show 4-6 widely different options** side by side, not tints of one idea.
- **P5 Every rule the user has stated applies to everything you send,** option sheets included.
