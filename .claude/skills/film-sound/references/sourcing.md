# Choosing sounds you can't hear

You shortlist by data; the user decides by ear. No source covers this, so it's our own procedure, shaped by what already worked on Trip-Trap.

## 1. Needs list

One row per need. Each row has:
- the need id (e.g. `hoof_wood`)
- what is making the sound, and on what surface
- perspective (close or distant)
- family (BG / FX / FOLEY / MX)
- how many takes (variety for repeats)
- the length needed

**Cartoon vs naturalistic.** The bible's tone decides. The FMF / Aardman approach is real recordings, chosen and cut for character and weight, not cartoon "boings", unless the bible asks for them.

## 2. Search (Freesound API, with the user's credential, through audio/tools/)

- **Filter:** CC0 or CC-BY licence only; duration within range; prefer higher ratings and download counts.
- **Rank** by descriptors from the API or measured on previews:
  - **Duration.** One-shots should be short.
  - **Attack.** Fast for impacts and steps; slow for beds.
  - **Spectral centroid.** Bright vs dark, matched to the source: a big goat on old stones should be dark.
  - **Noise floor.** A quiet tail for one-shots.
  - **No clipping.**
  - **Event count.** A single hit; files with several hits get sliced by `slicer.py`.
- **Keep 3-6 candidates per need** for the user.

## 3. The user auditions (fs_audition.py writes listen.html)

- The user keeps one or more per need. **Only their picks enter the mix.**
- A need with no keeper goes back on the list with a note on what to change. Never fill it with a synthesized stand-in.

## 4. Originals and credits

- Download originals for the keepers (`fs_originals.py`).
- Record per file: source URL, author, licence, hash.
- Every CC-BY file gets a line in `CREDITS.txt`, and in the film's end credits card.

## Measurable checks on a placed event

- **Onset alignment.** The onset (the first sample above -30 dB relative to the event's peak) lands on the intended frame: ±1 frame for the first two of a series, ±2 after that.
- **Masking.** A spot effect and a bed shouldn't share their strongest band. Compare their spectra over the event window. If they collide, carve a few dB out of the bed's band at that moment.
- **Seams.** At loop points and splices, check for a jump in level or a click: the largest sample jump at the seam against the local RMS.
