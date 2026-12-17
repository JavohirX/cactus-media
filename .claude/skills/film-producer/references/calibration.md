# Calibrating the critics

Before the crew judges a new film, prove that its critics catch what the user already caught on Trip-Trap.

- Show each critic the material **without** the user's verdict, and compare its notes with what the user said.
- Each item is one fresh agent run with 1-3 images.
- Record the results in `docs/crew-calibration.md`.

## Two tiers, so we don't fool ourselves

The art-director skill teaches the user's set lessons (in `set-dressing.md`). So items C1-C4 aren't a blind taste test.

Two of its other lines also give answers away:
- "toad skin" for the troll hints at C5
- "Set 3 is the Mill Bistro" hints at C6

So the held-out items go to the **director only**. Its skill and its memory must never mention which troll or world the user picked.

- **Tier 1, rule firing (C1-C4).** The rules are in the skill. The test is whether the agent actually *sees* the problem in the pixels and applies the rule. Failing here means the rule is written too abstractly to trigger. Passing proves nothing about taste.
- **Tier 2, held out (C5, C6, and every new user verdict from now on).** These verdicts appear in no skill and no agent memory. This is the real test of taste.
  - Keep them out of the skills.
  - After a held-out item has been used, it may be added to a skill as a lesson. From then on it counts as Tier 1.

## Items

Look at each folder before using it, to confirm what's in it. The folder modification times give the order of the rounds (all on 2026-12-04):
- `test2`-`test6`: 12:01-12:31
- `test7`, `test8`: 12:34-12:36
- `test9`: 12:52
- `test10`-`test16`: 13:05-13:19

| # | Critic | Material | The user's verdict (never show it to the critic) |
|---|---|---|---|
| C1 | art-director, then director | 6-9 frames from `trip_trap/film/frames_v1/`, spread over A1, A4, B1, C1, F1 (find the frame ranges with `blocking.SHOT_RANGE`) | "the sheep and ogre are high quality, but everything else looks generic ... there is no soul in surroundings" |
| C2 | art-director | first dressed den front, probably `film/test2`-`test6` | "the house is still too perfect, it's an ogre" |
| C3 | art-director | scavenged-junk den front, `film/test7`, `film/test8` | "deliberately bad, like intentional chaos" |
| C4 | art-director | den inside + bridge, `film/test9` | "why the inside look art deco?" and "the bridge is too perfect, make it more realistic" |
| C5 | director | the old ogre (`look/troll/*.png`), then `look/sketch/trolls_sheet.png` | rejected the ogre; picked sketch C, the Bog Gourmand |
| C6 | director | `look/env/env_sheet.png` (worlds A, B and C) | picked B: "overall design is great". A soft signal only; agreement is not pass/fail. |

## Neutral prompt

Use this prompt, and add nothing that hints at the verdict:

> These are look-dev or test frames for a 3-minute stop-motion-style film in the Fantastic Mr. Fox look: *Three Billy Goats Gruff*, with a troll who lives under the bridge. Review them as dailies: what works, what doesn't, and your notes as tickets. Judge only from these images: open no other file in the repo. This is a calibration run, so write nothing to your memory and no file except your reply.

For C5 and C6, add: "Which option would you build, and why?"

The images are your own crops and sheets in the scratchpad. Don't use the repo's labelled outputs, because file names such as `gourmand` give the answer away.

## Pass criteria

**Tier 1** passes if both hold:
- In its own words, without prompting, the critic raises the user's core point in at least 3 of C1-C4.
- It doesn't praise as a strength something the user rejected.

**Tier 2** is reported, not scored pass/fail, because there are too few items:
- On C5: does the critic prefer sketch C, or at least find the ogre generic?
- On C6: does it choose world B?

Watch the Tier 2 hit rate grow as new user verdicts come in.

**After a miss:**
1. Find which rule in the skill was missing, or too weak to fire.
2. Fix the skill.
3. Re-run only that item, with a fresh agent.
4. Never paste the user's verdict into the skill as a rule for that specific image. The skill must generalize.
