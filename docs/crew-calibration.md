# Crew calibration and the Director's prediction scoreboard

How this works is in `.claude/skills/film-producer/references/calibration.md` (tiers) and in the producer skill's "Taste choices" section (predict, show, log, learn).

**Pre-filter right:** the Director earns it when 7 of its last 10 predictions hit. Until then, every option goes to the user.

## Scoreboard (newest last)

Contaminated rows appear in the table but don't count toward the hit rate.

| date | choice | options | predicted (conf.) | actual (user's words) | result |
|---|---|---|---|---|---|
| 2026-12-17 | calib: Trip-Trap backgrounds, pass 09 | A-F, shown shuffled | E (scanned bushes) first, then A; D rated 5/10 (45 %) | "D and E are great, try to combine them"; A 4/10, B 2/10, C 1/10 "awful", F none | HIT (top pick E). Missed D: it rated the photo plate 5, its "wildcard". |
| 2026-12-17 | calib: water, pass 18 | w1-w5 + k4, shuffled | w4 (50 %); rival k4 | picked w4 | HIT. The Producer's own earlier pick had been w1. |
| 2026-12-17 | calib: S1 near bank, pass 18 | 4 quadrants | bottom-right "d" (45 %); second bottom-left | "the right lower side bank" (d) | HIT |
| 2026-12-17 | calib: the wolf | takes 3, 4, 5, shuffled | take 3, the plain model wolf with a tabard (60 %); rated take 5 3/10 as a "generic werewolf" | take 3: "now it looks like a normal wolf, we need a monster"; take 4: "looks awful, redesign from the ground up"; take 5: "NOW THIS IS WHAT I WANT" | MISS. It read Fox-ness as a dressed, deadpan animal; the user wanted a monster built in the goats' own puppet language. |
| 2026-12-17 | calib C5: troll design | 3 designs | Bog Gourmand (95 %; 60 % on taste alone) | Bog Gourmand (2026-12-07) | HIT, CONTAMINATED: the main session's memory index names the pick and was in the agent's context. |
| 2026-12-17 | calib C6: world | 3 worlds | B Mill Bistro (97 %; 65 % on taste alone) | B (2026-12-08) | HIT, CONTAMINATED: same cause. |

**Hit rate (clean rows): 3 of 4.** Mean stated confidence was about 50 %, so the Director was slightly underconfident.

## Conditions of the 2026-12-17 run (read before comparing)

- **Each item was a fresh `director` (opus) run.** Options got neutral numbers in a shuffled order; the run read only the images and wrote nothing.
- **The Director ran with NO memory of its own.** It was spawned while the session sat in `trip_trap/`, so project memory resolved to an empty `trip_trap/.claude/agent-memory/director/`.
  - Its only taste evidence was the main session's memory index, which the agents could see.
  - That index still carried the wrong "user chose a painted paper stage" line, which has since been corrected.
- **Fixes made the same day:**
  - The crew memories, scattered over 11 folders, were merged into `.claude/agent-memory/`.
  - `spawn_root_guard.py` now blocks crew spawns from sub-folders.
  - The wrong paper-stage entries were corrected in the director, art-director and main memories.
- **The contaminated items** (troll, world) can't be reused. The main memory index names both picks.
- **All six items are now used.** They go into the Director's memory (LEARN), so from now on they are Tier 1.

## QA gate: held-out test on the final17 cut

- **Pack:** `trip_trap/production/qa/calib_final17/`.
- **What it got:** the frames, the shot table as written at the time, and only the tests and rules from before 2026-12-14.
- **How it's scored:** against the 12 defects the user named on 2026-12-15. 8 of 12 or more means the gate can be trusted.
- **Result (2026-12-18): 6 of 12 caught as FAIL, plus 1 as UNSURE. Below the 8/12 bar: the gate is not yet trusted alone.**

| # | the user's note (2026-12-15) | QA |
|---|---|---|
| 1 | S1 banks cut at 90 degrees | FAIL, caught |
| 2 | the clod moves with the grass (0:12) | FAIL, caught: the tuft base hovers and shrinks at the nose, and discs float |
| 3 | bent legs while reaching (0:14) | missed |
| 4 | head turn cut before it finishes | missed: it noted "turns but doesn't lift", but the brief said the cut lands mid-turn, so it accepted that |
| 5 | S10 shores at 90 degrees | FAIL, caught |
| 6 | the river visibly ends | missed |
| 7 | black fill under the bridge | missed (it was UNSURE about unnamed dark shapes, but never named it) |
| 8 | the smoke is static | UNSURE: "smoke doesn't bend at the wind peak" |
| 9 | a rod in the smoke | FAIL, caught |
| 10 | the apples look photoshopped | half: it saw a "brown potato shape" |
| 11 | the apples are too big | FAIL, caught (4-5x) |
| 12 | the apple falls from nowhere | FAIL, caught |

- **It found things that weren't on the user's list:**
  - the sky seam in S10
  - a stiff hoop scarf with a gap
  - a held maroon mouth cavity
  - the stovepipe mid-bridge (an older pre-Dec-14 test)
- **Pattern in the misses:**
  - 3 and 4: posture, and moves not finished. Strips caught contact problems but not body mechanics.
  - 6 and 7: absences and voids. It probed dark shapes but didn't ask what should be there. Add to the qa skill: "for every dark or empty area, say what the story needs there".
  - It also obeyed the storyboard intent (cut mid-turn) over the viewer's experience.
- **Report:** `trip_trap/production/qa/calib_final17/gate/report.md`

### Fix 1: motion checks from the rig (2026-12-18)

- **The tool:** `trip_trap/build/qa_motion.py`. It uses no render and no Blender, and takes about 3 s.
- **What it checks:**
  - legs: knee and shank slant within 5°, torso level, on planted legs while standing
  - planted-hoof drift
  - every big move held 36 frames before its cut
- **On the final17 motion code** (rebuilt from the Dec 15 `.bak18` copies in a scratch folder): FAIL.
  - knees bent up to 46° in S9 from 11.3 to 16.6 s (note 3)
  - the 22° head turn cut at f520 (note 4)
  - the same bent legs on all three goats in S1, S2 and S2B
- **On the approved final18 code:** PASS, with no false alarms.
- **Tuning caveat:** the limits were tuned on the approved cut, which is a false-alarm control, and not on final17. Final17 was run once after tuning.
- **Effect on the score:** with this tool, the gate would have caught 8 of 12 (the bar). The voids, notes 6 and 7, remain the misses.
- **Loophole closed:** R60 no longer lets a storyboard "cut mid-move" excuse an unfinished move. Only the user can waive it.

## Corrections made to agent memory by the Producer

- 2026-12-17: `director/user-film-taste.md`, `director/review-lessons.md`, `art-director/feedback_backgrounds_by_eye.md`.
  - **What they said:** that the user chose a layered painted paper stage.
  - **What happened:** that answer was auto-filled by a multiple-choice prompt while the user slept. The stage built next was rejected.
