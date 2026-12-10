# NEXT.md — baton (cap 60 lines and 1,000 words; rewrite, don't append; history lives in wiki/log.md)

*Rewritten 2026-12-10 after run zkfhqo, cycle 1 (review).*

## State

- 5,027 entries, all `reviewed`; build resumes after `latest-adj`. Site checked 2026-12-04; milestone 1 done; closure open, bands 1 and 2 only (A3); `closure` source empty; `family` rows now, then `crossref`. Digest next due 2026-12-12.
- Spend 2026-12-10: US$0.58 of US$15 so far. Originality: last 2026-12-05 (no rewrite).
- Reviewer A: Claude, $0; on failure `--roles reviewer-a`. Reviewer B: [model-refresh](wiki/decisions/model-refresh-2026-10-25.md).

## Queue (top-down)

0. **The owner's rulings of 2026-10-24** ([status](wiki/decisions/owner-rulings-2026-10-24.md)). For the Routine, in order:
   1. **C1 audit**: mirror links with no note, at most 40 a batch; `crossref.py --missing-senses` lists the candidates. A reference to a phrase goes in `see_also` with a note.
   2. **Build**: closure ([build-order](wiki/decisions/build-order.md)).
   3. **Review** (E2): drafts, open entry reports, the B1 coverage pass (band-1 content words by senses, skipping those whose review file already has a `coverage` verdict; 506 done; next: content words after `police-n` (`poor-adj` on); phrasal verbs skipped; check new senses against subsenses). Then backlog by band.
   4. **Weekly digest** when `signals.digest_due`. Entry reports: pre-flight step 5.
