# NOT YET - a 60 s toon (24 fps = 1440 frames, 1920x1080), no dialogue, no sound design yet

Logline: Bloop plants a seed and cannot wait. He checks, paces, sulks, falls asleep. The seed grows the moment he stops
watching. Sol the snail, who never hurried, arrives exactly on time. Moral: a watched seed never grows.
Colour script: golden morning (mood 0) for shots A-E, time-lapse to sunset (mood 1) in F, sunset for G-J.
Same world, same Bloop, same cel-shading as THE SEED (see reference/the_seed_anim.py for how shots are written).

## Cast
- BLOOP: the existing rig. Impatient, expressive, big eye acting. Eyes lead, head/body follow. Anticipation -> action -> settle.
- SOL: a small calm snail (NEW). Always the same steady speed (~0.14 u/s, never hurries), serene, a little amused.
  Sol's world position is a pure function of time, defined once in anim.py: from (6.3, 2.2) at t=0, drifting on a gentle
  curve to rest beside the flower's base at (2.1, 0.55) from t=35 on. Sol's heading follows the path. The ripple phase
  snph advances with distance travelled (one cycle per ~0.2 u).

## Contract: new channels (add to DEFAULTS in anim.py, read as A_<NAME> in film.pov; defaults shown)
snx=6.3 snz=2.2   position on the ground      snyaw=90   heading, same convention as Bloop's yaw (heading(dx,dz))
snph=0            ripple phase in cycles      snstl=0 snstr=0   stalk pitch in degrees (0 upright, + leans forward)
sneyex=0 sneyey=0 pupil offset -1..1          snblink=0  0..1      snsmile=0.6   0..1
snup=0            head lift 0..1 (front of the body rises to look up)               snsq=0   squash -0.3..0.3
zzz=0             sleep "Z" glyphs above Bloop's head, 0..1                         breath=0.014   breathing amplitude
cloudx=0          extra cloud drift in world units (added to the existing CT*0.08), used for the time-lapse
SHOTS rows get a 5th element: the DOF focus target 'bloop' | 'snail' | 'both' (post.json focus distance follows it).
post.py: title text "Not Yet"; bloom strength follows mood (0.22 + 0.20*mood) instead of the old shot number.

## Sol (macro Snail() in film.pov), cute and simple, same toon look and ink outline as Bloop, length ~0.6 u, shell top ~0.45 u high
Body: cream foot (lit 1.0,0.88,0.64  shade 0.80,0.56,0.52) = ~7 overlapping flattened spheres along its length whose height
pulses with a travelling ripple (snph); rounded head at the front. Shell: lilac (lit 0.66,0.50,0.90 shade 0.38,0.28,0.68) with a
lighter spiral band (spiral2 pattern), tilted slightly back. Two tapered eye stalks with small eyes (white, dark pupil, upper
lid = snblink, like Bloop's eyes). Tiny smile, blush dots. No text{} objects (font support is not guaranteed): build the Z
glyphs from three thin boxes each (flat pale blue, 3 glyphs rising, growing and fading, billboarded toward the camera).

## Shots (start-end s : name : what happens)
A  0.0- 5.5 wide_arrive : camera of THE SEED shot 1. Bloop hops in with the seed in his RIGHT hand (carry pose, arm pinned,
   only the left arm swings), 4 hops, last one small; eyes find the planting spot, body turns to it. Butterfly as before.
B  5.5-11.0 plant : camera of THE SEED shot 4 (side). Two small hops to SPOT (like original shot 2), then the proven planting
   block of the original (squat-reach, press, seed 2, mound, pat-pat, stand, hop back) -> hands on hips, proud.
C 11.0-16.0 wait_1 : same camera, slow push-in. "Any second now": proud -> expectant. Peers at the mound (squat + lean), nothing.
   Pats it once more ("come on"). Stands, foot taps x3, deadpan look into the lens, big sigh (deflate, antenna droops).
D 16.0-18.5 snail_cut : low close-up on Sol sliding toward the mound, ripple, stalks swaying out of phase. Sol blinks, turns one
   stalk toward Bloop (off screen), turns it back, glides on. Never speeds up. Focus 'snail'.
E 18.5-25.0 wait_2 : medium-wide from front-left (Bloop and the mound both in frame). Bloop paces 3 hops left-right; each
   time his eyes snap to the mound before his body looks away. Stops, ear to the ground (lean sideways, antenna perked): nothing.
   "Fine." Sulks: turns his BACK to the mound (eyes last), sits low (squash), chin down, lids droop, head nods twice, eyes close,
   Zzz starts. Asleep by ~24.5, facing the camera.
F 25.0-33.0 timelapse : camera in front of sleeping Bloop (mound and the growing plant behind his shoulder, DOF), slow push-in on
   his face. mood 0->1, key light arcs from morning to the sunset direction of THE SEED shot 7, clouds scud (cloudx), the mound
   bulges, stem grows to full height 1.15 with leaves and a closed bud (smooth ease over ~6 s). Bloop breathes deeply (breath up,
   Zzz). Sol glides across the mid-ground toward the plant.
G 33.0-39.0 bloom : low angle like THE SEED shot 6. The bud opens (popen 0->1, glow, pollen). Sol arrives at the base, stops, lifts
   its head and both stalks up to the flower, blinks, smiles. Focus 'both'.
H 39.0-46.0 wake : medium from front-left. Bloop wakes: slow blink, big stretch + yawn (arms up, stretch), turns around (eyes
   first), sees the glowing flower: shock -> wonder -> joy. Notices Sol beside it: small double-take, grin. Sol blinks back.
I 46.0-55.0 together : Bloop hops over and sits beside Sol. Both look up at the flower; Bloop glances at Sol, Sol glances at Bloop,
   both look back up. Camera slowly rises and pulls back to the sunset vista (THE SEED shot 7 camera).
J 55.0-60.0 title : hold the vista, title "Not Yet" fades in at ~55.5 (fade channel as in THE SEED), black by 60.0.

## Acting and engine rules (learned the hard way on THE SEED)
- Write the timeline in strict chronological order (channel keys must increase in time); characters on twos, camera on ones.
- Body always faces its direction of travel in hops (hop() does it); eyes lead every turn; never slide; no teleports across cuts
  except where the story says so (a cut may move the camera, Bloop/Sol positions stay continuous).
- Every big move: anticipation, overshoot, settle. Hold 8+ frames before and after key beats; still poses keep breathing.
- Reuse hop(), turn(), dart(), expr(), blink(), arms(), cam() and the presets in EXPR; add new helpers only when needed.
- POV-Ray pads frame numbers to the width of Final_Frame: with 1440 frames the files are c0001.png (already handled).
