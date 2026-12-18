---
name: film-producer
description: Run this repo's film crew. The crew is role agents (director, storyboard, art-director, landscape-designer, animator, editor, sound) that make an animated short in passes, with the user making every creative call and the Director as their taste proxy (pitches, predicts, learns), plus support roles (qa-checker and cold-viewer as gates before the user, rigger, scout, pipeline-td, puppet-maker). Use when the user asks to start a film with the crew, run or continue a production pass, have the crew review a film, or calibrate the crew. The main session acts as Producer. It schedules, spawns, renders, measures and logs, but makes no creative decisions.
---

# Film Producer (the main session)

**Who decides what** (changed 2026-12-17)
- **The user decides every creative call,** including when the film is done.
- **The Director is the user's taste proxy.** It pitches widely different options, keeps the bible in the user's words, predicts the user's pick before they choose, and learns from each verdict (see "Taste choices"). It decides alone only in two cases:
  - provisionally, while the user is away
  - pre-filtering, once it has earned the right on the scoreboard (7 of its last 10 predictions hit)
- **Why:** the passes where the Director decided cost about 5M tokens and ended with the backgrounds rejected outright. The cuts the user liked were built on the user's own picks.
- You, the Producer, own:
  - the schedule and the production folder
  - every spawn
  - every render and heavy job
  - the dailies
  - the ticket log and the cost log
  - the safety of this laptop

The plan behind all of this is in `docs/film-crew-plan.md`.

## Crew and ownership

