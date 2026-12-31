# Sense links v1: result

*Owner-requested pilot, 2026-12-31. Report, sample, key, and answers: [experiments/sense-links-v1](../../experiments/sense-links-v1/README.md). Nothing here changes the pipeline or the site; a full pass waits for the owner's ruling.*

**The problem.** The pop-up on a linked word shows sense 1 of every entry with that spelling. On 320 random words of example sentences it shows only the right meaning for 42 percent, the right one among others for 32, a wrong one for 22, and no link for 3 (the form belongs to two headwords).

**The test.** `tools/link_senses.py` asks a model to pick the entry and sense, or "none fits". Right on the 320 hand-labelled words, and the cost of all 272,332 example words:

| Model | Right | US$ |
|---|---|---|
| GPT-6.1 Terra | 98.8% | 54 |
| Gemini 3.8 Flash | 98.4% | 37 |
| GPT-6 Luna, low effort, 20 words a call | 94.1% | 8 |
| DeepSeek V4.1 Flash | 92–93% | 6 |
| Claude Haiku 5.5 | 54–87% | 6–9 |

**Findings.**

1. Gemini 3.8 Flash alone is good enough; where it and Terra agree (94 percent of words) every answer was right.
2. "None fits" finds true gaps: 9 in 2,866 words, among them the verbs *skate* and *rock* and the noun *well*. They could feed the queue and `headwords/edits.tsv`.
3. It also exposed a live linking error: *come to the party* links to `come-to-phrv` ("become conscious again"), because a multi-word match hides the single word. Seven cases in 2,866 words. Fix it before a full pass.

**Follow-up the same day: Gemini Helium.** Compared on all 2,866 words, with the 202 disputed ones judged blind: medium effort 99.5 percent right, low effort 99.2, against 98.6 for Gemini 3.8 Flash. OpenRouter's `service_tier: flex` halves the price, checked with real calls: about US$76 for all examples at medium effort, US$62 at low, US$19 for Flash. Recommended: Helium, medium, flex.

**Needs the owner.** Who may write the choices (model chooses, script records, as with bands); an exception to the 40-entry cap for the backfill; examples only, or definitions and notes too (about twice the cost).
