# Film crew plan: six role agents + a Producer

Status: BUILT on 2026-12-08, with nothing tested by a live agent yet. The plan was written after opening every source in `docs/roles.txt`.

**Changed 2026-12-17: the Director no longer decides.**
- **What changed:** the user makes every creative call. The Director is now their taste proxy: it pitches, predicts the user's pick, learns from each verdict, and only recommends a stop.
- **Where to look:** the "Taste choices" section of `.claude/skills/film-producer/SKILL.md`, and `docs/crew-calibration.md` for the scoreboard.
- **Old wording:** lines below that say "the Director decides" describe the original plan.
- **New support roles:** qa-checker, cold-viewer, rigger, scout, pipeline-td and puppet-maker.

**What's built**
- Skills: `.claude/skills/film-*`.
- Agents: `.claude/agents/*.md`.
- The guard: `.claude/hooks/crew_guard.py`.

**Changes made while building**
- The guard blocks *every* .sh/.ps1/.bat/.cmd script, because the repo has about 60 runners.
- Held-out calibration items C5 and C6 go to the director only.
- `mix.py` levels by RMS. It never measures LUFS.

**Next:** build-order step 1, the concept test in `crew_tests/concept_01/`.

## Summary

- **What we build.** Six project skills (`.claude/skills/film-<role>/`) hold the craft. Six thin agent files (`.claude/agents/<role>.md`) preload one skill each and set tools, model and memory. One hub skill, `film-producer`, runs in the main session and drives the loop.
- **What each skill holds.** Three layers:
  1. **Craft rules**: distilled from the vetted sources, paraphrased, each tagged with its source.
  2. **Pipeline adapter**: our real files, functions and numbers.
  3. **Rubric**: mechanical checks the role runs on its own work and on the frames.
- **The Director leads.** It writes the film bible, rules on every idea and note, and decides when to stop: no fewer than 4 passes, no more than 12. Boldness comes from process, because sampling settings can't be changed.
- **We calibrate before trusting.** Each critic is tested blind on material the user already judged: Trip-Trap v1, the den rounds, the goat eyes. It must catch the user's own notes without being told what they were.
- **The roles' knowledge comes from three places:**
  - the vetted sources from `roles.txt` (section 1a)
  - a vetted studio layer: first-hand texts from the *Fantastic Mr. Fox* / *Isle of Dogs* crew, Laika, Aardman and Pixar, plus Randy Thom, Murch and Burtt on sound (section 1b)
  - the user's own validated lessons, already in memory (sets need soul, no synthesized SFX)

## 1. Knowledge sources

### 1a. What `docs/roles.txt` gave us

Every source was opened by an agent or by me. Verdicts:
- **CORE**: build the skill on it.
- **FLOOR**: on-demand reference, loaded only when needed.
- **DROP**: not used.

**Claim accuracy.** Most of the document's specific claims held. The ones that did not:

| Source | Problem |
|---|---|
| The Book of Shaders | The color-filter and LUT chapters the document cites were never written. |
| StudioBinder show-bible article | Says nothing about tone. |
| soundand.design | The visible index has no masking essays. |
| Storyflow | Its "8-column standard" is not what its own table uses. |
| faller-audio | Has no worldizing. |
| Fourwind (Medium), Reddit | Unreachable. |

**The floobynooby PDFs.** These only failed over https: the certificate has expired. I fetched them over plain http and read them. The lens table and the other claims are accurate.

