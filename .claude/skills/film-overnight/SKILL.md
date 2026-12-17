---
name: film-overnight
description: Build or redo a 10-30 s piece of the Trip-Trap stop-motion cartoon (or another film in this repo) to the Fantastic Mr. Fox quality bar, unattended. Use when the user asks for the next piece, an overnight run, "do it like last time", or brings motion or look complaints about a piece.
---

# Film piece, overnight recipe

This is what produced `trip_trap/film/final17/trip_trap_p123_v3b.mp4` on 2026-12-14 (24.3 s, 292 drawings). The user rated it "70% how I wanted", against 20-30% before. Which step made the difference is not proven.

Unlike `film-producer`, this run used no Director agent. The user's shot script in `production/bible.md` is the authority, and the main session judges the frames.

## 0. Talk once, then run
One short message before starting: which pieces, colour or grey, which sounds, and every complaint that could mean two things (quote it, say how you read it). After the answer, no approval stops. The safety rules stay.

## 1. Find the cause of each complaint before changing keys
Ask "can the rig do this at all?" and measure the pose.

| Complaint | Cause found | Fix |
|---|---|---|
| "eating their own fur" | The neck was a rigid tube. Head pitch swung the muzzle under the chin and never below hip height. | New `neck_pitch` joint (scarf rides it), plus a grass tuft in the mouth |
| "push-ups" | The only way to the grass tipped the whole torso about 33 degrees, on an exact 12-drawing beat. | Torso frozen, neck and head only, bite intervals irregular |
| "walk is super weird" | Keyed without real reference. | Rebuilt from research: lateral sequence, one hoof in the air, planted hooves never slide, head nod, sway |

## 2. Research real references
One research agent writes `production/notes/answers/pass_NN_research.md`: real animal motion and Fox style details, each fact tagged [S] sourced, [D] derived or [C] craft judgement. Text only, no downloads. Goat walk and graze are already done in `pass_17_research.md`; reuse it.

## 3. One owner per file
| Role | Files |
|---|---|
| storyboard | `src/open_story.py`, `src/open_stage.py` |
| animator | `src/open_acting.py` |
| art director | `src/open_story_set.py` |
| sound | `audio/story_mix`, `production/sound` |
| rigger | rig and contact code (`goat_rig.py`, `tuft_collide.py`, attach calls in `film_bl.py`), when a note can't be fixed by keys |
| scout | reference packs before re-keying or re-dressing (job A), real assets (job B) |
| main session | other shared code (`film_bl.py`), every render |

Give each agent the user's own words and the quality bar. Agents never render. Back up a file before editing it (`.bakNN`).

## 4. Check from cheap to expensive
Run from `trip_trap/`.

1. `python -I build/equiv_check.py`, default and with `TT_STORY=1`: must print "B1-K4 UNCHANGED" after every code change.
2. Numbers: planted-hoof drift (limit 0.075 head lengths), nose travel per drawing, nothing below ground, no eye or blink changes, pose continuity across cuts.
3. Grey-box frames: `bash demo_prevf.sh OUTDIR "S1:120,134 S2:160-200"`, about 7 s a frame. Look at strips of consecutive drawings.
4. Colour stills of **every** shot: `bash demo_stills17.sh OUTDIR "S1:120 S2:200"`.
4b. **QA gate** (`qa-checker`, GATE mode) on the stills and on strips of every eating, walking and contact action, against `production/qa/regressions.md`. Fix every FAIL before the full render. If the story or cutting changed, also run a **cold read** (`cold-viewer`) on a grey-box or still package of the piece (see `film-producer`, "Gates before the user").
5. Full render: `bash demo_final17.sh`, about 25 s a frame; 292 drawings took about 1 h 40 min.
6. Contact sheets of every shot and every cut pair. Re-render only the shot that fails.
7. Sound, then `MIX=... OUT=... bash demo_assemble17.sh`. Real recorded library sounds only, picked by the user's ear.

## 5. Report
Full paths. The QA report path, plus the cold read if one ran. A timestamp table so the user can say "0:09 looks wrong". What changed for each complaint. Weak spots. Say plainly what nobody checked: motion in playback and the sound by ear.

## Traps already hit
- `--shots` and `--frames` add together. For stills pass `--frames` only, or whole shots render.
- `--variants 3` (fur boil) caused a GPU driver reset. Keep it at 1.
- A goat placed at the wrong start mark gave an empty, blurry shot. Only the colour stills showed it.
- A small dark prop (the apple) was only judged properly at full resolution.
- The `*17.sh` scripts hard-code `film/final17`, the shot list and frames 120-703. Copy and rename them for a new pass.

## Safety
Follow the Safety section of `.claude/skills/film-producer/SKILL.md`. Also: never lower the RAM guard thresholds; `TT_SHADER_WORKERS=1`; close-ups at most 24 samples; never relaunch by hand after a crash or a System 41/86/88/1001 event, stop and tell the user.

## Open, for the next 30%
- Fur does not boil between drawings. Needs a GPU-safe method.
- The research says Fox focus is crisp (f/11-16). The last final ran with `--fstop 8`.
- The little goat is small in the wide shot.
- Add the user's notes on the 70% cut here.
