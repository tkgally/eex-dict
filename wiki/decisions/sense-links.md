# Sense links: a pop-up shows one meaning (2026-12-31)

*The owner's ruling of 2026-12-31, given in an interactive session after the pilot ([sense-links-v1](../notes/sense-links-v1.md)). It adds to [word-links](word-links.md), which still says which words are linked at all.*

**The ruling.** The pop-up of a linked word shows only the part of speech and the meaning the word has there. The first ruling was for example sentences; a second one the same day added the definitions and notes. A word whose meaning no entry gives is not linked, and goes on a to-do list.

**Who writes the choice.** A model chooses each meaning (role `sense-linker` in `config/models.md`); `tools/link_senses.py` asks, records the choice under `links/`, and never edits an entry. A choice is therefore not a semantic field of an entry and gets no two-reviewer pass: the measured accuracy, 99.5 percent, stands in for it. Nobody edits `links/` by hand except through the tool. A wrong link is usually a sign that a definition is too narrow: fix the entry, and the word is asked about again.

**Limits set aside.** The first pass over all existing entries is exempt from the cap of 40 entries a run. It touches no entry.

**Scope.** Every text of an entry that the site renders with links: examples, definitions, explanations, collocations, and all notes, those for translators included (`text_items` in the tool; a test holds it to what the site links). An entry's examples and its other texts go in separate calls, because the other texts need their own instructions; the examples keep the prompt that was measured. In a note, a word in bold is a word being talked about and is linked to the meaning the note has in mind.

**How it stays right.**

- A choice is stored with the sentence and with the definition chosen. A changed sentence or a reworded definition is asked about again; a renumbered sense is followed without a call.
- A new entry, sense, or phrase makes every word it could belong to due again. That is how a word gets its link when its entry is written later.
- Until a word is asked about again it is linked the older way, never to a sense that has changed.

**Every cycle** runs `link_senses.py update` in its wrap-up: words already linked that a change has made due, then new entries, then the first pass by frequency band, a whole entry at a time. `sense_links` in `config/routine-config.json` holds the limits: what one call may spend (see "Pace"), and US$4 of the day's budget kept for the other work. The first pass costs about US$76 for the examples and US$144 for the rest (468,000 words, at the rate of the 14 entries done on 2026-12-31): some four weeks. The owner was told this total and approved it on 2026-12-31. When two branches both changed `links/`, keep either side and run `update`.

**Pace (the owner's ruling of 2027-01-01).** The daily cap is US$30 instead of US$15 until the links in all existing entries are done. The cap alone would have changed little, since US$1.50 a cycle and eight cycles a day come to about US$15 with the usual overrun; so during the first pass a call may spend US$3 (`first_pass_max_usd_per_cycle`). The first pass counts as under way while the ledger's cap is above the standing one (`DEFAULT_CAP_USD` in `tools/spend.py`). When `update` gets through every entry without meeting a limit and leaves at most 100 words unanswered, it puts US$15 back, which also brings back US$1.50 a call, and says so. Words with no entry (`gaps.tsv`) do not hold this up. Measured the same day: 10,423 words for US$3.07 in a little over two minutes, 716,000 words left: about US$210, some ten days.

**The to-do lists.** `links/gaps.tsv` holds each word with no entry or no fitting sense; notes for translators and on pronunciation or origin are left out, since they quote foreign words and sounds. Each cycle settles up to ten words with `gaps --set`: a missing word is queued (`queue.py add`, source `closure`), a missing sense becomes a row in `headwords/edits.tsv`, and a name, a one-off formation, or part of an expression is `no`. On 2026-12-31 some 1,300 words used without an entry were queued this way, still to be banded.

**Checked.** The session judged a random 330 of the 1,960 words chosen in the definitions, collocations, and notes of 14 entries, seeing the answers: none clearly wrong, about five open to argument.

**Two linking errors put right.** *Come to* in *come to the party* was linked as the phrasal verb "become conscious again": the words inside a multi-word headword are now asked about too. *Are*, *were*, and *am* had no link, because the entry for *be* does not list them.
