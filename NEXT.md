# NEXT.md — baton (cap 60 lines and 1,000 words; rewrite, don't append; history lives in wiki/log.md)

*Rewritten 2027-01-02: run 2wlxhb, cycle 2 (review), the run's last.*

## State

- 5,825 entries, all `reviewed`; disputed both `aspirin-n` (2027-01-02), `so-that-conj`; unverified British `aluminum-n`; `crossref` phrasal verbs built through `pick-out-phrv`, build queue after `chalk-n` (2027-01-02). Unverified: `look-up-to-phrv`, `stand-up-for-phrv` (both). New disputes: `face-up-to-phrv`, `get-down-to-phrv` (both), `call-on-phrv` (both), American `call-for-phrv` (unverified); British `uncomfortable-adj`, `unsure-adj`, `valuable-adj`, `elsewhere-adv`, `primarily-adv`; American `real-adv`; British `url-abbr` (2026-12-29), `owing-to-prep` (both); unverified `come-to-phrv`; American `accelerate-v` disputed (2026-12-30). Site checked 2026-12-28 (79 of 79); closure open, bands 1 and 2 only (A3); no rows `unbanded` (vote of 2026-12-31: 1,344 rows, many with guessed parts of speech, so check the word before drafting; `closure` rows with guessed parts of speech are mostly junk); `family` empty. Digest written 2027-01-02; next due 2027-01-09.
- Owner's rulings of 2026-12-16 carried out ([page](wiki/decisions/owner-rulings-2026-12-16.md)). **Queued entry edits now live in `headwords/edits.tsv`** (161 open rows): add rows there, never prose here; a review of an entry takes all its open rows and marks them `done`; a build that creates a slug in a row takes it.
- Originality checked 2027-01-01 (run 1060): no rewrite; next at run 1080. Reviewer A failed reply: re-run that role (`--roles`).

## Queue (top-down)

0. **The owner's rulings of 2026-10-24** ([status](wiki/decisions/owner-rulings-2026-10-24.md)): C1 audit of mirror links with no note (at most 40 a batch, `crossref.py --missing-senses`), then build, then review (E2).
0a. **Sense links**, every cycle's wrap-up: `link_senses.py update`, then `gaps` (`routine-prompt.md` section 6). It now covers examples, definitions, collocations, and notes, an entry at a time. First pass: 797 of 5,825 entries with links (2027-01-02); about US$195 and ten days to go at the raised cap. When `update` prints `FIRST PASS FINISHED`, the cap is back to US$15: correct `config/budget.md`, this file, and the "Pace" paragraph's status, and tell the owner in the journal. `so-that-conj` built 2026-12-31. If `have`, `do`, or another common word keeps coming back as a gap, its definition is too narrow: fix the entry first.
1. **review**: the owner's spot check of 2026-12-16 is finished (all 25). Next: drafts, entry reports, the B1 coverage pass (1,104 done; next in slug order after `kind-n`; take only entries last reviewed before 2026-10-24; phrasal verbs skipped; check new senses against subsenses), then backlog by band. Every review takes the entry's open rows in `edits.tsv`.
2. **build**: queue order. Hand-claim homographs listed in `edits.tsv` (`-n-2`, `-v-2` rows) when the queue reaches their band. House rules 16 and 18; leave `adaptation.semantic` null unless it names a specific trap; a linking verb plus adjective (*look unhappy*) goes in a `phrase` collocation; phrasal verbs get `separable` codes when next reviewed (B4 i).
3. **originality**: ask reviewer-b once; save its reply to `.tmp/` before reading it.
4. **review rejects**: reject B on quotes in examples, phrasal verbs or compounds as senses, hand marks, idioms keyed elsewhere. `verb + adjective` is not a collocation type; *usually passive* is a pattern, not a code. Reviewer A calling `comparative with more` "not a grammar code" or noun modifiers (*peak season*) adjectives: reject.
5. **closure**: paused above band 2 (A3). `family` rows used up; closure order through `campus-n`, build order through `chalk-n`.
6. **lint**: every ten cycles; last 2027-01-01 (136th), next about ten cycles on. Switched off: reviewer A `inflection`, reviewer B `phrase` and `pronunciation`.
7. **Tooling**: `queue-hyphen-loss` by hand; queue row `mix up` n should read `mix-up`; the *winded* note on `wind-up-phrv` (exceptions table keyed by headword); superlative-only table rows ([note](wiki/notes/inflect-superlative-only.md)); `band_vote.py settle` and `apply` need `--votes votes-unbanded.tsv` after an `--unbanded` run.

## Fences (do not re-grind)

- Sense links ([ruling](wiki/decisions/sense-links.md)): never edit `links/` by hand.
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

- **Daily cap US$30 until the first sense-link pass ends, then US$15** (the owner, 2027-01-01); the tool puts it back by itself.
- Latest: `journal/2027-01-02-3.md` (twelve new nouns; second reading), `journal/2027-01-02-2.md` (second reading), `journal/2027-01-02.md` (new verbs and nouns; second reading), digest `journal/digest-2027-01-02.md` (ten entries to sample), `journal/2027-01-01-4.md` (twelve verbs; second reading; lint; twelve more words), `journal/2027-01-01-3.md` (the daily cap), `journal/2027-01-01-2.md` (new words), `journal/2026-12-31-3.md` (new verbs), `journal/2026-12-31-2.md` (sense links), `journal/2026-12-31.md`, `journal/2026-12-30.md`, `journal/2026-12-29.md`, `journal/2026-12-28-2.md`, `journal/2026-12-28.md`, `journal/2026-12-27-2.md`, `journal/2026-12-27.md`, `journal/2026-12-26-2.md`, `journal/2026-12-26.md`, digest `journal/digest-2026-12-26.md`, `journal/2026-12-25-2.md`, `journal/2026-12-25.md` (four cycles); then `journal/2026-12-24-2.md` (three cycles), `journal/2026-12-24.md` (four cycles); before it `journal/2026-12-23-5.md`.
- Branches `claude/clever-lovelace-5qrgwp`, `-kzib30`, `-7hbkc7`, `-45ucjt`, `-5ygggu`, `-dp1y2z`, `-xh7ck5`, `-eut1i6`, `-vvqbmd`, `-0vk61x`, `-wssxj7`, `-8fmykc`, `-r1dzpr`, `-xjo8pt` and `-e975e7` are fully merged and can be deleted.
- The owner approved the full first sense-link pass (all text, about US$220) on 2026-12-31; `sense_links` in `config/routine-config.json` sets the pace.
- Ruled 2027-01-01: `Greece` and `Rome` may appear in definitions. No question open.
