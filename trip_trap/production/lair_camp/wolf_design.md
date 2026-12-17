# Design sheet: the wolf (Trip-Trap's monster under the bridge)

Approved by the user 2026-12-17 ("NOW THIS IS WHAT I WANT") after four rejected takes. Built by `src/wolfp.py` on the
puppet kit (`src/puppet_kit.py`). This sheet is the worked example for the `film-puppet-maker` skill.

## Who he is
The Big Bad Wolf years later, gone to seed: homeless under the bridge, sleeping on a pallet mattress by a tin-sheet fire.
He just sits there and glowers at his pot. Menace with no energy left; too big for his home.

## The read (what a stranger must see in one second)
"Monster", not "dog", not "plush". Order of importance:
1. Silhouette: a hump of shoulders over small hips (hyena), long thick forelegs, the head slung LOWER than the shoulders.
2. Teeth that show with the mouth shut: sabre canines over the lip, a ragged row of crooked premolars (one broken).
3. A heavy brow over small amber eyes (a faint glow), so he glowers without acting.
4. A coat that has lived rough: dark grizzle, a pale ruff, tan legs, mange patches.
5. Costume: a stiff stained sacking vest with a ragged hem and a sewn-on patch.

## Proportions (puppet metres; the big goat is 0.30 to the horn tips)
| measure | value | why |
|---|---|---|
| standing, withers | 0.37 | taller than any goat |
| sitting, ear tips | 0.40 (0.30 in the camp at k 0.75) | the camp was built for ~0.30; 0.9 filled the arch |
| body length | 0.34 | short body, big front: the hulk read |
| head length | 0.19 (cranium to nose pad) | big jowly head |
| front legs | 0.135 + 0.118 + paw 0.021 | long: the front stands high, the back slopes down |
| hind legs | 0.082 + 0.080 + 0.052 + paw | short: small hips |

## Palette (sRGB)
coat (92,87,82), saddle (30,28,27), tan (122,90,60), pale (196,187,170), skin (42,38,36), nose (18,16,15),
eye amber (0.80,0.52,0.06 linear) with a faint emission, sacking (0.100,0.072,0.040 linear) with stains.

## Costume
Sacking vest over the hump and flanks, open down the chest, arm holes, ragged hem with frayed threads, a darker patch on his
left flank with big stitches. A rag neckerchief was built and switched OFF (`TT_WOLF_RAG=1`): it read as a dog collar.

## Rig and poses
`solve(pose)`: body pitch about the pelvis, neck and head pitch/yaw, jaw, blink and lid (a glower at 14-22 deg), gaze, ears,
legs by 2-bone IK (`front_ik` metres ahead, `hind_ik` (dx, metatarsus angle)), tail as three segments (pitch, yaw).
POSES: `stand` ({}), `sit` (`SIT`). In the camp: `WOLFP_POSE` in `open_s10.py` (hunched, head low, tail along the bed).

## Iteration log (what each round fixed)
1. bare puppet, no fur: muzzle too long (rat), neck a thin stalk, the rag a floating hoop.
2. fur: a mean wolf but dumpy (fox/cat) in side view; legs short; coat one pale grey; a bald gap behind the cheeks.
3. re-proportion to hyena (high hump, long forelegs, sloping back), broad jowly head, more and longer teeth, darker coat,
   mange: the monster read arrived. Still wrong: rag hoop, punk hackles, pale paws, the sitting tail stuck straight out.
4. calmer hackles, darker paws and vest, the tail curled round: clean. The rag switched off.
5. in the set at k 0.9: a giant (ears 2 cm into the vault, rump out of the arch). k 0.75: headroom 0.24, tripod 0.35.
