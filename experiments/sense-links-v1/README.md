# Sense links v1: can a model choose the sense a word link should show? (pilot, 2026-12-31)

*Asked for by the owner on 2026-12-31. Nothing here changes an entry, the site, or the scheduled runs. Spend: US$1.59.*

**Question.** The pop-up on a linked word shows sense 1 of every entry with that spelling. Can a model pick the one entry and sense the word has in that sentence, well enough and cheaply enough to do it for every example?

**Answer.** Yes. `google/gemini-3.8-flash` chose a right meaning for 315 of 320 hand-labelled words (98.4 percent; 95 percent interval about 96 to 99), at about US$37 for all 272,332 linkable words in example sentences. `openai/gpt-6.1-terra` got 316 (98.8 percent) at about US$54. The live site shows only the right meaning for 136 of the same words (42.5 percent).

## Method

- `tools/link_senses.py` finds the linkable words of an entry's examples and lists the options for each: every sense of every entry it could belong to, plus the phrases and separated phrasal verbs whose words are in the sentence. One call covers one entry, at most 60 words.
- `sample.py` drew 40 entries in proportion to their number of linkable words, then 8 words from each: 320 words, of which 206 are content words and 114 of those have five or more options.
- The key (`make_gold.py`, `gold.json`) was labelled by the session before any model was asked. 50 words have more than one acceptable target; 5 have none.
- Each model answered for all 2,866 words of the 40 entries, as it would in production. `score.py` compares the 320.

## Results

| Arm | Right | Best target exactly | Content words | Content words, 5+ options | US$, all examples |
|---|---|---|---|---|---|
| GPT-6.1 Terra | **98.8%** | 95.3% | 98.5% | 97.4% | 54.34 |
| Gemini 3.8 Flash (low effort) | **98.4%** | 94.4% | 98.1% | 96.5% | 36.95 |
| GPT-6 Luna, low effort, 20 words a call | 94.1% | 89.4% | 94.2% | 93.0% | 7.60 |
| GPT-6 Luna, low effort | 92.8% | 88.1% | 91.7% | 88.6% | 6.54 |
| DeepSeek V4.1 Flash, 20 words a call | 92.8% | 85.9% | 92.7% | 89.5% | 6.07 |
| DeepSeek V4.1 Flash | 92.2% | 84.7% | 91.7% | 88.6% | 6.09 |
| GPT-6 Luna, 20 words a call | 90.0% | 84.4% | 90.8% | 89.5% | 6.09 |
| GPT-6 Luna | 87.5% | 82.2% | 86.4% | 80.7% | 5.43 |
| Claude Haiku 5.5, low effort | 87.2% | 82.5% | 86.9% | 84.2% | 9.46 |
| Claude Haiku 5.5, 20 words a call | 68.8% | 64.4% | 70.4% | 61.4% | 6.65 |
| Claude Haiku 5.5 | 53.8% | 48.4% | 55.3% | 45.6% | 5.85 |

The live site on the same 320 words: only the right meaning 136, the right one among others 104, wrong 71, no link 9.

- **The errors of the two best arms are mostly near misses** (*needs painting* as "must do" and not "should have something done to it"; *until* as "up to" and not "not before").
- **Agreement is a strong check.** Gemini and Terra agreed on 301 of the 320 words and were right on all 301.
- **The cheapest models lose their place in long lists.** With reasoning off, Haiku's answers were shifted by one to four items in 73 of 273 ten-word stretches (compared with Terra's). Shorter lists help but do not close the gap.
- Claude Sonnet 5.6 was not scored: its endpoint refuses to switch reasoning off, and at its price a full pass would cost more than Terra's.

## What "none fits" found

Gemini and Terra both answered "none fits" for 16 of the 2,866 words. Read by hand:

- **9 real gaps, 8 distinct:** no verb *skate*, no verb *rock*, no *lie* "say something untrue" (twice), no *washer*, no noun *well* (for water), no pronoun use of *a lot* (*a lot of confidence*), and no sense for *riding* the waves or for *out* in *gives out heat*. *Skate*, *washer*, and *lie* are already queued; the others are not. The rate (0.3 percent) suggests some 800 such places in all examples, many of them the same few words.
- **7 linker errors:** *come to* the party, *come to* our notice, *comes to* town, *came to* the job fair, *go in* the evening, *got in* with, and *went on* the rides are linked today as phrasal verbs (*come to*, "become conscious again"). The multi-word match hides the single word.

## Limits

- One labeller, one sample of 320. The alternatives are generous; the "best target exactly" column is the strict reading.
- The cost is what was billed, scaled up by words. Definitions and notes would roughly double it.
- Half-price batch endpoints exist for both models and were not tried.

## Follow-up: Gemini Helium (same day)

*The owner asked whether `google/gemini-helium` is more accurate and what it would cost. Spend: US$4.13.*

**Answer.** Yes: about 99.5 percent right against 98.6 for Gemini 3.8 Flash, which is roughly 1,400 wrong links in all examples instead of 3,800. All examples would cost about US$76 at the half-price "flex" tier.

On 320 words the best arms are only a few words apart, so `blind.py` compares them on all 2,866. The five arms gave the same answer for all but 202 of the other 2,546 words. The session ruled on those 202 from a sheet with the answers shuffled and no model names, before scoring.

| Arm | Wrong of 2,866 | Right | US$, list price | US$, flex |
|---|---|---|---|---|
| Gemini Helium, medium effort | 15 | **99.5%** | 152.68 | 76 |
| Two cheap models, Helium for the disputes (below) | 20 | 99.3% | not run | 53 |
| Gemini Helium, low effort | 22 | 99.2% | 123.11 | 62 |
| GPT-6.1 Terra | 36 | 98.7% | 54.34 | not tried |
| Gemini 3.8 Flash, low effort | 40 | 98.6% | 36.95 | 19 |
| Gemini Helium, minimal effort | 48 | 98.3% | 71.81 | 36 |

- **Helium needs its reasoning.** At minimal effort it is no better than Flash.
- **Helium notices gaps better.** At medium effort it gave a wrong sense where none fits twice; Flash did so nine times outside the 320.
- **Flex works.** `cascade.py` sent real calls with `service_tier: flex`; they were billed at exactly half the list price and answered in 5 to 16 seconds. One Flash entry of 40 came back incomplete and would need a second call. The flex figures for Helium over all words are half the list-price bill, not a separate run.
- **The mixed scheme.** Gemini 3.8 Flash and GPT-6 Luna answer every word; Helium (medium) decides only the 306 of 2,866 where they differ. It saves about US$23 and needs three models and two passes.

**Recommendation.** Helium at medium effort, flex tier, for everything: the fewest errors and the simplest to run. For new entries it is about 1.3 cents each.

**Limits.** Words on which all five arms agree were taken as right, so every percentage is slightly high. The rulings accept any defensible sense. The top three rows are too close to rank with confidence. Helium's lead over Flash is not chance (words only one of them got wrong: 34 to 9 at medium effort, 33 to 15 at low; sign test p = 0.0002 and 0.013).

## Before a full pass

1. Offer the single word's senses beside a multi-word match (the *come to* error).
2. Decide where the choices are stored and how they follow a renumbered, added, or reworded sense.
3. Add the site's side: a pop-up for one sense, and no link where nothing fits.

Files: `sample.json`, `gold.json`, `answers.json` (each arm's answers to the 320 words), `results.json`, `disputed.json` (the 202 words of the follow-up; the rulings are in `blind.py`). The full replies stay in `.tmp/`; `run.py` reproduces them. The verdict for the wiki is [the note](../../wiki/notes/sense-links-v1.md).
