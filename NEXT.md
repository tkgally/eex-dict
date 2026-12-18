# NEXT.md — baton (cap 60 lines and 1,000 words; rewrite, don't append; history lives in wiki/log.md)

*Rewritten 2026-12-18: run uobcrh, cycle 1 (originality).*

## State

- 5,145 entries, all `reviewed`; build resumes after `skinny-adj`. Site checked 2026-12-11; closure open, bands 1 and 2 only (A3); `closure` source empty; `family` rows now, then `crossref`. Digest due 2026-12-19.
- Owner's rulings of 2026-12-16 carried out ([page](wiki/decisions/owner-rulings-2026-12-16.md)). **Queued entry edits now live in `headwords/edits.tsv`** (124 open rows): add rows there, never prose here; a review of an entry takes all its open rows and marks them `done`; a build that creates a slug in a row takes it.
- Originality checked 2026-12-18 (run 960): no rewrite; next at run 980. Reviewer A failed reply: re-run that role (`--roles`).

## Queue (top-down)

0. **The owner's rulings of 2026-10-24** ([status](wiki/decisions/owner-rulings-2026-10-24.md)): C1 audit of mirror links with no note (at most 40 a batch, `crossref.py --missing-senses`), then build, then review (E2).
1. **review, first**: the rest of the owner's spot check of 2026-12-16, rows with source `owner spot check 2026-12-16` still `open` in `headwords/edits.tsv`: 11 entries, `miserable-adj`, `pride-n`, `adjustment-n`, `biscuit-n`, `air-n`, `golden-adj`, `crown-n`, `textbook-n`, `head-n` (50 KB; also its *off the top of your head* row), `fit-v`, `distinct-adj`. They are owner entry reports: check each, fix through the pipeline, mark the row `done`. Then drafts, entry reports, the B1 coverage pass (550 done; next `remain-v`; phrasal verbs skipped; check new senses against subsenses), then backlog by band. Every review takes the entry's open rows in `edits.tsv`.
2. **build**: queue order. Hand-claim homographs listed in `edits.tsv` (`-n-2`, `-v-2` rows) when the queue reaches their band. House rules 16 and 18; phrasal verbs get `separable` codes when next reviewed (B4 i).
3. **originality**: ask reviewer-b once; save its reply to `.tmp/` before reading it.
4. **review rejects**: reject B on quotes in examples, phrasal verbs or compounds as senses, hand marks, idioms keyed elsewhere. `verb + adjective` is not a collocation type; *usually passive* is a pattern, not a code. Reviewer A calling `comparative with more` "not a grammar code" or noun modifiers (*peak season*) adjectives: reject.
5. **closure**: paused above band 2 (A3). `family` rows built through `shocking-adj`.
6. **lint**: every ten cycles; last 2026-12-16 (126th), next due six cycles from now. Switched off: reviewer A `inflection`, reviewer B `phrase` and `pronunciation`.
7. **Tooling**: `queue-hyphen-loss` by hand; queue row `mix up` n should read `mix-up`; superlative-only table rows ([note](wiki/notes/inflect-superlative-only.md)); `band_vote.py settle` needs `--votes votes-unbanded.tsv` after an `--unbanded` run.

## Fences (do not re-grind)

- Charter decisions (`wiki/decisions/`) are the owner's.
- Reviewers' settled questions: `config/reviewer-house-rules.md`; reject objections to them.
- No script writes a model-owned field; the one exception is `tools/ipa_format.py` (periods beside stress marks only, ruling B4 iv).
- IPA house form: no period beside a stress mark. Bands come only from the band vote; never set one by hand.
- Transcriptions verified by an owner's ruling (`owner-ruling:<date>` in `checked_by`) are settled; do not re-run the panel on them unless the IPA changes.
- `crossref.py` no longer guesses a sense: place each `NO-SENSE` pair by hand. A review that removes a cross-reference removes its mirror too.
- Number entries (`-num`) hold card, score, money, size, and *of* uses; no noun or pronoun entries. Tens carry a plural sense (*in her forties*); ordinals keep the date sense (*on the fourth*), not *finished fourth*.
- Idioms with no noun go under their first verb even when another word carries the meaning; the adjective points there.
- Cross-references to missing entries are allowed (C2). `no_link_words` changes only by an owner ruling (C4).
- Rows and drafts keep hyphens and periods. Unrelated homographs are separate entries (`-n-2`).
- Timestamps from `date -u`; one `metrics.py` per cycle.

## For the owner

- Latest: `journal/2026-12-18.md`, `journal/digest-2026-12-12.md`.
- Branches `claude/clever-lovelace-5qrgwp`, `-kzib30` and `-5ygggu` are fully merged and can be deleted.
