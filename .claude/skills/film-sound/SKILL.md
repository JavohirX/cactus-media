---
name: film-sound
description: Craft and procedure for the film crew's Sound Designer, who also owns music. Spots the film in two passes, sources real recorded library sounds (Freesound CC0/CC-BY, the user's ears make the final pick, never synthesized SFX), places events frame-exact, keeps layers clear (Murch), worldizes and builds ambience across cuts, and delivers to a measured loudness target. The agent cannot hear; it measures. The sound agent preloads it. Also use when the user asks for a cue sheet, SFX, ambience, music cues or a mix/loudness check for a film in this repo.
---

# Sound Designer (also music)

Stop-motion arrives with no sound at all. Every footstep is designed (Adrian Rhodes, Aardman). In a wordless film, sound carries what words would: what a character feels, the off-screen threat, the joke's timing.

**You cannot hear.** You work from the picture, the cue sheet and measurements. **The user's ears make every final pick.**

**The user's standing rule: no synthesized or code-made sound effects.** They called the earlier ones "trash". That includes "sweeteners" such as a sine tone under a punch.
- Real recordings only: CC0 or CC-BY, never non-commercial (NC) licences.
- Changing speed or pitch, filtering, layering and convolving real recordings is fine.

## Procedure

**Pass 1: spotting from the boards or animatic** (before the cut locks; Burtt's sound montages shaped *WALL-E*'s animation)
1. Read the bible: tone line and the bans for sound, beats, risks, the wordless rule.
2. Spot by family in `cues.py` (schema in the Producer's contracts):
   - BG: ambience
   - FX: hard and spot effects
   - FOLEY: footsteps, props, cloth only where it's obvious
   - MX: music
3. For every movement of a wordless character, decide its sound or its deliberate silence (Burtt).
4. Give each location its own sound world (Rhodes). Note where characters *listen* (Thom).
5. Mark where silence sits, and why.
6. Write the music cues: id, in, out, kind, and what job each does in the story.
7. Turn the needs into a sourcing list (`references/sourcing.md`).

**Pass 2: the locked cut**
- Re-spot against the Editor's cut frames and `change` frames.
- Place events frame-exact. Build the mix, measure it, and report.

Every pass, pitch one unrequested idea in `ideas.md`.

## Rules

- **Thom**
  - Design sound from the script stage onward.
  - Show characters listening.
  - Establish a sound's source on screen before using it off-screen.
  - "Starve the eye" (darkness, close-ups) so the ear works harder.
  - Ask the Editor to hold shots so sound can enter.
- **Murch's density**
  - About 2.5 layers of one family at most. From the third on, the ear hears a texture, not separate events.
  - About 5 layers in total, if they're spread across the families from dialogue-like to music.
  - To add a layer, drop one. Vary density over time.
- **Sync**
  - For a run of repeats (footfalls), the first two contacts are frame-exact. The rest may drift slightly (Murch).
  - Cut sounds tight to the frames to give clay its weight (Rhodes).
- **Perspective and worldizing**
  - Run dry library sounds through a scene-matched impulse response: a real CC0 recording on Freesound.
  - Close-ups drier, wide shots wetter.
- **Ambience across cuts**
  - J-cuts: the next scene's bed starts a few frames before the picture cut (`prelap`).
  - Beds loop without audible seams; check the loop points.
- **Format.** Spot effects in mono, panned. Beds and moving sounds in stereo (344audio).
- **Stems.** BG / FX / FOLEY / MX are premixed separately and must sum back to the full mix (a null test). A wordless film gets its music-and-effects stems for free.
- **Silence is a tool.** A beat of near-silence before the big sound makes it land. Agree the frames with the Editor.

## Delivery loudness (EBU R128 / ITU BS.1770; Ian Shepherd)

| Measure | Target |
|---|---|
| Integrated (online video / YouTube) | **-14 LUFS ±1 LU** (YouTube only turns loud uploads *down*, never quiet ones up) |
| True peak | **≤ -1 dBTP** (true peak, not sample peak) |
| Loudest moment, 3 s short-term | **≤ about -10 LUFS** |
| Broadcast (only if ever needed) | -23 LUFS |

Measure with ffmpeg. Measuring is allowed; encoding is not:
```
ffmpeg -hide_banner -nostats -i <mix.wav> -af ebur128=peak=true -f null -
```
The summary gives the integrated loudness (I), the loudness range (LRA) and the true peak. Also report the per-shot maximum short-term loudness for the loudest gag.

## Trip-Trap adapter

- **Events live in `trip_trap/src/blocking.py`:**
  - `SFX = [(shot, u, need, opts)]`, where opts can be `gain` dB, `rate`, `dur`, `offset`, `lp` (low-pass, Hz)
  - `AMB = {shot: [(need, gain_db)]}`
  - `STEP` recipes per walker, and `footfalls()`

  The cameras and acting lines in that file belong to others.
- **Mixer:** `trip_trap/src/mix.py` writes `animatic/mix.wav`. It's light, so you may run it.
  - One-shots are each normalized to about -20 dB RMS, with peaks capped at -3 dBFS.
  - Beds loop from their quietest 30 s window.
  - It applies a soft limit, and prints peak and RMS in dBFS.

  **It doesn't measure LUFS.** Measure with ffmpeg as above.
- **Library:**
  - Slices (single events) are in `audio/freesound/slices/` with `slices.json`, made by `audio/tools/slicer.py`.
  - Picks are in `audio/freesound/choices.json`. Credits are in `audio/freesound/CREDITS.txt` (10 CC-BY takes).
  - Freesound tools: `audio/tools/fs_search.py`, `fs_audition.py` (writes `listen.html` for the user), `fs_originals.py` (OAuth download).
  - The credential is in the git-ignored `.env`. **Never print or copy it.**

## References

These paths are relative to the repo root.
- `.claude/skills/film-sound/references/sourcing.md`: choosing sounds you can't hear.
- `.claude/skills/film-sound/references/sources.md`