1. **build**: queue order (`responsible-adj`: `in-charge-adj` synonym to see-also `charge-n`; `rule-n`: *rules of engagement*, *the golden rule*; `idea-n`: *not have the foggiest idea*; `go-v`: *go broke*, *go for broke*; `path-n`: *the path of least resistance*; `tube-n` needs the British train sense; `sign-n`: *a sign of the times*; `state-n`: *state of mind*; drop `clothing` domain on `sweatshirt-n`, `sunglasses-n`; `ray-n`: *a ray of sunshine*; `adviser-n`: university sense; `nerve-n` needs *nerves of steel*; `change-n` needs *a change of scenery*; hand-claim `row-n-2` (British: argument; `argument-n` already points at it); `chain-n`: *chain reaction*; `peace-n`: *peace and quiet*; `proof-n`: *the proof of the pudding is in the eating*;). Hand-claim `pen-n-2` (animal enclosure), `page-n-2` (servant), `pile-n-2` (carpet), `pitch-n-2` (tar; *pitch-black*); `finger-n` needs *have a finger in every pie*; `hand-n` *bite the hand that feeds you*; `go-v` *go far*; `head-n` *off the top of your head*. `word-n`: add *words fail me*; `dot-n`: *connect the dots*. Then `tap-n-2`, `wind-v-2`, `lead-n-2`, `launch-n-2`. `twin-adj`: *twin bed*. `blue-adj` needs *a blue state*. Idioms: `balance-n` *tip the balance*, *strike a balance*; `scale-n` *tip the scales*; `blood-n` *sweat blood*; `stuff-n` *sweat the small stuff*; `fear-n` *strike fear into someone*; `time-n` *waste no time*; `disbelief-n` *suspend disbelief*; `chord-n` *strike a chord*; `claim-n` *lay claim to*; `waste-n` *lay waste to*; `keep-v` *keep someone posted*; `be-v` *too good to be true*, *to be sure*, *have been around*, *be in for something*, *be in on something*; `ring-v` *ring true*; `form-n` *true to form*; `power-n` *power of attorney*; `chain-n` *chain of command*; `play-v` *play dead*; `dime-n` *a dime a dozen*; `tune-n` *dance to someone's tune*; `apple-n` *upset the apple cart*; `rock-n` *rock bottom*; `pavement-n` *pound the pavement*; `trick-n` *the oldest trick in the book*; `exception-n` *the exception that proves the rule*; `deal-n` *no big deal*; `price-n` *pay the price*; `field-n` *out of left field*; `way-n` *pick your way*; `hole-n` *pick holes in*; `send-v` *send someone packing*; `punch-n` *pack a punch*; `end-n` *tie up loose ends*; House rules 16 and 18; phrasal verbs get `separable` codes when next reviewed (B4 i).
2. **originality**: ask reviewer-b once; search quoted wording.
3. **review**: Reject reviewer-b on: quotes in examples, phrasal verbs or compounds as senses, idioms keyed elsewhere, hand marks. `verb + adjective` is not a collocation type; *usually passive* is a pattern, not a code. Reviewer A calling `comparative with more` "not a grammar code" or noun modifiers (*peak season*) adjectives: reject.
4. **closure**: paused above band 2 (A3). `family` rows built through `middle-aged-adj`; `question-n` *a leading question*; `mustard-n` *as keen as mustard*; Hand-claim `pop-n-3` (father), `ray-n-2` (fish). `rite-n`: *rite of passage*. `goods-n`, `drug-n`: overlapping notes. `killer-adj` takes *a killer smile*, *a killer app*. Hand-claim `fit-n-2` (seizure; *have a fit*) and `fold-n-2` (sheep; *return to the fold*). `beat-n`: add *march to the beat of a different drummer*. Move *make the best of a bad job* from `job-n` to `best-n` when built. Add the mushroom-top subsense to `cap-n`. Hand-claim `match-n-2` (fire stick), `rocket-n-2`, `corn-n-2` (foot), `story-n-2` (floor), `file-v-2` (tool); link `bat-n`, `bit-n` to their `-2` homographs at next review. Idioms: *blow someone's mind* and *spring to mind* (`mind-n`), *spring a leak* (`leak-n` when built), *leave of absence* (`leave-n` when built), *defeat the purpose* (`purpose-n`); move *a state of affairs* from `affair-n` to `state-n` when `affair-n` is next reviewed; *blow the whistle on* to `whistle-n`; add *anything but* to `anything-pron`, *nothing but* to `nothing-pron`; add *God forbid* to `god-n`. 
5. **lint**: every ten cycles; last 2026-12-06 (123rd). Switched off: reviewer A `inflection`, reviewer B `phrase` and `pronunciation`. 
6. **Tooling**: `queue-hyphen-loss` by hand; superlative-only table rows ([note](wiki/notes/inflect-superlative-only.md)).

## Fences (do not re-grind)

- Charter decisions (`wiki/decisions/`) are the owner's.
- The reviewers' settled questions are in `config/reviewer-house-rules.md`; reject an objection to any of them.
- No script writes a model-owned field; the one exception is `tools/ipa_format.py` (periods beside stress marks only, ruling B4 iv).
- IPA house form: no period beside a stress mark. Bands come only from the band vote; never set one by hand.
- `crossref.py` no longer guesses a sense: place each `NO-SENSE` pair by hand. A review that removes a cross-reference removes its mirror too.
- Number entries (`-num`) hold card, score, money, size, and *of* uses; no noun or pronoun entries. Tens carry a plural sense (*in her forties*); ordinals keep the date sense (*on the fourth*), not *finished fourth*.
- Idioms with no noun go under their first verb even when another word carries the meaning; the adjective points there.
- Cross-references to a slug with no entry are allowed; the site shows them grey or hides them (C2). `no_link_words` changes only by an owner ruling (C4).
- Rows and drafts keep hyphens and periods. Unrelated homographs are separate entries (`-n-2`).
- Timestamps from `date -u`; one `metrics.py` per cycle.

## For the owner

- Latest report: `journal/2026-12-10.md`, digest `journal/digest-2026-12-05.md`.
- Left for a session with you (ruling 6): pronunciation disputes in `reviews/needs_curator.txt`; the digest samples since 2026-10-31.
- Site: tkgally.github.io/eex-dict.