| Role | CORE | FLOOR | DROP |
|---|---|---|---|
| Director | WeClickk treatment guide (the short, almost wordless sample with a "never" tone line) | Cinequill logline guide (via its index), ScreenWeaver always/never list, Script Reader Pro ("write the bible in the film's voice") | TV-bible collections (ShowBibles, NoFilmSchool, ShoreScripts, Reddit), StudioBinder bible pages |
| Storyboard | floobynooby **CG Boarding** (lens table verified: 20-35 mm standard, 40-60 close-ups and over-the-shoulder, 100+ telescope POV, under 20 wide or confined and never past 12-14), **Intro to Storyboarding** (focal hierarchy, camera height = importance, shot size = emotional distance, 180° with 3 characters, staging, thumbnails, a 10-question self-check), **Axis Line + Storyboard Tips** (180° by frame sides, six ways to cross), Incredibles / Iron Giant essays (angle = power, flat = funny, motivate cuts) | Ron Doucet cheat sheet (shot, angle and move vocabulary), Storyflow ID scheme | SetHero, StudioBinder shot/composition pages, deadlines PDF (keep only "about 1 panel per second") |
| Art Director | **Brejon CG Cinematography** Ch6, Ch7, Ch8, Ch8.5, Ch2 color + Ch3 Gestalt, **Manifesto Dream** color-script procedure | PBR Guide (albedo ranges only), Ciechanowski Lights & Shadows, set dressing finds: Sculpey "lived-in miniatures", Smith & Worch "What happened here?" (GDC), ASC on lighting *Wallace & Gromit* | Book of Shaders, Ciechanowski Color Spaces, Brink Helsinki, Baianat |
| Animator | **Lasseter 1987** "Principles of Traditional Animation Applied to 3D Computer Animation" (legitimate copy on a UC Irvine course page; ACM opened its pre-2000 archive in 2022). It has 11 principles with 3D-specific advice, plus a head-turn table mapping inbetween count to meaning | easings.net (Penner formulas, the same family as Blender's interpolation modes; the site's code is GPL, so we port the math, not the code), MDN easing pages (cubic-bezier = one Bezier key segment; `steps()` = the formal model of twos and holds; `linear()` holds and dips) | Stanford CS248 deck (thin restatement of Lasseter, no IK/skinning), MIT 6.837 Lec06 (a skinning lecture: only 2 principle slides, so the claim was false), three.js manual + issue #9506 (one rule kept, see Animator) |
| Editor | **Creativehut** (Murch weights 51/23/10/7/5/4, cut on the change, before/after cut = suspense/revelation), **StudioBinder continuity** (180°, 30°, match on action, eyeline) | StudioBinder Rule of Six (eye trace), Mooiev (timing-test protocol, review without music), OTIO + CMX adapter docs | Boords, OTIO landing page, Metavert, v0.15 CMX page |
| Sound | **vinc.ai** (Murch's two-and-a-half, sync the first two, stems by family, worldizing with a CC0 impulse response, J-cut perspective), **EBU R128** via Wikipedia + Ian Shepherd (-14 LUFS integrated for YouTube, true peak ≤ -1 dBTP, short-term ≤ -10 LUFS) | soundclass spotting (two passes, cue columns), 344audio (sync tone, delivery format, mono spot / stereo beds) | Fourwind (unreachable), faller-audio, soundand.design, ASCAP (irrelevant for CC0/CC-BY) |

**Where my early guesses were wrong.** I had dismissed several sources by name, and they turned out to matter:
- WeClickk is the best Director source.
- The floobynooby intro PDF is the best storyboard checklist.
- vinc.ai is the best sound source.
- OpenTimelineIO is worth having: Kdenlive 25.04 reads and writes `.otio` natively, and OTIO has wheels for our Python 3.12.
- The Three.js interpolation issue describes a real weakness in our own `kit.chan()` (section 3, Animator).

### 1b. Studio layer (beyond `roles.txt`)

All of these are first-hand: interviews with, or essays by, the people who did the work. Every page was opened.

| Source | Whose knowledge | Roles | Verdict |
|---|---|---|---|
| Cartoon Brew, Nelson Lowry on *Missing Link* | production designer of *Fantastic Mr. Fox* and Laika films | Art, Storyboard | CORE |
| motionpictures.org, Paul Harrod on *Isle of Dogs* | Wes Anderson's production designer | Art, Storyboard | CORE |
| American Cinematographer, *Isle of Dogs* | Tristan Oliver, director of photography (DP) on *Fantastic Mr. Fox* + *Isle of Dogs* | Art (light), Storyboard (lens) | CORE |
| American Cinematographer, *Wallace & Gromit: Vengeance Most Fowl* | Dave Alex Riddett, Aardman DP | Art, Animator | CORE |
| Cartoon Brew, Mark Waring | animation director on *Isle of Dogs*, animation supervisor on *Fox* | Animator | CORE |
| Den of Geek, the *Fantastic Mr. Fox* animators and puppet makers | Biddle, McKinnon, Gent | Animator, Director | CORE |
| Rotten Tomatoes, Wes Anderson on *Fox* | Wes Anderson | Director, Art | CORE |
| BFI, Henry Selick | Selick (*Coraline*) | Director, Animator | CORE |
| Animation Art Conservation, Ralph Eggleston | Pixar's color-script originator | Art | CORE |
| Open Culture, Emma Coats' 22 rules | ex-Pixar story artist (her own list) | Director, Storyboard | CORE (checklist) |
| First Round (Catmull talk) + BFI (*Finding Dory* team) | Ed Catmull, Andrew Stanton | Director + all critics | CORE |
| filmsound.org, Randy Thom "Designing a Movie for Sound" | Skywalker Sound | Sound, Director, Editor, Storyboard | CORE |
| Transom, Walter Murch "Womb Tone" + "Dense Clarity" | Murch, his own essays | Sound, Editor | CORE |
| designingsound.org, Ben Burtt on *WALL-E* | Burtt | Sound | CORE |
| A Sound Effect, Adrian Rhodes on *Early Man* | Aardman sound designer | Sound | CORE |
| Boris FX "Art of the Cut", *Guillermo del Toro's Pinocchio* | editors Schretzmann & Klein | Editor, Storyboard | CORE |
| Wikipedia, 12 principles | *The Illusion of Life*, page-cited | Animator | FLOOR |
| UT Austin wiki, Rule of Six | Murch, reproduced | Editor | FLOOR |

**Not openly available.** These are the real references, all paywalled books:
- *The Illusion of Life*
- *The Animator's Survival Kit*
- *Cracking Animation* (Aardman)
- *Creativity, Inc.*
- *In the Blink of an Eye*
- *The Art of Fantastic Mr. Fox*
- *The Art of Pixar: The Complete Color Scripts*
- Susannah Shaw's *Stop Motion*

**Fetching problems.** Blender Studio's pipeline docs and the Pixar in a Box pages refused automated fetching. They may open in a browser. Two pirated-looking copies (a Priebe book PDF and a reposted NYT article) were avoided.

## 2. Architecture

```
.claude/
  skills/
    film-producer/      SKILL.md + references/ (loop, contracts, safety, folder layout)
    film-director/      SKILL.md + references/ (bible template, short-film story, boldness, notes, stop rule)
    film-storyboard/    SKILL.md + references/ (lens & camera, composition, continuity/180, shot schema)
    film-art-director/  SKILL.md + references/ (lighting, color script, set dressing, materials)
    film-animator/      SKILL.md + references/ (principles, timing on twos, easing, wordless acting)
    film-editor/        SKILL.md + references/ (cutting rules, pacing proxies, OTIO)
    film-sound/         SKILL.md + references/ (spotting, loudness, picking sounds unheard, cartoon sound)
  agents/
    director.md  storyboard.md  art-director.md  animator.md  editor.md  sound.md
  agent-memory/<agent>/MEMORY.md   (taste the user confirmed, kept across films)
```

**Agent frontmatter.** These fields are confirmed in the Claude Code docs: `skills: [film-<role>]` (preloaded), `model`, `effort`, `memory: project`, `tools`. Nesting is off (`disallowedTools: Agent`): only the Producer spawns agents.

**Skill size.** Each SKILL.md stays under 500 lines, per the docs. Long material goes in `references/`, so a lighting page loads only when lighting is the task.

**Agents never render.** Following the PC rules (one heavy job at a time, guarded scripts, thermal governor), role agents never start Blender, POV-Ray or an ffmpeg encode. They write render requests. The Producer runs them one at a time through the existing guards and hands back frames and contact sheets. Light measurement is allowed: Python frame stats, ffmpeg `ebur128` loudness.

**Images.** Agents can read PNGs, but large images are downscaled. Contact sheets therefore come one sequence at a time, at a size where faces still read.

### Production folder per film

```
<film>/production/
  bible.md          Director. Versioned (v1, v2 ...). Only the approved version is binding.
  look.md           Art Director, with color_script.png
  shots.py          Storyboard + Editor: ids, durations, cameras. The single source of shot ids.
  acting.py         Animator: per-shot poses and keys
  cues.py           Sound: spotting, events, beds, music cues
  ideas.md          Idea box: every pitch and the Director's verdict
  notes/pass_NN.md  Notes as tickets: problem, owner, severity, check, bible clause
  dailies/pass_NN/  Contact sheets and measurements
  log.md            Pass log, cost per pass, stop reason
```

**One writer per file.** In Trip-Trap, `blocking.py` holds the shot list, cameras, acting and sound events all in one file. For a new film, the Producer scaffolds separate files, and `blocking.py` becomes a thin importer. Agents edit only their own files. A change someone else owns goes in as a ticket.

## 3. The six roles

Each role below lists its knowledge (rules extracted from section 1a), its studio layer (section 1b), its adapter (our code) and its checks.

### Director (also writer; final say)
- **Owns:** `bible.md`, the idea-box verdicts, the notes, the stop decision.
- **Bible rules** (WeClickk, Cinequill, ScreenWeaver):
  - Logline: protagonist plus trait, incident, want, cost. Never give away the twist.
  - Tone line in the form "A and B, never C". Every department names one choice it bans.
  - Craft words instead of adjectives.
  - One signature element.
  - Length matches runtime; present tense; a handful of agreeing references.
  - Always/never list. Secrets the audience never sees.
  - Every promise must be feasible on the laptop.
- **Bible-vs-cut check, every pass:** does the declared protagonist act on screen? Does the declared obstacle actually appear?
- **Boldness by process.** Sampling knobs are not exposed, so boldness has to come from method:
  1. **Obvious-version tax.** Write the predictable version of each beat first, then rule it out.
  2. **Generate, then judge.** These are separate steps, so ideas are not criticized while they are being produced.
  3. **Three pitches at concept stage.** Three Director runs in parallel, each with a different provocation (invert the expected tone; cut what everyone expects; a stylistic constraint). A fourth run merges the best.
  4. **Risk budget.** At least one deliberate swing per act, written in the bible. It can only be removed with a written reason.
  5. **Idea box.** Every role must pitch one idea it wasn't asked for. The Director answers yes, yes-and, or no with a reason tied to the theme. "No" can't mean "unsafe".
  6. **Memorability test.** Each pass names 3 moments a viewer would remember a week later. Fewer than 3 means a structural note.
  7. **Style overrides.** The always/never list beats craft defaults. Our FMF look *wants* centred symmetry, profile shots and flat sideways trucks, which the storyboard sources tell you to avoid. If the bible doesn't say so, agents will "fix" the style away.
- **Notes as tickets (Braintrust rules).**
  - Critics have no authority; the Director decides.
  - Notes are frank, impersonal and about the film.
  - A note states the problem, not the fix.
  - Every note is *addressed*: accepted, solved another way, or rejected with a reason. None is silently dropped.
  - Each note carries a severity (structural / major / polish), an owner, a check that proves it is done, and the bible clause it serves.
  - Screen the whole film every pass. Beloved material that doesn't serve the story gets cut. Stanton's team cut a two-year storyline from *Finding Dory*.
- **Studio layer for the Director:**
  - Coats: know the ending first; discard your first ideas; coincidence may get characters into trouble, never out; find the most economical telling.
  - Anderson: pick a few signature constraints and hold them at a cost. Every built prop is a chance for a joke or a character note. Fix problems by adding a shot, ending one early or using sound, not by redoing everything.
  - Selick: "how perfect is too perfect?" This is the same lesson as the user's "too perfect, it's an ogre" den note.
- **Memory:** taste the user has confirmed. For example the set-dressing rules from Trip-Trap, the ban on code-made SFX, "eyes are weird" fixes.

### Storyboard Artist (also camera)
- **Owns:** shot ids, first durations, the camera per shot (position, target, lens mm, f-stop, move), and boards. Boards are grey-box Workbench renders made by the Producer through `animatic_bl.py`.
- **Lens table** (CG Boarding, verified) on Blender's 36 mm sensor: 20-35 mm standard, 40-60 mm close-ups and over-the-shoulder, 100 mm+ only for telescope or binocular POV, under 20 mm for wide establishing shots or tight spaces, never wide on close-ups unless the moment is paranoid or dreamlike. Our current cameras run 28-48 mm.
- **Composition** (Intro PDF):
  - One primary focal point, with secondary and tertiary ones supporting it.
  - In a wide shot the focal point is the face; in a close-up, the eyes.
  - Focal points on the thirds, or dead centre on purpose.
  - Contrast pulls the eye.
  - Foreground / midground / background, plus overlap.
  - Horizon line = camera height. Slightly above a character makes them smaller; slightly below makes them stronger.
  - Never two things of equal importance in one frame.
- **Shot choice:** wide = emotionally distant, close = feeling. Angle sets power (Incredibles). Flat framing for comedy, angled for tension.
- **Continuity:** the 180° rule by frame sides. Who is on screen left must look screen right to see the other (Axis Line). There are six legitimate ways to cross. Motivate cuts by eyeline, movement, or an exit or entrance.
- **Camera moves** use exact terms: pan, tilt, truck, dolly, boom/crane, orbit. A "nodal" sideways track looks flat in 3D unless the bible wants flat.
- **Checks computed from camera transforms:**
  - side of the action line (cross-product sign)
  - 30° between consecutive shots of the same subject
  - camera height versus the character's eye height
  - projected focal point versus the thirds points
- **Self-review:** the PDF's 10 key questions (story point, best angle, depth, profile/flat, silhouette, symmetry, coming toward or going away from camera, angle variety, interesting shapes, reused compositions). The bible's overrides apply.
- **Studio layer:**
  - **Lenses (Tristan Oliver).** On *Fox* and *Isle of Dogs* the default lens was **20 mm, with 28 mm for close-ups**. That is far wider than the generic 40-60 mm close-up rule. The generic table is the default; the bible's style choice overrides it. Our FMF-style films should test wide lenses, because our cameras currently sit at 28-48 mm. One caveat: the mm values depend on their camera's sensor size, so we match field of view, not the raw number.
  - **Lowry.** Lock the lens and set depth in boards before the set is built, then build and dress only what the lens sees.
  - **Thom.** Show characters listening, which the troll's ear trumpet already does, and stage so sound has room.

### Art Director (also lighting, color script, set dressing)
- **Owns:** `look.md`, the color script, the materials (`tmats.py`, `setmats.py`), the set builders (`set3.py`, `mill_geo.py`), the lights in `film_bl.py`, and the grade in `post_film.py`.
- **Lighting** (Brejon):
  - One leading source.
  - The focal point holds the frame's highest local contrast.
  - Depth layers separated by exposure and colour temperature.
  - Vignette done with light, not only in post.
  - One hue per light direction.
  - Cold volume against a warm sun.
  - The warm-edge and top-light recipes as starting values.
  - Physical falloff. Every fill has a source.
  - Character checks: no harsh shadows, no flat light, no split face, a highlight in the eye.
  - Relight per shot. Layout before lighting.
- **Colour script** (Manifesto Dream):
  - 6-12 beats, each beat's function written without colour words.
  - Approve grayscale value thumbnails first.
  - Keep value headroom for the climax.
  - Establish a temperature rule before breaking it.
  - Judge the whole strip at once.
- **Set dressing.** These sources are partial. They are the user's proven rules (memory: sets need soul) plus Sculpey plus Smith & Worch:
  - A believable maker and one material logic.
  - The inhabitant decided first.
  - One showstopper, one quieter supporting piece, 2-3 extras.
  - Every prop answers "why is this here in this story?" and links into a chain of events.
  - Age carried by surfaces, not clutter.
  - Negative space. Objects nudged off-square.
- **Studio layer (fills the set-dressing gap):**
  - **Lowry:** about 3 colors per location, built out from its local color, so the set stays quieter than the characters. Speckle large surfaces so they read under one light.
  - **Oliver and Anderson:** the set dressing carries the color and the light stays neutral. *Fox* used an autumn palette with almost no blue or green. Practical lights are warm tungsten. Eye lights are tiny and near the lens.
  - **Harrod:** zone a big set by material and color so each area reads at a glance. Scale props to the character's head. Cheat scale openly and use forced perspective.
  - **Anderson:** every prop is built, so each one must say something or carry a joke. Use found materials: towelling for grass, cotton for smoke.
  - **Eggleston:**
    - Build the world from the character outward.
    - Saturation follows the emotional arc, and one hue is reserved for one meaning (green = hope in *WALL-E*).
    - Detail goes where the action is and simplifies with distance. Use fewer, bigger signs.
    - Reuse minor sets with new dressing and light.
  - **Riddett (Aardman):** light at puppet scale with small, shaped spots. Keep the flicker and the quirks.
- **Materials:** albedo kept within about 0.03-0.9 (PBR Guide). Felt, wool and clay need sheen, translucency and subsurface notes from the Blender Principled BSDF manual.
- **Checks:**
  - albedo-pass range
  - percentage of clipped pixels
  - focal-region contrast against the rest of the frame
  - mean luminance per beat across the strip
  - a blurred grayscale thumbnail read
  - per-light solo renders, as render requests

### Animator
- **Owns:** `acting.py` (the per-shot keys), puppet poses, and `check_troll.py`-style collision checks.
- **Rules (Lasseter):**
  - Weight lives in spacing, not in poses.
  - Slow in and out means bunching drawings near the extremes.
  - Anticipation: a counter-move before every significant action. More anticipation lets the main action be faster.
  - Overlap and follow-through: parts don't start or stop together. Appendages lag in proportion to their weight.
  - Arcs. Keep the path separate from the timing, so retiming doesn't flatten it.
  - Layering: animate the root first, then outward along the hierarchy.
  - Secondary action happens before or after the main move, never on the same frames.
  - One idea at a time, readable in silhouette. No "twins" (left and right matching in value and timing).
- **Timing as numbers:**
  - **Head-turn table:**

    | Inbetweens | Reads as |
    |---|---|
    | 0 | hit by a huge force |
    | 1 | hit by a brick |
    | 2 | nervous twitch |
    | 4 | a crisp order |
    | 6 | sees something wanted |
    | 9 | appraising |
    | 10 | stretching a sore muscle |

    On twos, n inbetweens = 2(n+1) frames.
  - Penner "back" overshoots by 10%, peaking at about 58% of the interval.
  - An in-out cubic over 12 drawings barely moves in its first two, so it reads as a hold. Use it only on purpose.
- **What's wrong in our code.** `kit.chan()` (`trip_trap/src/kit.py:20`) has only lin, cubic in, cubic out, smoothstep and step, eased per segment.
  - With the default `io`, every key is a dead stop.
  - With `o`, speed jumps at each key.
  - It has no overshoot and no curve that keeps moving through a key.

  This is the issue #9506 point (one steady derivative beats a patchwork of eased pieces) and Lasseter's "ease only at real extremes".
- **Planned `kit.chan()` upgrades:**
  - A continuous-tangent "flow" kind (Catmull-Rom/Hermite) for breakdowns.
  - Penner back and elastic kinds, for overshoot and settle.
  - A clamp option so smooth curves don't push contacts through the floor.
  - A moving-hold helper.
  - One global `f - f % 2` quantize for twos. Mixing ones and twos makes puppets jitter.
- **Studio layer (the FMF look itself):**
  - **Waring:** Anderson wanted the film to read clearly as stop-frame, not CG. Mostly on twos, with the fur "boil" kept. Drive incidental motion from one "key" element.
  - **The *Fox* crew:** about 4 s of animation per animator per day. Anderson cut blinks, so the eyelid opening carries the expression. He wanted rougher 1930s energy over polish.
  - **Waring again:** a small mouth set of about 12-14 shapes, snapped between.
  - **Selick:** stop-motion that looks like CG has no reason to exist.
- **The tension to manage.** The `kit.chan()` upgrades below exist to make *deliberate* motion possible: overshoot, settle, and moving through a key instead of dead-stopping. They are not meant to make it CG-smooth. Twos, holds and hand-made roughness stay. The bible states how rough.
- **Review without playback** (the sources give none, so we build them):
  - spacing charts and motion-trail overlays per part
  - per-channel velocity plots
  - a silhouette sheet of key poses
- **Automatic checks:** floor penetration (the existing collision checks), twins, every part reversing on the same frame, keys with zero velocity that aren't marked as extremes, and strobing (on twos, a part moves farther per drawing than its own size).
- **Gaps:** frame counts for takes, holds and settles; wordless acting (eye darts, blinks, the beat before an action); comedy timing; when to use ones vs twos in stop-motion. The real references are paywalled books: Williams' *Animator's Survival Kit*, Whitaker & Halas' *Timing for Animation*, *The Illusion of Life*. The studio layer may fill part of this.

### Editor
- **Owns:** durations and order in `shots.py` (shared with the Storyboard Artist; the Editor has the last word on timing), transitions, cards, and the cut.
- **Rules** (Creativehut, StudioBinder):
  - Murch's order: emotion > story > rhythm > eye trace > 2D screen direction > 3D space. Sacrifice from the bottom.
  - Cut on the frame where something changes. Store `change_frame` per shot.
  - Cutting before an action completes gives suspense; cutting after gives revelation.
  - Reactions carry meaning.
  - The 180° and 30° rules. Match on action. Eyeline match. Eye trace across the cut.
- **Process** (Mooiev): the timing-test protocol, which varies one shot at a time and logs specific questions, not "feels off". Judge pacing without music first. One shot id everywhere.
- **Pacing proxies,** because the Editor can't watch in real time:
  - a shot-length plot
  - average shot length per sequence
  - first-frame/last-frame pairs at each cut
  - a motion-energy score per shot
- **Handles:** render a few extra frames past each cut, so trims don't need re-renders.
- **Studio layer (the *Pinocchio* editors, Thom, the Cinemontage editors):**
  - Stop-motion gets one take per shot, so the animatic must be near-final before the expensive renders. *Pinocchio*'s reels took about 12 months to lock.
  - Keep the reels *tighter* than the final, because animated shots grow.
  - Notes come as frame counts.
  - Hold shots after the action so sound can enter.
  - The editor tells the story artists which shots are missing.
- **OTIO:** an optional export of `shots.py` to `.otio` that the user can open in Kdenlive 25.04+, trim, and read back. Needs a 3-shot smoke test first. CMX 3600 is skipped.

### Sound Designer (also music)
- **Owns:** `cues.py` (spotting, events, beds, music cues), `mix.py`, the picks in `audio/freesound/`, and the CC-BY credits.
- **Rules** (vinc.ai, R128 sources, soundclass):
  - Two spotting passes: the boards, then the locked cut.
  - Stems: BG / FX / FOLEY / MX. They must sum back to the full mix.
  - Two-and-a-half: three or more simultaneous sounds of one family are heard as a texture.
  - Frame-exact sync on the first two of a repeated sound.
  - Worldizing with a CC0 impulse response, wetter on wide shots.
  - J-cut ambience: the next scene's sound starts before the cut.
  - Mono for spot effects, stereo for beds.
- **Delivery:** -14 LUFS integrated, ±1 LU, true peak ≤ -1 dBTP, loudest moment ≤ -10 LUFS short-term. Our `mix.py` levels by RMS (each take about -20 dB RMS, peaks capped at -3 dBFS) and never measures LUFS. The film's integrated loudness is unknown. If it sits well below -14 LUFS, it will play quieter than its neighbours on YouTube, because YouTube only turns loud uploads down. Measure it first.
- **The agent cannot hear.** It shortlists sounds by descriptors (length, attack, spectral centre, noise floor, clipping, tags and ratings). **The user's ears make the final pick.** No synthesized sweeteners: 344audio's "sine under the punch" tip is excluded by the user's rule.
- **Studio layer:**
  - **Thom:** design the sound from the script stage. Show characters listening. Establish a sound's source on screen before using it off-screen. "Starve the eye" (darkness, close-ups) so the ear works harder.
  - **Murch (his own essays):** about 2.5 layers of one kind of sound, or about 5 if they are spread from dialogue to music. To add a layer, drop one. Vary density over time.
  - **Burtt (*WALL-E*):** for a wordless character, every movement gets a sound. Animators worked to his sound montages, which argues for spotting pass 1 at the animatic stage.
  - **Rhodes (Aardman, *Early Man*):**
    - Stop-motion has no production sound, so every footstep is designed.
    - Cut sounds tight to the frames to give clay its weight.
    - Cloth sounds only where they're obvious.
    - Each location gets its own sound world.

## 4. The iteration loop

| Pass | Who | Output | Cost |
|---|---|---|---|
| 0 Concept | 3 Director pitches → Director merge | bible v1, logline, never-line, risk budget | text only |
| 1 Look + boards | Art Director, Storyboard | look.md, color script, shot list, cameras, grey-box boards | Workbench stills |
| 2 Animatic | Editor, Sound (spotting pass 1) | timed animatic, cue sheet v1 | Workbench render ≈ 15 min / 3 min of film |
| 3+ Blocking / look | Animator, Art Director | keys, key frames in EEVEE at low resolution | per-shot test frames |
| Final | Producer (render), Sound (pass 2 + mix), Editor | film | the long guarded render |

**What happens each pass:**
1. The makers deliver.
2. The Producer runs the renders and measurements, one at a time.
3. A **fresh Director** reviews the contact sheets and measurements against the bible.
4. Notes go out as tickets.
5. Only the owners of those tickets are spawned. A lighting note doesn't wake the Animator.

**Stop rule.** The Director decides, within these bounds:
- At least 4 passes and at most 12.
- The cheap passes (0-2) may repeat, up to about 6 in total. There are only 2-3 expensive render passes.
- Default to stopping after two passes in a row that produce only polish notes.
- The Director writes the reason for stopping in `log.md`.

**Safety.** All renders go through the existing guards (`safe_run.ps1` / `tt_queue.sh`, thermal governor, TDR back-off). A crash means stop and report, never an automatic relaunch.

**Rough token cost.** These are estimates to be measured in `log.md`:
- A research-style spawn here cost 65-100k tokens.
- A pass with a Director review and 2-3 makers is probably 150-300k.
- A film of 8-10 passes is probably 1.5-3M.

The levers: spawn only ticket owners, keep one critic per pass, keep contact sheets small, and put the cheaper model on the mechanical roles.

## 5. Calibration: test the critics on the user's own past notes

These are the user's recorded verdicts. The critics see the material without being told the verdict:

| Material on disk | The user's verdict |
|---|---|
| Trip-Trap v1 (`film/trip_trap_v1.mp4`, `film/frames_v1/`) | "generic, no soul" (the sets) |
| den test frames `film/test7`-`test16` | "too perfect, it's an ogre" → "deliberately bad, intentional chaos" → "inside looks art deco", "bridge too perfect" |
| goat eyes v1 (`look/goat_big`) | "its eyes are weird" |
| old ogre troll | rejected, Bog Gourmand chosen from 3 sketches |

A critic passes if it raises most of these on its own, with no hints. If it misses them, we fix the skill before using it on a new film.

## 6. Build order

1. `film-producer`: the folder layout, contracts, ticket format and render-request flow.
2. `film-director` plus its agent. Test it with a text-only concept pass on a 30-second idea.
3. `film-art-director`. Calibrate it on v1 and the den rounds.
4. `film-storyboard`. Run the 180°/30°/thirds checks on Trip-Trap's existing cameras.
5. `film-editor`: pacing proxies on the Trip-Trap animatic, plus the OTIO smoke test if Kdenlive is installed.
6. `film-animator`, plus the `kit.chan()` upgrades. Test that old shots render identically when the new kinds are unused.
7. `film-sound`: measure the current mix against R128 and build the descriptor shortlist.
8. Pilot. My recommendation is a fresh 30-60 s short using the full loop. The other option is a bounded 1-2 pass review of Trip-Trap's set-3 test frames before its final render.

## 7. Open decisions for the user

1. **Pilot.** A fresh 30-60 s short, or a short review pass on Trip-Trap first?
2. **Models.** My suggestion: Director and Art Director on the strongest model (taste, images); Storyboard, Editor, Animator and Sound on Sonnet.
3. **Delivery loudness.** -14 LUFS for YouTube, or keep the current quieter level?
4. **Kdenlive.** Is it installed? That decides the OTIO round-trip.
5. **Agent memory.** `project` scope is committed to the private repo. `local` scope is git-ignored.
6. **Lens convention for the FMF look.** Keep the generic table (40-60 mm close-ups), or test Tristan Oliver's wide practice? Matched by field of view, that's about 20 mm default and 28 mm close-ups. I'd run a 3-frame comparison on Trip-Trap.
