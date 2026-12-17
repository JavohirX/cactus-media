# Production file formats

Every agent reads and writes these formats. Keep them plain and easy to diff.

## brief.md (Producer)

```
# Brief: <working title>   <date>
Request: <the user's words, quoted>
Length: <seconds>   Renderer: <Blender EEVEE | POV-Ray>   Resolution: <e.g. 1280x720>
Style: <e.g. stop-motion, Fantastic Mr. Fox look, on twos>
Reuse: <puppets, sets, tools we already have>
Constraints: <PC limits, render budget, no synthesized SFX, licenses CC0/CC-BY only>
User's must-haves / must-nots: <...>
```

## bible.md (Director)

The template and its rules are in `.claude/skills/film-director/references/bible-craft.md`. The header line carries the version and status:
`# <Title>: bible v3 (approved 2026-12-10)`.

The crew works only from the approved version.

## shots.py (Storyboard writes; the Editor has the last word on timing)

Plain Python. No `bpy`, so the animatic, the renderer and the checks all import the same numbers.

```python
FPS = 24
SCENES = {  # the action line per scene: two world points; the camera side is "L" or "R" of P->Q
    "bank": dict(P=(-4.6, 0.0), Q=(6.0, 0.0), side="R"),
}
SHOTS = [
    dict(id="A1", scene="bank", frames=168,          # even number: we animate on twos
         intent="Before: three hungry goats, one last tuft",
         size="WS", angle="eye", lens=28, fstop=5.6,  # lens in mm on Blender's 36 mm sensor
         cam=((-1.5, -12.5, 3.15), (-1.5, 0.0, 2.55)),  # (position, target), world metres
         move=None,                                    # or dict(kind="dolly", keys=[(0, pos), (96, pos)])
         focal="big goat's head, upper-left third",
         change=None,                                  # frame inside the shot where something changes (cut point)
         cut="post",                                   # pre = cut before the action completes (suspense); post = after (reveal)
         trans="cut", handles=8, card=None,
         notes=""),
]
```

- **Ids** are scene letter plus number (`A1`, `A2`). An inserted shot becomes `A2a`. Ids never get renumbered.
- **Sizes:** `EWS WS FS MS MCU CU ECU`, plus `OTS`, `POV` and `INSERT`.
- **Angles:** `eye`, `up` (camera below the eyes), `down`, `worm`, `bird`, `dutch`.

## acting.py (Animator)

One function per shot, `act_<ID>(u)`, returning the puppet states for shot-local frame `u`. Each sets channels with `kit.chan` / `kit.osc`.

Keep a comment block over each function with:
- the thought before the action
- the key poses
- the timing in drawings

## cues.py (Sound)

```python
SFX = [dict(shot="C1", u=12, need="hoof_wood", fam="FOLEY", gain=-6, opts={"rate": 1.0, "lp": None},
            why="first hoof on the bridge: frame-exact")]
AMB = {"A1": [dict(need="wind_grass", gain=-24, prelap=12)]}   # prelap = frames before the cut (J-cut)
MUSIC = [dict(id="M1", start=("A1", 0), end=("A5", 96), kind="score", function="hunger theme, sparse")]
```

- `fam` (the sound's family) is one of `BG FX FOLEY MX`.
- Every `need` maps to a picked library file in the sound manifest.

## ideas.md (everyone pitches; only the Director gives verdicts)

```
### I07 | from: sound | pass 2
Pitch: the troll's stomach answers each goat's rumble, an octave lower
Verdict (director, pass 2): yes-and: make it the cue that wakes him in C2
```

The verdict is one of: `yes`, `yes-and: <build>`, or `no: <reason tied to the theme>`. "Too risky" is not a reason.

## notes/pass_NN.md (the Director writes tickets; owners write the answers)

```
### T03-04 | major | owner: art-director | bible: Tone "never sweet"
Problem: B1 reads as a tidy cottage; nothing says a toad cook built it.
Check: on the B1 sheet, three props each answer "why is this here?" for the Gourmand; no identical repeats.
Answer (art-director): done: <what changed, file:line> | alt: <other fix + why> | rejected: <reason>
```

- **Severity:**
  - `structural`: the story or the bible is broken.
  - `major`: a shot or sequence fails its intent.
  - `polish`: it works and could be better.
- **Check** must be something someone can verify on a sheet, in a metric, or in code.

## requests/pass_NN.md (agents file; the Producer runs)

```
- [ ] R03-01 | by: storyboard | shots: A1-A5 | frames: in,mid,out | engine: workbench | res: 854x462 | why: boards
- [ ] R03-02 | by: art-director | shot: B1 | frame: mid | engine: eevee | samples: 16 | lights: solo key | why: key too flat?
- [ ] R03-03 | by: sound | measure: animatic/mix.wav | why: loudness
```

The Producer ticks each request when it's done and adds the output path.

## dailies/pass_NN/metrics.md (Producer)

Include:
- shot lengths, and the average shot length per sequence
- cut list with first/last frame pairs
- camera checks (180°, 30°, thirds, camera height vs eye)
- motion checks (collisions, twins, strobing)
- loudness: integrated LUFS, true peak, maximum short-term
- render minutes and peak GPU temperature

## log.md (Producer)

```
## Pass 03: blocking (2026-12-10)
- spawned: director 61k, animator 48k, art-director 70k (tokens from task notifications)
- renders: R03-01..R03-06, 14 min, GPU max 63 C, 0 TDR
- director: CONTINUE: pass 4 = acting on chapter 2 + den light
```