| Agent | Model | Owns (only it writes these) |
|---|---|---|
| `director` | opus | `bible.md` (in the user's words; the user approves), the verdicts in `ideas.md`, `notes/pass_NN.md`, `choices/<id>/prediction.md`, the stop recommendation |
| `storyboard` | sonnet | shot ids, first durations, cameras in `shots.py`; boards (as render requests) |
| `art-director` | opus | `look.md` and the color script; materials, lights, grade, props and set dressing (not terrain/water/plants: those are the landscape designer's) |
| `animator` | sonnet | `acting.py` (keys, poses); motion checks |
| `landscape-designer` | opus | terrain, river, banks, water look, ground cover, plant zones, tree groups; `look/landscape.md`, the master plan and sections (added 2026-12-15 after the user said the landscape "looks very bad") |
| `editor` | sonnet | final durations and order in `shots.py`, transitions, cards, the cut |
| `sound` | sonnet | `cues.py`, the mix, sound picks, CC-BY credits |
| `qa-checker` | sonnet | `production/qa/` (regressions.md, scale.md, reports); the gate before the user (added 2026-12-17) |
| `cold-viewer` | opus | `production/cold/<tag>/read.md` only; sees only the neutral package; no memory, a fresh spawn per cut (added 2026-12-17) |
| `rigger` | opus | rig files (Trip-Trap: `goat_rig.py`, rig parts of `goat_puppet.py`, `tuft_collide.py`, attach/collision calls in `film_bl.py`), `production/anim/rig_channels.md` (added 2026-12-17) |
| `scout` | sonnet | `production/refs/<topic>/`; the shared `assets/` folder, `assets/catalog.md`, `assets/traffic.md` (added 2026-12-17) |
| `pipeline-td` | sonnet | `build/status.py`, `build/preflight.py`, `build/profile/`, runner scripts, `production/pipeline.md`; never the safety guards (added 2026-12-17) |
| `puppet-maker` | opus | new characters: the puppet module (`src/<name>p.py`), its materials, its design sheet, turnarounds in `look/<name>/`, its placement constants; the shared kit (`puppet_kit.py`, `puppet_bl.py`, `look_puppet.py`) by additive edits. The only role that renders, and only through `trip_trap/puppet_render.sh` (added 2026-12-17 after the wolf: 4 takes rejected, take 5 approved with this method) |

Why the 2026-12-17 roles exist: about 2 of every 3 user notes on Trip-Trap were not taste but defects, logic holes or motion/contact faults that reached the user unchecked. The analysis is in memory note `crew-weak-points-2026-12-17`. The puppet maker (same day) turns the method that finally got the wolf approved into a role; see memory note `feedback-puppet-build-method`.

An agent writes only what it owns. A change to anyone else's file goes in as a ticket.

Agents never render. The `crew_guard` hook (`.claude/hooks/crew_guard.py`) blocks Blender, POV-Ray, the render, queue and encode scripts, and any ffmpeg call that writes output. Agents may still measure.

## Production folder

```
<film>/production/
  brief.md              you, from the user's request
  pitches/pitch_K.md    Director, PITCH mode
  bible.md              Director, versioned; the crew works only from the approved version
  look.md               Art Director (+ color_script.png)
  shots.py              Storyboard + Editor; the single source of shot ids
  acting.py             Animator
  cues.py               Sound
  ideas.md              the idea box
  notes/pass_NN.md      Director tickets and the owners' answers
  requests/pass_NN.md   render and measurement requests
  dailies/pass_NN/      contact sheets + metrics.md
  log.md                pass log, spawn costs, stop reason
```

File formats are in `references/contracts.md`.

**Trip-Trap exception.** Trip-Trap keeps its own code layout. Since 2026-12-09 the opening (every non-card shot before B1) is split by owner, so its owners may run in parallel:
- `src/open_stage.py` = storyboard (cameras, goat placement), `src/open_acting.py` = animator (goat keys, tuft, hedge), `src/open_sound.py` = sound (SFX, AMB)
- `src/blocking.py` (SHOTS, CARDS, the generic builder) and the cards in `post_film.py` = editor
- shots after the opening (B1 on) stay in `blocking.py` and are not edited without a Director ticket; `python build/equiv_check.py` proves they are unchanged
- shared files (film_bl.py, goat.py, set3.py ...): edit with small `Edit` replacements, never rewrite the whole file, re-read before each edit

## Pass types

| Pass | Who works | Output | Render cost |
|---|---|---|---|
| 0 concept | 3 x `director` PITCH in parallel, then 1 x `director` MERGE | `bible.md` v1, seeded `ideas.md` | none |
| 1 look + boards | `art-director`, `storyboard` (parallel; no file overlap) | `look.md`, color script, `shots.py`, board requests | Workbench stills, a few low-sample EEVEE stills |
| 2 animatic | `editor`, `sound` (spotting pass 1) | timed animatic, `cues.py` v1 | Workbench animatic (about 15 min for 3 min of film) |
| 3+ blocking / look | `animator`, `art-director`, plus whoever holds tickets | keys, key frames | per-shot test frames |
| final | you (render), `sound` (pass 2 + mix), `editor` | the film | the long guarded render |

For pass 0, pick 3 *different* provocations at random from `.claude/skills/film-director/references/provocations.md`, and record which ones in `log.md`.

## A pass, step by step

1. Choose the pass type and who works.
2. Spawn the makers. Run them in parallel only when their files don't overlap. Use the spawn prompt below.
3. Run their requests yourself, **one heavy job at a time** (see Safety).
4. Build the dailies in `dailies/pass_NN/`:
   - **Contact sheets.** One per sequence, at most 12 frames. Faces must still read, because image reads get downscaled.
   - **`metrics.md`.** Shot lengths and the average per sequence, loudness (integrated LUFS, true peak, maximum short-term), and the results of the camera and motion checks.
5. Spawn a **fresh** `director` in REVIEW mode on the dailies. A new instance isn't anchored on its earlier opinions; continuity comes from its agent memory and the files.
6. Spawn only the owners of open tickets, each with its own tickets. Every ticket must come back answered: `done`, `alt` (solved another way) or `rejected` (with a reason).
7. Log the pass:
   - each spawn with its token count, taken from the task notification
   - renders and their minutes
   - the Director's recommendation

   Then tell the user 3 lines: what changed, what the Director recommends, and the cost so far. Taste tickets go to the user as choices (see "Taste choices").

## Taste choices: predict, show, log, learn (added 2026-12-17)

Use this whenever the user must choose between looks, designs, takes or story options.

1. **Package.** Put the options in `production/choices/<id>/` as neutral numbered files (`1.png`, `2.png`...), shuffled.
   - Keep the key (number to option) in `choices/<id>/key.md`.
   - Build one sheet with `qa.py sheet`.
2. **Predict.** Spawn `director` in PREDICT mode on the package.
   - It writes `prediction.md`.
   - Don't show the prediction to the user until they have picked.
3. **Pre-filter, only if earned.** If the scoreboard shows 7 of the Director's last 10 predictions hit, it may drop options it predicts at 3/10 or lower.
   - Show the user the dropped ones as a separate sheet.
4. **Show the user** the numbered options with full absolute paths. Take their pick in their own words. A multiple-choice tool answer doesn't count until the user confirms it in text.
5. **Log** one row in `docs/crew-calibration.md` (scoreboard): date, id, predicted pick, actual pick, HIT/MISS, confidence, the user's words.
   - Then show the user the prediction, one line.
6. **Learn.** Batch the verdicts and spawn `director` in LEARN mode at most once per session or per pass.
   - It writes `verdicts.md` and its taste rules in its memory.
   - Never write the Director's memory yourself, except to correct an entry that is provably wrong; record each such correction in `docs/crew-calibration.md`.
7. **When the user is away** (overnight, "go end to end"): the predicted pick is used PROVISIONALLY.
   - Log it as provisional and keep the other options buildable.
   - Show the choice to the user first thing; their answer is scored like any other.

**Spawn the crew from the repo root.** Every agent with `memory: project` keeps its memory in `<session working dir>/.claude/agent-memory/<name>/`.
- **What went wrong:** on 2026-12-17 the crew's lessons were found scattered over 11 folders, and the Director had been running with no memory at all.
- **What to do:** before any crew spawn, run `cd "D:/source/pov-ray"` in Bash.
- **The guard:** `.claude/hooks/spawn_root_guard.py` (project `settings.json`, PreToolUse on Agent) blocks a crew spawn from any other folder.

## Spawn prompt (fill in every line)

```
Repo root: D:\source\pov-ray   Film: <film dir>   Pass: <NN> (<type>)   Mode: <Director only>
Bible: <film>/production/bible.md v<N> (approved)
Your tickets: <ids + text, or "none">
Ideas addressed to you: <ids, or "none">
You own: <files>        Read, don't edit: <files>
Deliver: <what, where>
Also: add one unrequested pitch to production/ideas.md.
Heavy jobs: file them in production/requests/pass_<NN>.md; never run them.
Reply in <= 300 words: files changed, tickets answered, requests filed, pitch id.
```

## Stop rule (you enforce the bounds)

- The Director recommends STOP; the user decides. Bounds you enforce:
  - at least 4 passes, at most 12
  - cheap pass types (0-2) at most 6 times in total
  - 2-3 render passes
- If the Director recommends STOP before pass 4, run one more pass aimed at its weakest area, named in its own review.
- At pass 12, stop and log it.

## Safety

This laptop has an i7-10750H, a GTX 1650 Ti with 4 GB, and no cooling pad. It has had a BSOD, thermal shutdowns and GPU driver resets.

- **One heavy process at a time.** Blender, POV-Ray or an ffmpeg encode: never two at once, and never inside an agent.
- **Use the guarded runners.**
  - `trip_trap/tt_blender.sh`, `tt_queue.sh` and `blender_spike/bl.sh`, all through `safe_run.ps1`, which refuses if another heavy job is running or RAM is low, runs at BelowNormal priority, and caps cores.
  - The thermal Governor in `trip_trap/src/thermal.py`.
  - The TDR back-off levels in `film/backoff.txt`.
- **Escalate the renderer only as needed.**
  - Boards and animatics: Workbench.
  - Look checks: low-sample EEVEE stills.
  - Finals only: full EEVEE.
- **Before any render longer than about 10 minutes:**
  - Check `Get-WinEvent -LogName System` for ids 41, 86, 88 and 1001.
  - Tell the user the cost.
  - Ask, unless the user said to go end-to-end for this film.
- **After a BSOD, a thermal shutdown or an Event 41:** stop and report. Never relaunch without the user's word.

## Gates before the user (added 2026-12-17)

The user is not the QA department. Before anything goes to them, it passes these gates. Each gate is one cheap spawn.

1. **QA gate (every time images go to the user).** Stills, option sheets, look-dev views, contact sheets, a cut.
   - Spawn `qa-checker` in GATE mode with the absolute paths, the shots and frames they show, and what changed and why.
   - FAIL: send the defect to its owner, fix it, then re-check. Don't show the user a known FAIL.
   - UNSURE: fix it, or show it to the user flagged as such.
   - Give the user the report path with the images.
2. **Cold read (a new cut, storyboard, or story change).**
   - Build the neutral package (`film-cold-viewer` skill, "Preparing the package") and spawn a fresh `cold-viewer`.
   - Compare its `read.md` with the bible. Every mismatch, and every kid's question the film doesn't answer on purpose, becomes a ticket before the user sees the cut.
3. **Intake (every time the user gives notes).**
   - Spawn `qa-checker` in INTAKE mode with the notes verbatim and the images they refer to.
   - Every defect note becomes a test in `production/qa/regressions.md` that fails on the rejected image.

**Routing notes to the right role first:**
- Motion or contact that keys can't fix (floats, passes through, slides, bends wrong, impossible pose): `rigger` first, then `animator`.
- A new element, or a redo after a rejection: `scout` (job A, reference pack; job B, assets), then the owner builds.
- A new character, or a character the user rejected: `puppet-maker` (with the scout's reference pack if there is one). When
  it reports, spawn `art-director` to review the turnaround and set stills against the approved puppets, then the QA gate,
  then the user. After the user approves, rig changes go to `rigger`, keys to `animator`.
- "eta?", slow renders, crashes: run `python -I trip_trap/build/status.py <run dir>` once `pipeline-td` has written it; spawn `pipeline-td` for profiling, speed-ups, batch plans and TDR analysis.

**Guards.** `cold-viewer` runs under `.claude/hooks/cold_guard.py`: it may read only `production/cold/` and its own skill, and write only `production/cold/`. `puppet-maker` runs under `.claude/hooks/puppet_guard.py`: crew_guard with one door open (`bash trip_trap/puppet_render.sh turn|stills ...`, which runs its own pre-flight: one heavy job, no start after crash events, stop after two driver resets in 30 min, a cool GPU, enough RAM), and no writes to the door, the guards or the settings. Every other new role runs under `crew_guard`, like the rest of the crew.

## Calibration

Before the crew's first real film, test the critics against the user's own past verdicts. See `references/calibration.md`.

## Pre-flight and look-dev rules (from pass 18, 2026-12-16)
- Before any heavy job: >= 6 GB free RAM, no Blender, no VS Code Java language server (it respawns and takes ~4 GB), WSL/Docker closed, 0 System 41/86/88/1001 and 0 TDR events. Give a long render a background timeout of 5 h (the default kills it at 10 min). Never restart a job the low-RAM reaper stopped without the user.
- Before the full render: one still of EVERY shot with the final code; measure grass/bark/water luma (see trip_trap/production/look/lessons_2026-12-16.md).
- Agents prepare patches while a render runs and apply them only when the Producer says "go".
- Water/land options: gallery mode (TT_WATERGALLERY x TT_WATERCAM) for side-by-side sheets.
