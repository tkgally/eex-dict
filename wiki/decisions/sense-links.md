# Sense links: a pop-up in an example shows one meaning (2026-12-31)

*The owner's ruling of 2026-12-31, given in an interactive session after the pilot ([sense-links-v1](../notes/sense-links-v1.md)). It adds to [word-links](word-links.md), which still says which words are linked at all.*

**The ruling.** In an example sentence, the pop-up of a linked word shows only the part of speech and the meaning the word has there. A word whose meaning no entry gives is not linked, and goes on a to-do list.

**Who writes the choice.** A model chooses each meaning (role `sense-linker` in `config/models.md`); `tools/link_senses.py` asks, records the choice under `links/`, and never edits an entry. A choice is therefore not a semantic field of an entry and gets no two-reviewer pass: the measured accuracy, 99.5 percent, stands in for it. Nobody edits `links/` by hand except through the tool. A wrong link is usually a sign that a definition is too narrow: fix the entry, and the word is asked about again.

**Limits set aside.** The first pass over all existing examples is exempt from the cap of 40 entries a run. It touches no entry.

**Scope.** Example sentences only. Definitions, explanations, and notes keep the older pop-up (the first sense of every entry with that spelling) until the owner has seen the examples working.

**How it stays right.**

- A choice is stored with the sentence and with the definition chosen. A changed sentence or a reworded definition is asked about again; a renumbered sense is followed without a call.
- A new entry, sense, or phrase makes every word it could belong to due again. That is how a word gets its link when its entry is written later.
- Until a word is asked about again it is linked the older way, never to a sense that has changed.

**Every cycle** runs `link_senses.py update` in its wrap-up: words already linked that a change has made due, then new entries, then the first pass by frequency band. `sense_links` in `config/routine-config.json` holds the two limits: US$1.50 a call, and US$4 of the day's budget kept for the other work. At about US$76 in all, the first pass takes some nine days. When two branches both changed `links/`, keep either side and run `update`.

**The to-do lists.** `links/gaps.tsv` holds each word of an example with no entry or no fitting sense. Each cycle settles up to ten words with `gaps --set`: a missing word is queued (`queue.py add`, source `closure`), a missing sense becomes a row in `headwords/edits.tsv`, and a name, a one-off formation, or part of an expression is `no`. On 2026-12-31 some 720 words that examples used without an entry were queued this way, still to be banded.

**Two linking errors put right.** *Come to* in *come to the party* was linked as the phrasal verb "become conscious again": the words inside a multi-word headword are now asked about too. *Are*, *were*, and *am* had no link, because the entry for *be* does not list them.
