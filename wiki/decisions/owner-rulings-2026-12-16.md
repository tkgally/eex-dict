# Owner's rulings of 2026-12-16

*Given by the owner in a chat session on 2026-12-16 ("Record as suggested"); the text is archived as `inbox/archive/20261216_owner_rulings.txt`, and the owner's spot check of the same day as `inbox/archive/20261216_owner_spot_check.txt`. Binding. Carried out by run `20261216T130111Z-5ygggu`, cycle 1.*

**A1. Queued entry edits live in `headwords/edits.tsv`.** One row per pending edit to an existing entry (an idiom or sense to add, a homograph to hand-claim, a phrase to move, a label or domain to drop, a link to add). Columns, tab-separated with a header: `slug	change	source	added	status`. `slug` is the entry the edit lands in (for a homograph to hand-claim, the new slug); `change` a short plain description; `source` where it came from (`NEXT.md <date>`, `owner spot check 2026-12-16`, a run id, an entry report); `added` an ISO date; `status` `open` or `done` (with the date and run id appended to `change` when done). A run adds rows there, never prose in `NEXT.md`. **A review of an entry takes all of that entry's open rows** and marks them `done`; a build that creates a slug named in a row takes that row. The file is edited by hand; no tool writes it yet. `NEXT.md` keeps State, a short Queue of modes pointing at the file, Fences, and For the owner. Format in [conventions](../conventions.md) section 3.

**A2. The move.** The per-entry items of `NEXT.md` queue items 1 and 4, and the items that fell out of `NEXT.md` since 2026-10-01 and were never done (found by one sweep of its history), became rows on 2026-12-16; the owner's spot-check findings were added as rows with source `owner spot check 2026-12-16`.

**A3. Curator file.** Prune-branch lines for branches no longer on the remote, and every line settled by these rulings, moved under Resolved with this date.

**B4. The *sure* family, British.** ʃɔː first, ʃʊə as a variant, for `sure-adj`, `sure-adv`, `surely-adv`, `ensure-v`, `insure-v` (`insure-v` switched to ɪnˈʃɔː with ɪnˈʃʊə as a variant). Recorded as `owner-ruling:2026-12-16` in each `checked_by`.

**C5, C6, D8, E10.** The listed transcriptions are kept as drafted and recorded as verified by ruling (`tools/pronounce_check.py --owner-ruling 2026-12-16`): thirty phrasal verbs with particle stress plus British `hurry-up-phrv`; `as-for-prep`, `close-to-prep`, `as-though-conj`, `now-that-conj`; the stress-shift and two-stress words of D8; the vowel and syllable forms of E10.

**C7. Second primary stress in a phrase.** In `normalize_n2`, a transcription with a space and more than one primary mark keeps the last as primary and reads the others as secondary (which the normalization then drops): `ˈpʊt ˈʌp` agrees with `ˌpʊt ˈʌp`. The last word keeps the mark because the main stress of an English phrase falls on its last stressed word; this is the reading of the ruling's "a second primary mark is secondary" that makes the panel's notation agree (see [phrasal-verb-stress-recheck](../notes/phrasal-verb-stress-recheck.md)). Unit test in `tools/tests/test_pronounce_check.py`.

**D9, E11.** `soft-drink-n` gains the American variant ˌsɔft ˈdrɪŋk; `military-adj` the British variant ˈmɪl.ɪ.tər.i; both main forms verified by ruling.

**F12.** *A state of affairs* moves from `affair-n` to `state-n` when `affair-n` is next reviewed (a row in `headwords/edits.tsv`). **F13.** `standing-n` keeps its inflections; the `inflection-disputed` flag is cleared.

**Spot check.** Each finding is an entry report from the owner: checked against the entry and fixed through the pipeline by the next review cycles, which take those rows first.
