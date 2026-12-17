# Faults seen on puppets, their causes and fixes

Check this list in every round. Name each fault you see in one line (`rN: fault -> fix`) before changing anything.
Add a row when a new fault and its fix are proven by a render.

## Read and proportion (silhouette rounds)
| You see | Cause | Fix |
|---|---|---|
| "a normal wolf / dog / fox" | real-animal proportions | push the design's read #1: hump over small hips, long thick forelegs, head below the shoulders |
| dumpy, a cat or a fox in side view | body too long for the legs; legs short; head small | shorten the body, lengthen the front legs, a bigger head on a thick neck |
| rat-like long muzzle | muzzle ellipsoid too long and thin | shorter, broader muzzle; jowls (a wide lower head); a heavy brow |
| a stalk neck | neck tube thin, or the head far ahead of the shoulders | a thick neck root blended into the hump; bring the head back and down |
| a teddy bear, plush | round blobs, no bone, one tone | angular masses (brow, cheekbone, hock), long legs, 2-3 value zones in the coat |
| a drumstick upper arm | the muscle bulge too big for the forearm | smaller bulge, forearm thicker towards the elbow |
| spikes or folds on a part | `star_mesh` on a shape not star-shaped from its centre | split the part, move the centre, or build it as a tube |
| feet float or sink | rest pose or IK targets off | read `lowest z` in the build report; paws within 2 mm of z = 0 in every pose |
| a gap or overlap at a joint | joint centre not at the part's origin | model each part in its own joint space; check a bare side view |
| tail sticks straight out when sitting | tail pose not set | per-segment (pitch, yaw) curl round the body |

## Fur, face and cloth (fur rounds)
| You see | Cause | Fix |
|---|---|---|
| a bald gap behind the cheek / at a seam | fur sampled only on the visible part | sample fur on an extended tube that overlaps the neighbour part |
| punk spikes along the back | hackle length or lift too high | shorter hackles, more clumping, lift towards 0.4 |
| the eyes are lost | lid fur too long; no dark mask; eyes too deep | short lid fur, a dark eye mask in the face colours, seat the eye at -0.45 r, a faint eye emission |
| one plush tone | one coat colour | saddle, pale ruff, tan legs; grizzle; mange patches |
| pale paws that look like socks | paw colour from the pale map | paws and lower legs from the leg colour, darker |
| fur through the costume | no coverage test | remove roots under the cloth (`vest_covers`), keep the hem's fur short |
| a costume floats (a hoop) | ring placed by radius, not by surface | build cloth as an offset shell of the body, cut by `clip_mesh` |
| a neck rag reads as a dog collar | snug band at the neck | drop it, or make it read as cloth (knot, hanging ends, a print); the wolf's rag is off |
| cloth looks like plastic | flat colour | weave via UV gratings, slubs, stains, a darker patch with big stitches, frayed hem threads |

## In the set
| You see | Cause | Fix |
|---|---|---|
| a giant: ears in the ceiling, rump out of the frame | scale chosen by eye on the turnaround | measure headroom against the ceiling and clearance to props; the wolf needed k 0.75, not 0.9 |
| it doesn't sit on its bed or ground | wrong base height | put `base` z on the measured top of the surface (the wolf: mattress top `WOLF_DZ` 0.215) |
| it looks pasted in | lit differently from the set | let the set's lights do it; never add a light only for the puppet |

## Process faults (what got takes rejected)
- Judging by numpy dot previews or Workbench greys: four rejected takes. Only EEVEE renders count.
- Starting from a downloaded game model: "a normal wolf". It fights the style; use it at most as an anatomy reference.
- Fixing several faults at once without a render between: you can't tell which change helped.
- A GPU driver reset on a furred close-up: render close-ups last and alone, `--samples 16`, `--fur-shadow 0`.
