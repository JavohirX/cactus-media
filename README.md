# cactus-media

**Animated short films written as code.** No animation software, no keyframe editor, no generative video models.
A Python "dope sheet" says what the characters do at every frame, the [POV-Ray](https://www.povray.org/) ray tracer
draws it from the command line, a little Python post-processing adds depth of field and bloom, and `ffmpeg` makes the video.

![Bloop looks at a flower that grew while he slept](docs/images/the_seed_frame.jpg)

*A frame from **The Seed** (30 s). Everything you see (the character, the grass, the cel shading, the ink outlines) is computed from
a few thousand lines of POV-Ray scene description and Python.*

---

## The films

| Film | Length | What it is | Folder | Video |
|---|---|---|---|---|
| **Bloop's Morning Hop** | 10 s | First demo: cel shading with *no light source at all*. | [`cartoon.pov`](cartoon.pov) | [Release](https://github.com/JavohirX/cactus-media/releases/tag/v1.0) |
| **The Seed** | 30 s | Bloop plants a seed. First film with a full dope sheet, depth of field and bloom. | [`short/`](short/) | [Release](https://github.com/JavohirX/cactus-media/releases/tag/v1.0) |
| **Not Yet** | 60 s | Bloop plants a seed and can't wait. A new character (Sol the snail), colour script from morning to sunset. | [`not_yet/`](not_yet/) | [Release](https://github.com/JavohirX/cactus-media/releases/tag/v1.0) |
| **Not Yet, in clay** | 60 s | *Experiment:* the same animation re-skinned as stop-motion claymation in Blender. | [`blender_spike/`](blender_spike/) | work in progress |
| Aero | 3 s | Frutiger-Aero style test scene. Written, not rendered yet. | [`aero.pov`](aero.pov) | - |

The mp4 files are attached to the **v1.0 release** rather than committed. Git is a bad place for 60 MB videos.

<details>
<summary>More stills (click to expand)</summary>

**Not Yet**: one frame every 2.5 s, morning to sunset
![Contact sheet of Not Yet](docs/images/not_yet_sheet.jpg)

**Bloop's Morning Hop**
<br><img src="docs/images/bloop_cartoon_sheet.jpg" width="420" alt="Contact sheet of the 10 second cartoon">

</details>

---

## How a film is made

The key idea: **a film is data, not a project file.** The animation lives in plain text that you can read, diff and `git blame`.

```mermaid
flowchart LR
    A["anim.py<br/>dope sheet (Python)"] -- "one .inc file per frame" --> B["film.pov<br/>scene + cel shading"]
    B -- "colour pass" --> C["frames_color/"]
    B -- "depth pass<br/>(only where there is DOF)" --> D["frames_depth/"]
    C --> E["post.py<br/>depth of field, bloom,<br/>grain, title"]
    D --> E
    E --> F["frames_final/"]
    F -- ffmpeg --> G(["film.mp4"])
```

### 1. The dope sheet: `anim.py`

Every animatable thing is a **channel**: a number that changes over time (`sq` = squash, `leanf` = lean forward, `footr` = right foot raised ...).
You write keys with a time, a value and an easing curve. This is a real, trimmed excerpt: Bloop gets bored, taps his foot three times, then sighs.

```python
expr(13.08, 'bored', 0.35, e='io')
for tp in (13.25, 13.58, 13.92):                    # foot taps x3
    C['footr'].to(tp, tp + 0.08, 1.0, 'o3')         # foot up, fast
    C['footr'].to(tp + 0.08, tp + 0.25, 0.0, 'i2')  # foot down, accelerating
dart(14.25, 0.45, 0.05)                             # eyes to camera first...
turn(14.42, 14.75, -58, 'io')                       # ...then body into the lens
C['sq'].to(15.17, 15.42, 0.09, 'io')                # inhale
C['sq'].to(15.42, 15.83, -0.20, 'o3')               # big sigh: deflate
C['perk'].to(15.42, 15.83, -0.8, 'io')              # antenna droops
```

Running `python anim.py` samples all channels at every frame and writes **one tiny POV-Ray include per frame** (`anim/f0300.inc`, 80 lines like
`#declare A_BLINK = 0.000000;`). Some classic animation principles are baked in: characters move **on twos** (a new pose every 2nd frame, so 12 poses per second
at 24 fps), the camera moves on ones, every move eases (anticipation, fast action, settle), and springs give the antenna and arms
follow-through. The full storyboard and the "contract" between the dope sheet and the scene is in [`not_yet/STORYBOARD.md`](not_yet/STORYBOARD.md).

### 2. The scene: `film.pov`

For each frame POV-Ray runs `film.pov`, which `#include`s that frame's `.inc` and reads the numbers back as `A_SQ`, `A_LEANF`, ...
The scene builds Bloop from primitives (spheres, cones, CSG) and poses him from the channels. The look comes from three tricks:

- **Cel shading from a real light.** A near-zero `brilliance` (0.001) turns POV-Ray's smooth diffuse falloff into a hard lit/unlit step, so you get two-tone shading *and* real cast shadows.
  (The very first cartoon, [`cartoon.pov`](cartoon.pov), goes further and uses no lights at all: a `slope` pattern makes the bands, and `emission` keeps colours flat.)
- **Ink outlines from the `aoi` pattern.** "Angle of incidence" is large where a surface turns away from the eye, so painting it black there gives a clean outline with zero extra geometry.
- **A second pass for depth.** With `Declare=PASS=1` the same scene renders every surface white seen through black fog. The result is a 16-bit **depth image** (a z-buffer made out of fog).

### 3. Post-processing: `post.py`

POV-Ray can't give a believable camera blur cheaply, so it's done afterwards. `post.py` reads the colour frame, the depth frame and `anim/post.json`
(per-frame focus distance, aperture, fade) and adds depth of field (blurred in layers so the sharp character never bleeds into the backdrop), bloom,
vignette, animated film grain, and the fade-in / title card.

### 4. The video

`ffmpeg` turns `frames_final/f0001.png ...` into an H.264 mp4. Every stage is **resumable**: `render_range.sh` only re-renders frames that are missing or older than the scene file
or their `.inc`, so you can fix shot C and redo only shot C.

---

## Repo map

```
cactus-media/
├── build_povray.sh      build the headless POV-Ray 3.8 under Cygwin (2 fixes included, see below)
├── render.sh            ini -> frames -> mp4, for the simple scenes
├── cartoon.pov / .ini   "Bloop's Morning Hop" (10 s), the first demo
├── aero.pov / render.ini / test.ini    Frutiger Aero test scene
│
├── short/               THE SEED (30 s, 1080p): anim.py, film.pov, post.py, render_*.sh
├── not_yet/             NOT YET (60 s): the same engine, grown up
│   ├── STORYBOARD.md    shots A-J, cast, and the dope-sheet <-> scene contract
│   ├── anim.py          the dope sheet
│   ├── film.pov / .ini  the scene (read the header comment first)
│   ├── post.py          depth of field, bloom, grain, title
│   ├── render_range.sh  resumable POV-Ray runner (colour or depth pass)
│   ├── render_final.ps1 whole pipeline: colour -> depth -> post -> ffmpeg
│   ├── test_frames.txt  frames to spot-check; tools/test.cmd renders them small -> contact sheet
│   └── reference/       how shots were written in The Seed (a style reference)
│
├── blender_spike/       EXPERIMENT: render the same dope sheet in Blender (see below)
├── docs/images/         the stills in this README
└── .gitignore           what is *not* here, and why, is documented inside it
```

**What is deliberately not in the repo:** POV-Ray's source and the compiled binary, a portable Blender, every rendered frame (gigabytes), the generated `anim/` folders,
logs, and the mp4s. All of it can be recreated from what *is* here. See the comments in [`.gitignore`](.gitignore).

---

## Try it

> Built and tested on **Windows 11 + Cygwin (GCC 14)**, POV-Ray 3.8.0-beta.2, Python 3.12, ffmpeg 7.1.1.
> Linux/macOS should work too, since POV-Ray builds natively there and the Python is portable, but the helper scripts are Windows/Cygwin-flavoured (see [Rough edges](#rough-edges)).

### 0. Prerequisites

- **Cygwin** with `gcc-g++`, `make`, `libboost-devel`, `zlib-devel`, `libpng-devel`, `libjpeg-devel`, `libtiff-devel`
- **Python 3.12** and `pip install -r requirements.txt`
- **ffmpeg** on your `PATH`

### 1. Get and build POV-Ray (about 18 minutes)

Download `povunix-v3.8.0-beta.2-src.tar.gz` from the
[POV-Ray v3.8.0-beta.2 release](https://github.com/POV-Ray/povray/releases/tag/v3.8.0-beta.2) and unpack it to
`src/povunix-v3.8.0-beta.2-src/`. Then, from a Cygwin shell:

```bash
bash build_povray.sh      # installs a headless povray into ./povray-cli
```

Why a script and not just `./configure && make`? Two things break on Cygwin with a modern compiler, and the script fixes both:

1. `syspovconfig.h` has an `#error` for Cygwin. The script swaps it for the generic POSIX settings plus two SIMD macros.
2. `configure` adds `-ffast-math`. With GCC 14 that breaks POV-Ray's use of infinity (`HUGE_VAL`) as a "not set" marker. Every ray misses and the default camera
   is rejected with *"Viewing angle has to be smaller than 180"*. The script strips the flag.

### 2. See a picture in seconds

From the repo root in a Cygwin shell, render one small, un-antialiased frame from the middle of the 10 s cartoon (frame 120 of 240):

```bash
mkdir -p preview
povray-cli/bin/povray cartoon.ini +W640 +H360 -A +SF120 +EF120 +Opreview/hop \
      +Lpovray-cli/share/povray-3.8/include -V
```

A PNG appears in `preview/` after a few seconds. If you see Bloop on a hill, the whole toolchain works.

### 3. Render a whole film

The 10-second cartoon (240 frames, about 6 minutes on a laptop) with the simple wrapper, from a Cygwin shell:

```bash
bash render.sh cartoon.ini frames_cartoon 24 bloop_cartoon.mp4
```

The 60-second **Not Yet** (1,440 frames, roughly 1.5 to 2 hours at 720p on an i7 laptop). These are Windows commands, run in PowerShell from the repo root:

```powershell
cd not_yet
python anim.py                                                  # 1. dope sheet -> anim/f0001.inc ... f1440.inc + post.json
.\tools\test.cmd                                                # 2. optional: 24 small test frames -> preview/sheet.png
powershell -ExecutionPolicy Bypass -File .\render_final.ps1     # 3. colour -> depth -> post -> ..\not_yet.mp4  (resumable)
```

Step 3 runs POV-Ray (through Cygwin) as two halves in parallel at below-normal priority, so the machine stays usable. If it is interrupted, run it again and it continues.
`film.ini` renders 1280x720; add `+W1920 +H1080` for 1080p, but expect it to take several times longer (about 9 hours on the author's laptop).

### Where to start reading

1. [`not_yet/STORYBOARD.md`](not_yet/STORYBOARD.md): the story, the cast, and what each channel means.
2. The header comment of [`not_yet/film.pov`](not_yet/film.pov) and then the `Bloop` macro.
3. [`not_yet/anim.py`](not_yet/anim.py), starting at `# ---- SHOT C`.
4. [`not_yet/post.py`](not_yet/post.py): short, and the depth-of-field idea is easy to follow.

---

## The Blender experiment (`blender_spike/`)

**Question:** can the *same* dope sheet drive a different renderer? **Answer:** yes. `scene.py` reads the same `anim/fNNNN.inc` channel files and rebuilds the world, Bloop's rig,
and the toon materials in headless Blender 4.5 (EEVEE). On a test shot it matches POV-Ray to a mean colour error of 3.3/255 and renders about 4x faster.

![Blender port: shot C, frame by frame](docs/images/blender_port_sheet.jpg)

*Shot C of Not Yet, rendered by the Blender port (every 6th frame).*

On top of that sits a **clay mode** (`STYLE=clay`): Principled-BSDF clay with fingerprint bump, a soft sun, shallow depth of field, and *stop-motion cadence*
(poses held for 2 frames, with the surface noise re-seeded per pose so it "boils" like real clay). The recipe, the numbers, and the pitfalls found along the way are documented in the file headers
of `scene.py`, `dressing.py` and the `mod_*.py` modules.

Setup in short. Download the pinned [Blender 4.5.17 (Windows x64 zip, ~400 MB)](https://download.blender.org/release/Blender4.5/blender-4.5.17-windows-x64.zip)
with the resumable, checksum-verifying downloader, unpack it, and generate the channel files Blender reads:

```powershell
python blender_spike/pdl.py https://download.blender.org/release/Blender4.5/blender-4.5.17-windows-x64.zip `
       blender_spike/_dl/blender-4.5.17-windows-x64.zip `
       282b9bfc14065d6341c0d70d83992f80bde09d99e0099bff260c94bbec93803d
python blender_spike/unpack_blender.py       # -> blender_spike/blender/blender.exe
python not_yet/anim.py                       # Blender reads not_yet/anim/fNNNN.inc
```

> **Heads-up:** this is a research spike, not a polished tool. The modules for props, plant, and the snail are first drafts, and clay mode has been checked by eye on a few shots rather than frame by frame.
> `blender_spike/safe_run.ps1` / `bl.sh` exist because an earlier unguarded run froze a laptop. They refuse to start a second heavy job, cap CPU, and stop if RAM runs low. Use them.

---

## The film crew: Claude Code agents (`.claude/`)

Later films (*Trip-Trap*, a stop-motion Billy Goats Gruff in Blender, still in production and not in this repo yet) are made
with a **crew of [Claude Code](https://code.claude.com) subagents**, one per film role. Each role is a skill (the craft and the procedure)
plus an agent file (model, tools, memory, and a guard hook):

| Role | Agent | What it does |
|---|---|---|
| Producer | the main session ([`film-producer`](.claude/skills/film-producer/SKILL.md)) | schedules, spawns, renders, measures, logs; makes no creative calls |
| Director | `director` | concept, bible, notes on dailies, the stop decision |
| Storyboard / camera | `storyboard` | shot list, exact cameras, composition and continuity checks |
| Art Director | `art-director` | look bible, colour script, materials, lights, set dressing |
| Landscape Designer | `landscape-designer` | terrain, river, banks, water, plants as one place |
| Animator | `animator` | acting and timing for rigid-part puppets, keyed in Python on twos |
| Editor | `editor` | animatic, cut, pacing without playback |
| Sound | `sound` | spotting, real recorded library sounds (picked by ear), mix to a loudness target |
| QA / continuity | `qa-checker` | every past note from the user becomes a regression test; the gate before the user |
| Cold viewer | `cold-viewer` | sees only the frames, never the bible, and says what it understood |
| Rigger | `rigger` | joints, IK, contact, attachments, collisions; proves fixes with numbers |
| Scout | `scout` | reference packs and licensed CC0 assets with a traffic budget |
| Pipeline TD | `pipeline-td` | render speed, stability, crash analysis, ETAs |
| **Puppet Maker** | `puppet-maker` | designs and builds a character puppet, judged in real renders after every change |

**Safety is in hooks, not in prompts.** Role agents can't start Blender, POV-Ray or ffmpeg ([`crew_guard.py`](.claude/hooks/crew_guard.py));
the main session renders through guarded scripts (one heavy job at a time, RAM watchdog, low priority, 4 cores), because unguarded
renders froze and crashed the laptop this was made on. The cold viewer may only read its own package ([`cold_guard.py`](.claude/hooks/cold_guard.py)).

### The puppet maker

![The wolf puppet: standing, sitting, head](docs/images/puppet_maker_wolf_turnaround.jpg)

*Trip-Trap's monster, a wolf gone to seed living under the bridge. Four takes were rejected (two sculpts judged from dot previews,
a downloaded game model, the same model with fangs). Take five was approved. It was built from the ground up in the film's own
puppet language, from a design written in shape terms, and judged in a real EEVEE turnaround after every change.*

![The wolf in his camp under the bridge](docs/images/puppet_maker_wolf_camp.jpg)

The `puppet-maker` agent turns that method into a role ([skill](.claude/skills/film-puppet-maker/SKILL.md), [agent](.claude/agents/puppet-maker.md)):
design sheet → bare silhouette rounds (~30 s each) → fur and material rounds → placed and measured in the set → art-director
review → QA gate → the user. It is the only crew role allowed to render, and only through one door,
[`trip_trap/puppet_render.sh`](trip_trap/puppet_render.sh). The door runs a pre-flight first ([`puppet_preflight.ps1`](trip_trap/puppet_preflight.ps1)):
no other heavy job, no recent crash events, at most one GPU driver reset in 30 minutes, a cool GPU, enough free RAM.
Its own hook, [`puppet_guard.py`](.claude/hooks/puppet_guard.py), blocks every other way to start Blender and any write to the guards.

| File | What |
|---|---|
| [`trip_trap/src/puppet_kit.py`](trip_trap/src/puppet_kit.py) | the kit: geometry, fur, rig (2-bone IK), common parts (eyes, lids, teeth), posing, cache, `report` and `fingerprint` |
| [`trip_trap/src/puppet_bl.py`](trip_trap/src/puppet_bl.py) | builds any kit puppet in Blender, one object per rig key; `apply(pose, variant)` |
| [`trip_trap/src/look_puppet.py`](trip_trap/src/look_puppet.py) | the turnaround stage (paper sweep, three lights) |
| [`trip_trap/src/wolfp.py`](trip_trap/src/wolfp.py), [`wolf_mats.py`](trip_trap/src/wolf_mats.py) | the worked example: the wolf, ~493k fur strands, sacking vest, rig with stand and sit poses |
| [`trip_trap/production/lair_camp/wolf_design.md`](trip_trap/production/lair_camp/wolf_design.md) | its design sheet and iteration log |
| [`one_too_many/src/sq.py`](one_too_many/src/sq.py) | the SDF modelling, star mesher and fur grower underneath |

Try it (Windows, Blender 4.5 at `blender_spike/blender/`, Python with numpy and scipy):

```bash
python -I trip_trap/src/wolfp.py --nofur                                  # build the parts, print box + feet height
bash trip_trap/puppet_render.sh turn wolfp D:/tmp/wolf --pose sit --nofur  # ~30 s turnaround
```

The agents are tuned to this repo (paths, the Trip-Trap file layout, the user's past notes as test cases). Copy `.claude/` into
another project as a starting point, not as a drop-in. Subagents and their hooks load when a Claude Code session starts.

---

## Rough edges

Being straight about what a newcomer will hit:

- **Hard-coded paths.** Most `.sh` / `.ps1` / `.cmd` files assume the repo lives at `D:\source\pov-ray` (`/cygdrive/d/source/pov-ray` in Cygwin),
  Cygwin is at `C:\cygwin64`, and `render.sh` points at one specific ffmpeg folder. Search for `source/pov-ray` and `cygwin64` and edit. Turning these into one config variable is an easy first contribution.
- **The films are silent.** No music or sound effects yet.
- **Known animation flaws:** in *The Seed*, Bloop shows his back for a moment on two hops; in *Not Yet* a few mid-hop frames in shot E do the same, and the "ear to the ground" beat reads weakly.
- **`aero.pov`** targets POV-Ray 3.7 and has never been rendered.
- The Blender port needs a GPU for its speed. Without one, POV-Ray is the way.

## How this was made

The scenes and scripts were written together with AI coding assistants (Claude Code, and Gemini for part of *Not Yet*), working from the storyboard and iterating on rendered contact sheets.
No generative image or video model produced any picture: every frame is ray-traced (or rasterised in Blender) from the code in this repo.

## License and credits

The code and scene files in this repository are released under the [MIT License](LICENSE).

[POV-Ray](https://www.povray.org/) (AGPL-3.0) and [Blender](https://www.blender.org/) (GPL) are separate programs by their own authors and are **not** included here. You download them as described above.
The Blender scripts import Blender's Python API (`bpy`), so remember that Blender's own licence applies to Blender itself.
