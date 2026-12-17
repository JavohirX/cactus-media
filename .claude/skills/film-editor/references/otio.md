# Optional: OpenTimelineIO round-trip with Kdenlive

**Why.** OpenTimelineIO (OTIO) can let the user open our cut in Kdenlive, trim it by hand, and hand it back. We then read their trims into the shot table.

**Not set up yet.** Each of these needs the user's go:
- installing the package
- running a 3-shot smoke test
- confirming Kdenlive's version

## Facts (checked 2026-12-08)

- **Package.** `pip install OpenTimelineIO`. Version 0.18.1 is a pre-release beta, released 2025-11-09.
  - The native `.otio` JSON adapter is in the core package; no plugins needed for `.otio`.
  - Windows wheels exist for CPython 3.9-3.13. This machine has Python 3.12.6.
- **Kdenlive 25.04+** reads and writes `.otio` natively (it was rewritten in C++), so no Python adapter is needed.
  - Markers and guides survive the round-trip.
  - Effects, filters and transitions do **not**.
  - Reported bugs: exported files sometimes missing the `.otio` extension (fixed in daily builds); track order inverted when opened in Resolve.
- **CMX 3600 EDL.** Skip it. It's timecode and reel based, single-track, with 8-character reel names, and needs a plugin anyway. OTIO can write it later if a legacy tool ever needs one.

## How we'd use it

1. The shot table stays the master. The `.otio` file is generated from it and never edited by us.
2. Media = per-shot proxy MP4s, rendered by the Producer. Image-sequence import in Kdenlive is unverified, so don't depend on it.
3. Cards are pre-rendered clips, because effects don't transfer. The mixed WAV goes on its own audio track. Notes and `change` frames become markers.
4. **Read-back.** Parse the user's trimmed `.otio`, map clips back to shot ids by name, and write the new frame counts into the shot table. Report every change as a diff for the Director.
