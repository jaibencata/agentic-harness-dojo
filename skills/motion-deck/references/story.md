# Story: from sources to an outline

A deck fails on its story long before it fails on motion. Known failure modes for AI-drafted talks:

- a first run 60% over the time slot;
- weak transitions between beats;
- too much text per slide.

This page prevents all three.

## 1. Facts first: `facts.json`

Read the sources once, end to end. Then write one entry per fact you might show:

```json
{ "id": "merged-week", "value": 74, "says": "pull requests merged this week",
  "source": "notes/week-12.md:14 and :31 (36 Monday + 38 Thursday)", "tag": "INFERRED" }
```

- **Tags:**
  - `STATED`: the source says it in those words or numbers;
  - `INFERRED`: you worked it out from sources (say how in `source`);
  - `ASSUMED`: no source. Avoid this on slides; if one must appear, say "assumed" on the slide.
- **Sources** are `file:line` for local files, or URL plus the date you read it.
- **Counts you compute** (lines in a file, items with a label) are INFERRED, with the command that produced them.
- **Leave out** a fact you can't source. A talk with five true numbers beats one with ten guessed ones.
- **Every number on a slide** comes from `facts.json` and repeats its source in a `.src` line.

## 2. Time and size

Budget about 45 seconds a slide, plus about 5 seconds a step. A slide with 9 steps is a 1.5-minute slide. That formula is the rule; the table is its answer at the top of each row:

| Talk length | Slides | Steps (clicks) in all | Top of the row |
| --- | --- | --- | --- |
| 5 min (lightning) | 5–6 | up to 6 | 6 × 45 s + 6 × 5 s = 5.0 min |
| 10–12 min | 11–13 | up to 25 | 13 × 45 s + 25 × 5 s = 11.8 min |
| 20 min | 20–23 | up to 33 | 23 × 45 s + 33 × 5 s = 20.0 min |

Put the total in the outline, and check it before building. When nobody gave a length, assume 12 minutes, and say so.

## 3. The arc

Pick one shape and name its acts. Each act becomes a `data-section`, gets a world, and gets one signature moment.

**Explain a system** (how something works and why it is good):

1. *Hook:* the claim, and why the audience should care.
2. *Problem:* what goes wrong without it, with a real example.
3. *How it works:* the parts, then the loop or pipeline. This is the signature diagram.
4. *Proof:* numbers from this week or this run, plus one real artefact (a file, a log, a review finding).
5. *What's next, and the ask.*

**Project story:** situation, complication, what we did, result in numbers, lesson.

**Launch or proposal:** the world today, the shift, the product or plan, evidence it works, the ask.

**Lessons learned:** what we expected, what happened, three lessons each with proof, what we changed.

## 4. Slides

- **The headline is the claim, in 10 words or fewer.** "Every change gets a second reviewer" beats "Review process".
- **One idea per slide.** If a slide needs two headlines, it is two slides.
- **Visible words:** about 40 at most per slide; the check warns past 70 across all steps.
- **Body text supports the claim with one fact.** The rest goes in the speaker notes.
- **Pick the pattern from the content,** not from variety for its own sake (see `patterns.md`):
  - a process becomes a ring or pipeline;
  - a comparison becomes a dot table or bars;
  - a pile of evidence becomes windows;
  - a sequence of points becomes steps or a swap.
- **One signature moment per act:** the slide the audience will remember. Make it a widget or a multi-step build, and keep the slides around it quieter.

## 5. Writing: plain, specific, no slogans

The deck should read like an engineer's design review, not a launch video. Every line on a slide states something the audience could check.

- **Say what it is and what it does,** with the number when there is one. Write "A nightly job rebuilds the search index at 02:00", not "An index that never sleeps".
- **Headlines are statements in sentence case.** No closing period on a phrase, and one line where it fits.
- **A subtitle or lead adds one fact:** the scope, the period, the source, or what changed. It doesn't summarise the talk in three beats.
- **The accent marks the one phrase that matters,** on about a third of the slides at most. A two-colour headline on every slide reads as a template; the check warns past 40%.
- **No slogans or rhythm devices:**
  - rhetorical triplets ("how it works, how it fails, and how we fixed it");
  - verb lists as copy ("Plan, build, test, ship");
  - "X, not Y" taglines;
  - a punchy pair of fragments on every slide ("It scales. It never sleeps.");
  - metaphors and personification ("listens to the codebase", "keeps the lights on");
  - sentimental tags ("while you sleep", "all yours").
- **No hype words and no em dashes on slides.** Hype words include unlock, seamless, supercharge, empower, journey, delve, game-changer and magic. The check warns on them.
- **Keep compounds and IDs on one line.** If "PR-1042" or "12-minute" would break across a line, reword it or give it room.

Before and after, for example:

| Before | After |
| --- | --- |
| A pipeline that never sleeps. | How the nightly build stays green |
| How it works, how it fails, and how we fixed it. | A nightly job builds every service at 02:00. It runs 640 tests and opens a ticket for each failure. |
| Plan, build, test, ship. Every night, while you sleep. | Four stages run unattended every night. A failed test is retried once before anyone is paged. |
| 640 tests run. Most never fail. | 640 tests run. 24 failed last night. |
| Three decisions, all yours. | Three open decisions |

The speaker notes can be conversational. The slides stay plain.

## 6. Speaker notes and transitions

Every slide gets `<aside class="notes">`, 40 to 90 words:

1. **The bridge:** one sentence that links the last slide to this one ("So that's what the build runs. Now, what happens when a test fails?"). The presenter window shows it first, and it is what fixes weak transitions.
2. What to say, in the speaker's own register.
3. For steps, what to say on each click ("Click: Test. Say: 640 tests…").

## 7. The outline file

Write `outline.md` in the deck folder before building (`templates/outline.md`). It has three parts:

- a table with one row per slide: act, id, claim (headline), pattern, motion, steps, facts used, seconds;
- the total time;
- one line per act naming its world and its signature moment.

Read it out loud in your head. If it doesn't flow as a story, fix the outline, not the slides.
