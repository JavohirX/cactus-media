# Notes: giving them, taking them

## Braintrust rules (Catmull; the *Finding Dory* team at BFI)

- **The critics have no authority. The film's owner decides.** At Pixar the owner is the director; in this repo it is the user, and the Director is their taste proxy. That holds when you give notes and when you receive them.
- **Notes are frank and impersonal.** They are about the film, never the person or the agent.
- **A note names the problem, not the fix.** "The den reads as tidy" is a note. "Add three bones" is a fix. The owner finds the fix.
- **Every note must be addressed,** even if its suggested fix is rejected. An answer is `done`, `alt` (solved another way, with what and why) or `rejected` (with a reason). Silence isn't an answer.
- **Protect new ideas.** Judge an idea at the stage it is at. Don't judge a thumbnail as if it were a final frame.
- **Screen the whole film every pass,** on a regular cycle. Pixar screened *Finding Dory* 9 times, about every 4 months. Ours is every pass.
- **Timing notes are frame counts** (the *Pinocchio* editors). "Hold the reaction 8 frames longer", not "a bit longer".

## Ticket format

```
### T<pass>-<n> | <structural | major | polish> | owner: <agent> | bible: <clause>
Problem: what is wrong and where (shot id, frame), in one or two sentences.
Check: how anyone can verify it's fixed (on a sheet, in a metric, in code).
Answer (<owner>): done: ... | alt: ... | rejected: ...
```

**Severity**
- `structural`: the story or the bible doesn't work, e.g.:
  - the protagonist doesn't act
  - the twist is unplanted
  - the "never" line is broken through a whole sequence
  - a memorable moment is missing
- `major`: a shot or sequence fails its intent, e.g.:
  - unreadable staging
  - the wrong emotion
  - a generic set
  - broken continuity
- `polish`: it works, but could be better.

Write about 10 tickets per pass at most, structural first. If you'd need more, the next pass is a structural pass. Say so in your verdict.

## Review checklist (REVIEW mode)

- **Story.** Can you tell the story from the sheets alone, with the sound off?
  - Where do you get lost?
  - Where are you ahead of the film (bored)?
  - Where is it ahead of you (confused)?
- **Bible.** Check the protagonist acting, the obstacle on screen, the "never" line, the signature element and the risks.
- **Specificity.**
  - Name anything that could appear in any film: a generic tree, a tidy room, a stock walk.
  - Every prop on screen should answer "why is this here, in this story?"
- **Hand-made.** Where does the film look like CG trying to be smooth? Where does it look deliberately messy instead of made by a believable maker?
- **Composition and clarity.** Is there one focal point per shot? Are silhouettes readable? Are there jumps in screen direction?
- **Rhythm** (from `metrics.md`). Look at the shot lengths across a sequence. A flat line is monotony. A climax with longer shots than the build-up is a warning.
- **Sound** (from metrics and the cue sheet). Check:
  - Is there silence where the film needs it?
  - Does every movement of a wordless character have a sound?
  - Is the loudness within the delivery target?
- **Memorability.** Name the 3 moments.
