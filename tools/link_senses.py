#!/usr/bin/env python3
"""Sense links: the one meaning that the pop-up of a linked word shows, in the
examples, definitions, collocations, and notes of an entry.  A model chooses it;
this script asks, records, and re-asks.

    python3 tools/link_senses.py update [--max-usd N] [--reserve N] [<slug> ...]   # paid: choose what is missing or out of date
    python3 tools/link_senses.py status                   # how much is chosen, missing, out of date; no call
    python3 tools/link_senses.py gaps [--n 10]            # words that no entry or sense covers, to triage
    python3 tools/link_senses.py gaps --set "<word>" queued|edit|no --note "..."
    python3 tools/link_senses.py show <slug> | prompt <slug>   # the words and options of an entry, or its prompts; no call

Rules: wiki/decisions/sense-links.md (the owner's rulings of 2026-12-31).  Measured
in experiments/sense-links-v1.  It never writes to entries/.

How it works
------------
* Words are found the way tools/link_words.py finds them (the same index, the
  same closed ``no_link_words`` list, the entry's own headword and
  ``[[slug|text]]`` overrides skipped), with two differences: a form that
  belongs to several headwords (*left*, *found*) is kept, because a chosen sense
  settles which one is meant; and the single words inside a multi-word headword
  are items too, used only when the model says the words are not that unit
  (*come to* in *come to the party*).
* ``text_items`` lists the texts of an entry: its examples, then its prose (every
  field the site renders with links).  In prose a word in ``**bold**`` is an item
  too: it is a word being talked about.
* The options of a word are every sense and subsense of every entry it could
  belong to, plus two kinds that are offered only when the sentence contains
  their words: a phrase of any entry that the word is part of (*kept* and
  *temper* both get *keep your temper*), and a separated phrasal verb (*put* the
  box *down*).
* One call covers one entry's examples or its prose, never both (at most MAX_ITEMS
  words a call); the options of a word are listed once per call.  A prose call also
  lists the entry's own senses, and each line says what it is.  The reply is a JSON object, item
  number to option number, 0 for "none fits".  A missing or impossible answer is
  not stored, so it is asked again next time.
* A target is ``<slug>#<sense>`` (``country-n#3``, ``get-v#2a``) or
  ``<slug>~<sub_id>`` for a phrase (``temper-n~keep-your-temper``).

What is stored
--------------
* ``links/<shard>/<slug>.json``, one line per sentence (or other text), keyed by a
  hash of it: when it was chosen, and ``[start, end, target, hash of the
  definition]`` for each word (``none`` when nothing fits).  A changed sentence
  has a new key, so it is asked about again; a moved one keeps its links.
* ``links/seen.tsv``: for every entry its number of senses, and for every phrase
  itself, when it last grew and when a definition last changed.  A word is due
  again when an entry it could belong to has appeared or gained a sense since the
  choice, or, for a word that nothing fitted, when a definition there was reworded.
  A sense that was only renumbered is followed by its definition; a word whose
  chosen sense was reworded is asked about again.
* ``links/gaps.tsv``: every word (NO_GAPS aside) with no entry and no queue row (``no-entry``) or
  whose meaning no option gave (``no-sense``), with what a session decided.  A row
  disappears when the word gets its link.
* The site (tools/build_site.py) uses only choices that are still current; any
  other word is linked as before.

Every paid call goes through the budget ledger (tools/openrouter.py).
Standard library only.
"""

import argparse
import csv
import datetime
import hashlib
import json
import re
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eexlib  # noqa: E402
import link_words  # noqa: E402
import openrouter  # noqa: E402

ROLE = "sense-linker"   # config/models.md
REASONING = {"effort": "medium"}        # at minimal effort the model is no better than a cheap one
FLEX = {"service_tier": "flex"}         # half price for calls that can wait a little
GAP_FIELDS = ["word", "kind", "entry", "sentence", "status", "note", "added"]
GAP_STATUSES = ("open", "queued", "edit", "no")
MAX_ITEMS = 60          # words asked about in one call
PARTICLE_REACH = 6      # how many words after the verb a separated particle may stand
CHARS_PER_TOKEN = 3.5   # for the cost estimate only
FIRST_PASS_LEFT = 100   # the first pass is finished when a full pass leaves no more words than this unanswered
NONE = "none"
INVALID = "invalid"

# Forms of *be* that its entry's inflections cannot list (they hold one past tense and one present form).
FORMS_OF_BE = {"am": "be", "are": "be", "were": "be"}

# Words of a phrase that need not be in the sentence: placeholders, articles, and words that vary with the speaker.
PHRASE_SLACK = frozenset("""
a an the someone something somebody somewhere someone's something's your yours yourself one's oneself doing etc
""".split())

# Fields whose words are not gaps: notes for translators and on pronunciation or origin quote foreign words and sounds.
NO_GAPS = re.compile(r"adaptation|pronunciation|etymology|\bl1\b")

# A prefix, a suffix, or a letter pattern quoted in a note: "-ence", "un-".
AFFIX_RE = re.compile(r"(?<!\w)[-–]\w+(?:-\w+)*|\w+-(?!\w)")

SYSTEM = """You link the words of example sentences in an English learner's dictionary to the dictionary's own senses. \
When a learner points at a word in a sentence, a small box shows one meaning of it. Your choice decides which meaning is shown, \
so it must be the meaning the word has in that sentence.

You get a list of words, each with numbered options (part of speech, a short label, the definition), and then sentences. \
Under each sentence are its items: an item number, the word as it stands in the sentence, and in square brackets the word list to choose from.

For every item choose one option:
- Work out the word's part of speech and meaning in that sentence first, then find the option for it.
- If an option marked "phrase" or "phrasal verb" is what the sentence really uses, choose it rather than a sense of the single word.
- If two options could both be right, choose the more exact one.
- Answer 0 when no option gives the meaning the word has in the sentence: the dictionary lacks that sense, or the word is part \
of a name or a fixed expression that no option covers. Do not choose a merely related meaning.
- An item can be a group of words, such as "come to". Choose an option for it only if the words work together as that unit in \
the sentence. If they only stand side by side ("come to the party"), answer 0; the single words are items of their own.

Reply with one JSON object and nothing else. Each key is an item number and each value an option number: {"1": 3, "2": 0}. \
Answer every item."""

# Added for the calls about definitions, collocations, and notes; the examples keep the prompt that was measured.
PROSE_SYSTEM = """

This time the lines are not example sentences but other parts of one entry. ENTRY gives its headword and senses. Each line begins \
with a label in angle brackets that says what it is: a definition, an explanation, a collocation (a typical word combination), or a \
note, and which sense of the headword it belongs to. Read it with that sense in mind: a collocation of "bank" (money) is about money.

- A word between double asterisks is being talked about as a word. Choose the meaning the note has in mind; if the note is about \
the word in general, choose its most basic meaning.
- Words between single asterisks are quoted examples of use: choose the meaning the word has there.
- Answer 0 for a word or form of another language, even when an English word is spelled the same, and for a spelling that only \
shows a sound ("KUN-tree")."""


class Meter:
    """Budget check before every call, one ledger record per RECORD_EVERY calls and at ``close()``:
    a pass over the dictionary makes thousands of small calls, and one record each would swamp the ledger."""

    RECORD_EVERY = 200

    def __init__(self, purpose, ledger=None, chat=None):
        self.spend = openrouter._load_spend()
        self.ledger = Path(ledger) if ledger else self.spend.DEFAULT_LEDGER
        self.purpose, self.chat = purpose, chat or openrouter.chat
        self.lock = threading.Lock()
        self.open = {}                  # model -> [cost, tokens in, tokens out, calls] not yet recorded

    def __call__(self, model, messages, _purpose, estimate, run_id=None, **kw):
        with self.lock:
            unrecorded = sum(v[0] for v in self.open.values())
            ok, left, _led = self.spend.check(self.ledger, unrecorded + estimate)
        if not ok:
            raise RuntimeError("budget check refused: US$%.4f left today, US$%.4f of it not yet recorded" % (left, unrecorded))
        r = self.chat(model, messages, **kw)
        with self.lock:
            v = self.open.setdefault(model, [0.0, 0, 0, 0])
            for i, x in enumerate((r["cost"], r["tokens_in"], r["tokens_out"], 1)):
                v[i] += x
            if v[3] >= self.RECORD_EVERY:
                self._record(model)
        return r

    def left(self):
        """What is left of the day's budget, calls not yet recorded included."""
        with self.lock:
            _ok, left, _led = self.spend.check(self.ledger, 0)
            return left - sum(v[0] for v in self.open.values())

    def _record(self, model):
        cost, t_in, t_out, calls = self.open.pop(model)
        self.spend.record(self.ledger, cost, "%s, %d calls" % (self.purpose, calls), model, t_in, t_out)

    def close(self):
        with self.lock:
            for model in list(self.open):
                self._record(model)


# --------------------------------------------------------------------------
# Plain text and options
# --------------------------------------------------------------------------

def plain(text, headword_of=None, marks=False):
    """Prose with the link overrides, and the inline marks unless ``marks``, reduced to their visible text."""
    def shown(m):
        if m.group(2):
            return m.group(2)
        return (headword_of or link_words.headword_from_slug)(m.group(1))
    return link_words.OVERRIDE_RE.sub(shown, text if marks else eexlib.strip_markup(text))


def example_items(entry):
    """``(path, text)`` for every example sentence of an entry."""
    for i, s in enumerate(entry.get("senses") or []):
        for k, ex in enumerate(s.get("examples") or []):
            yield "senses[%d].examples[%d]" % (i, k), ex.get("text") or ""
        for j, sub in enumerate(s.get("subsenses") or []):
            for k, ex in enumerate(sub.get("examples") or []):
                yield "senses[%d].subsenses[%d].examples[%d]" % (i, j, k), ex.get("text") or ""
    for i, ph in enumerate(entry.get("phrases") or []):
        for k, ex in enumerate(ph.get("examples") or []):
            yield "phrases[%d].examples[%d]" % (i, k), ex.get("text") or ""


ADAPTATION = ("semantic", "grammar", "culture", "false_friends", "pronunciation")


def prose_items(entry):
    """``(path, text, label)`` for every other text of an entry that the site renders with links
    (tools/build_site.py, ``prose``; a test compares the two)."""
    def notes(path, refs, label):
        for i, r in enumerate(refs or []):
            if r and r.get("note"):
                head = link_words.headword_from_slug(r["slug"]) if r.get("slug") else r.get("form") or ""
                yield "%s[%d].note" % (path, i), r["note"], label % head if "%s" in label else label

    def for_translators(path, x, about):
        for kind in ADAPTATION:
            text = (x.get("adaptation") or {}).get(kind)
            if text:
                yield "%sadaptation.%s" % (path, kind), text, "%snote for translators" % about
        for code, value in sorted((x.get("l1") or {}).items()):
            if isinstance(value, dict) and value.get("note"):
                yield "%sl1.%s.note" % (path, code), value["note"], "%snote for translators" % about

    def pronunciation(path, p):
        yield from notes(path + "pronunciation.variants", (p or {}).get("variants"), "note on pronunciation")
        if (p or {}).get("notes"):
            yield path + "pronunciation.notes", p["notes"], "note on pronunciation"

    def body(path, s, about):
        for field in ("definition", "explanation"):
            if s.get(field):
                yield path + field, s[field], about + field
        yield from pronunciation(path, s.get("pronunciation"))
        for i, ex in enumerate(s.get("examples") or []):
            if ex.get("note"):
                yield "%sexamples[%d].note" % (path, i), ex["note"], about + "note on an example"
        for i, c in enumerate(s.get("collocations") or []):
            for k, item in enumerate((c or {}).get("items") or []):
                yield "%scollocations[%d].items[%d]" % (path, i, k), item, about + "collocation"
        for field in ("synonyms", "antonyms", "compare"):
            yield from notes(path + field, s.get(field), about + "note on the related word %s")
        yield from for_translators(path, s, about)

    if entry.get("core_idea"):
        yield "core_idea", entry["core_idea"], "note on the whole entry"
    yield from pronunciation("", entry.get("pronunciation"))
    yield from notes("variants", entry.get("variants"), "note on the form %s")
    if (entry.get("inflections") or {}).get("note"):
        yield "inflections.note", entry["inflections"]["note"], "note on the forms"
    for i, s in enumerate(entry.get("senses") or []):
        yield from body("senses[%d]." % i, s, "sense %s, " % s.get("n"))
        for j, sub in enumerate(s.get("subsenses") or []):
            yield from body("senses[%d].subsenses[%d]." % (i, j), sub, "sense %s%s, " % (s.get("n"), sub.get("letter") or ""))
    for i, ph in enumerate(entry.get("phrases") or []):
        yield from body("phrases[%d]." % i, ph, 'phrase "%s", ' % ph.get("text"))
    if entry.get("usage_note"):
        yield "usage_note", entry["usage_note"], "note on usage"
    if (entry.get("synonym_discrimination") or {}).get("note"):
        yield "synonym_discrimination.note", entry["synonym_discrimination"]["note"], "note on similar words"
    for i, x in enumerate(entry.get("learner_errors") or []):
        if x.get("note"):
            yield "learner_errors[%d].note" % i, x["note"], 'note on the mistake "%s"' % x.get("incorrect")
    yield from notes("word_family", entry.get("word_family"), "note on the related word %s")
    yield from notes("see_also", entry.get("see_also"), "note on the related word %s")
    if (entry.get("etymology") or {}).get("text"):
        yield "etymology.text", entry["etymology"]["text"], "note on the origin of the word"
    yield from for_translators("", entry, "")


def text_items(entry):
    """``(path, text, label)`` for every text whose words are linked; the label of an example is empty."""
    for path, text in example_items(entry):
        yield path, text, ""
    yield from prose_items(entry)


class SenseLinker:
    """The dictionary seen as options for the words of a sentence."""

    def __init__(self, entries, no_link=None):
        self.by_slug = {e["slug"]: e for e in entries if not eexlib.is_redirect_stub(e)}
        self.index = link_words.build_index(self.by_slug.values(), no_link=no_link)
        vocab = eexlib.load_vocab()
        self.pos_label = {code: (info or {}).get("label") or code for code, info in (vocab.get("pos") or {}).items()
                          if isinstance(info, dict)}
        self.phrasal = {}           # verb headword key -> [(slug, [particle, ...])]
        for slug, e in self.by_slug.items():
            words = link_words.form_key(e["headword"]).split(" ")
            if e.get("pos") == "phrv" and len(words) > 1:
                self.phrasal.setdefault(words[0], []).append((slug, words[1:]))
        self.aux = {}               # headword key -> [auxiliary entry]: "is" is listed as a form of be-v only
        for slug, e in self.by_slug.items():
            if e.get("pos") == "aux":
                self.aux.setdefault(self.index.slug_hw[slug], []).append(slug)
        self._options, self._lemmas = {}, {}
        self.phrases = {}           # lemma of one of its words -> [(option, [lemmas of each word], all of them)]
        for slug, e in self.by_slug.items():
            for ph in e.get("phrases") or []:
                text = link_words.form_key(ph.get("text") or "").replace(" to do something", " to")     # "in order to do something"
                words = [w for w in text.split(" ") if w and w not in PHRASE_SLACK]
                if len(words) < 2:
                    continue
                sets = [self.lemmas(w) for w in words]
                option = {"id": "%s~%s" % (slug, ph.get("sub_id")),
                          "text": 'phrase "%s": %s' % (ph.get("text"), plain(ph.get("definition")))}
                for lemma in min(sets, key=lambda s: sum(len(self.phrases.get(x, ())) for x in s)):
                    self.phrases.setdefault(lemma, []).append((option, sets, frozenset().union(*sets)))

    # -- options ----------------------------------------------------------

    def sense_options(self, slug):
        """Every sense and subsense of an entry as ``{"id", "text"}``."""
        if slug in self._options:
            return self._options[slug]
        e = self.by_slug[slug]
        pos = self.pos_label.get(e.get("pos"), e.get("pos") or "")
        if e.get("pos") == "phrv":
            pos = "phrasal verb %s" % e["headword"]
        out = []
        for s in e.get("senses") or []:
            sign = (s.get("signpost") or "").strip()
            lead = "%s, %s" % (pos, sign) if sign else pos
            out.append({"id": "%s#%s" % (slug, s["n"]), "text": "%s: %s" % (lead, plain(s.get("definition")))})
            for sub in s.get("subsenses") or []:
                out.append({"id": "%s#%s%s" % (slug, s["n"], sub.get("letter") or ""),
                            "text": "%s: %s" % (lead, plain(sub.get("definition")))})
        self._options[slug] = out
        return out

    def phrases_in(self, sentence):
        """``[(option, lemmas of its words)]`` for every phrase whose words all stand in the sentence (a list of
        lemma sets), by id."""
        found, everything = {}, set().union(*sentence)
        for lemma in everything:
            for option, sets, words in self.phrases.get(lemma, ()):
                if option["id"] in found or any(wanted.isdisjoint(everything) for wanted in sets):
                    continue
                free = list(sentence)
                for wanted in sets:
                    hit = next((t for t in free if t & wanted), None)
                    if hit is None:
                        break
                    free.remove(hit)
                else:
                    found[option["id"]] = (option, words)
        return [found[i] for i in sorted(found)]

    def lemmas(self, key):
        """The headword keys one normalized word can belong to, and the word itself."""
        if key not in self._lemmas:
            base = link_words.POSSESSIVE_RE.sub(r"\1", key)
            base = eexlib.split_clitic(base)[0]
            self._lemmas[key] = frozenset({base} | set(self._hits(base)))
        return self._lemmas[key]

    def _hits(self, key):
        """``{headword key: slugs}`` for a word: its listed forms, else its lemmas."""
        hit = self.index.forms.get(FORMS_OF_BE.get(key, key))
        if hit:
            return {k: set(v) for k, v in hit.items()}
        if " " in key or "'" in key or key in link_words.FUNCTION_WORDS:
            return {}
        found = {}
        for cand in self.index.lemmatizer(key):
            info = self.index.headwords.get(link_words.form_key(cand))
            if info is not None:
                found[link_words.form_key(cand)] = set(info["slugs"])
        return found

    # -- the words of a sentence -------------------------------------------

    def words(self, text, self_slug, prose=False):
        """The linkable words of one text: ``{"start", "end", "word", "slugs", "options"}`` in order.

        ``start`` and ``end`` are offsets in the source text, marks included.  ``**bold**`` marks the
        headword in an example (skipped) and a word that is talked about in ``prose`` (kept).
        """
        self_key = self.index.slug_hw.get(self_slug)
        closed = [(s, e) for kind, _i, s, e in eexlib.iter_markup(text) if kind == "b" and not prose]
        closed += [m.span() for m in link_words.OVERRIDE_RE.finditer(text)]
        tokens = list(link_words.WORD_RE.finditer(text))
        keys = [link_words._norm_token(t.group(0)) for t in tokens]
        lemmas = [self.lemmas(k) for k in keys]
        phrases = self.phrases_in(lemmas)
        out = []

        def add(i, span, slugs, end):
            ordered = sorted(slugs)
            options = [o for s in ordered for o in self.sense_options(s)]
            mine = set().union(*lemmas[i:i + span])
            options += [o for o, words in phrases if not mine.isdisjoint(words)]
            start = tokens[i].start()
            out.append({"start": start, "end": end, "word": text[start:end], "slugs": ordered, "options": options,
                        "span": span})

        i = 0
        while i < len(tokens):
            t = tokens[i]
            if any(s <= t.start() < e for s, e in closed):
                i += 1
                continue
            own = 0
            for span, slugs in self._multis(text, tokens, keys, i, closed):
                if self_slug in slugs:
                    own = span
                    break
                add(i, span, slugs, tokens[i + span - 1].end())
            if own:                     # the entry's own multi-word headword: nothing inside it is linked
                i += own
                continue
            base = link_words.POSSESSIVE_RE.sub(r"\1", keys[i])
            hits = {} if base in self.index.no_link else self._hits(base)
            slugs = set() if self_key in hits else set().union(*hits.values()) if hits else set()
            if slugs:
                slugs |= {s for hw in hits for s in self.aux.get(hw, ())}
                slugs |= {s for hw in hits for s in self._separated(hw, keys, i) if s != self_slug}
            if slugs and self_slug not in slugs:
                add(i, 1, slugs, t.start() + len(base) if len(base) < len(keys[i]) else t.end())
            i += 1
        return out

    def _multis(self, text, tokens, keys, i, closed):
        """``(span, slugs)`` of every multi-word headword that could start at token ``i``, longest first."""
        if keys[i] not in self.index.multi_first:
            return
        for span in range(min(self.index.max_tokens, len(tokens) - i), 1, -1):
            gaps = (text[tokens[j].end():tokens[j + 1].start()] for j in range(i, i + span - 1))
            if not all(link_words.SOFT_SEP_RE.match(g) for g in gaps):
                continue
            if any(s <= tokens[i + span - 1].start() < e for s, e in closed):
                continue
            hit = self.index.forms.get(" ".join(keys[i:i + span]))
            if hit:
                yield span, set().union(*hit.values())

    def _separated(self, hw_key, keys, i):
        """Phrasal verbs of ``hw_key`` whose particles follow, in order, within PARTICLE_REACH words."""
        for slug, particles in self.phrasal.get(hw_key, ()):
            pos = i
            for p in particles:
                try:
                    pos = keys.index(p, pos + 1, i + 1 + PARTICLE_REACH + len(particles))
                except ValueError:
                    break
            else:
                yield slug

    # -- calls --------------------------------------------------------------

    def batches(self, slug):
        """The entry's texts as call-sized lists of ``{"path", "text", "label", "words"}``."""
        return pack({"path": path, "text": text, "label": label, "words": self.words(text, slug, bool(label))}
                    for path, text, label in text_items(self.by_slug[slug]))

    def head(self, slug):
        """The lines that tell a call about prose which entry the prose belongs to."""
        e = self.by_slug[slug]
        return ["ENTRY", "%s (%s)" % (e["headword"], self.pos_label.get(e.get("pos"), e.get("pos") or ""))] + [
            "  %s %s" % (tid[len(slug) + 1:], plain(text)) for tid, text in target_texts(e) if "#" in tid] + [""]


def pack(sentences):
    """Call-sized batches: at most MAX_ITEMS words, and examples (no label) never with prose."""
    batch, size = [], 0
    for sent in sentences:
        if not sent["words"]:
            continue
        if batch and (size + len(sent["words"]) > MAX_ITEMS or bool(sent["label"]) != bool(batch[0]["label"])):
            yield batch
            batch, size = [], 0
        batch.append(sent)
        size += len(sent["words"])
    if batch:
        yield batch


def list_name(n):
    """0 -> A, 25 -> Z, 26 -> AA ..."""
    name = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        name = chr(65 + r) + name
    return name


def build_prompt(batch, head=()):
    """``(user prompt, items)``; item ``n`` (from 1) is ``items[n-1]`` = ``(sentence, word, options)``.
    ``head`` (``SenseLinker.head``) opens a prompt about prose."""
    lists = {}                      # tuple of slugs -> {"name", "words", "options"}
    for sent in batch:
        for w in sent["words"]:
            group = lists.setdefault(tuple(w["slugs"]), {"name": list_name(len(lists)), "options": [], "ids": set()})
            for o in w["options"]:
                if o["id"] not in group["ids"]:
                    group["ids"].add(o["id"])
                    group["options"].append(o)
    prose = bool(batch[0].get("label"))
    lines = (list(head) if prose else []) + ["WORD LISTS"]
    for slugs, group in lists.items():
        heads = sorted({link_words.headword_from_slug(s) for s in slugs})
        lines.append("[%s] %s" % (group["name"], ", ".join(heads)))
        lines += ["  %d %s" % (n, o["text"]) for n, o in enumerate(group["options"], 1)]
    lines += ["", "LINES" if prose else "SENTENCES"]
    items = []
    for sent in batch:
        lines.append("<%s> %s" % (sent["label"], plain(sent["text"], marks=True)) if prose else plain(sent["text"]))
        cells = []
        seen = {}
        for w in sent["words"]:
            group = lists[tuple(w["slugs"])]
            items.append((sent, w, group["options"]))
            key = w["word"].lower()
            seen[key] = seen.get(key, 0) + 1
            nth = " (number %d in the %s)" % (seen[key], "line" if prose else "sentence") if seen[key] > 1 else ""
            cells.append("%d %s%s [%s]" % (len(items), w["word"], nth, group["name"]))
        lines.append("  " + "; ".join(cells))
    return "\n".join(lines), items


def read_reply(reply, items):
    """The chosen target of every item, in order: an option id, ``none``, or ``invalid``."""
    out = []
    for n, (_sent, _w, options) in enumerate(items, 1):
        value = reply.get(str(n)) if isinstance(reply, dict) else None
        if isinstance(value, str) and re.fullmatch(r"\s*\d+\s*", value):
            value = int(value)
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= len(options):
            out.append(INVALID)
        else:
            out.append(options[value - 1]["id"] if value else NONE)
    return out


def link_entry(linker, slug, model, reasoning=None, call=None, run_id=None):
    """Ask ``model`` about every linkable word of ``slug``; the result as a dict."""
    model = openrouter.model_for(model)
    call = call or openrouter.call_with_budget      # one ledger record a call; pass a Meter for many entries
    reasoning = reasoning or openrouter.reasoning_for(model)
    links, usage = [], {"calls": 0, "cost_usd": 0.0, "tokens_in": 0, "tokens_out": 0}
    for batch in linker.batches(slug):
        prompt, items = build_prompt(batch, linker.head(slug))
        system = SYSTEM + PROSE_SYSTEM if batch[0].get("label") else SYSTEM
        thinking = 0 if reasoning.get("enabled") is False else 8000
        max_tokens = 200 + 10 * len(items) + thinking
        estimate = openrouter.estimate_cost(model, int((len(system) + len(prompt)) / CHARS_PER_TOKEN),
                                            10 * len(items) + thinking // 6)
        try:
            r = call(model, [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                     "sense links %s" % slug, estimate, max_tokens=max_tokens, temperature=0, reasoning=reasoning,
                     response_format={"type": "json_object"}, run_id=run_id)
        except openrouter.OpenRouterError as err:
            print("link_senses: %s: %s" % (slug, err), file=sys.stderr)
            r = {"text": "", "cost": 0.0, "tokens_in": 0, "tokens_out": 0}
        try:
            reply = openrouter.parse_json_reply(r["text"])
        except ValueError:
            reply = None                # the bill is already recorded; every item of the call is invalid
        usage["calls"] += 1
        usage["cost_usd"] = round(usage["cost_usd"] + r["cost"], 6)
        usage["tokens_in"] += r["tokens_in"]
        usage["tokens_out"] += r["tokens_out"]
        for (sent, w, options), target in zip(items, read_reply(reply, items)):
            links.append({"path": sent["path"], "start": w["start"], "end": w["end"], "word": w["word"],
                          "target": target, "options": len(options)})
    return {"slug": slug, "model": model, "usage": usage, "links": links}


def settle(words, targets):
    """``[(word, target)]`` that count: a multi-word unit that was chosen hides everything inside it,
    and an invalid answer is dropped."""
    out, covered = [], -1
    for w, target in zip(words, targets):
        if w["start"] < covered or target == INVALID:
            continue
        out.append((w, target))
        if w["span"] > 1 and target != NONE:
            covered = w["end"]
    return out


# --------------------------------------------------------------------------
# The store
# --------------------------------------------------------------------------

def digest(text, n=10):
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()[:n]


def links_path(slug, root=None):
    return Path(root or eexlib.ROOT) / "links" / eexlib.shard(slug) / (slug + ".json")


def load_links(slug, root=None):
    """``{sentence hash: {"at", "links"}}`` of an entry (empty when nothing is chosen yet)."""
    try:
        data = eexlib.load_json(links_path(slug, root))
    except (OSError, ValueError):
        return {}
    return data.get("sentences") or {}


def save_links(slug, sentences, model, root=None):
    path = links_path(slug, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = ",\n".join("  %s: %s" % (json.dumps(k), json.dumps(sentences[k])) for k in sorted(sentences))
    path.write_text('{\n"slug": %s,\n"model": %s,\n"sentences": {\n%s\n}\n}\n' % (json.dumps(slug), json.dumps(model), rows),
                    encoding="utf-8")


class Targets:
    """Every sense and phrase a link can point to, with the hash of its definition."""

    def __init__(self, entries):
        self.hash = {}              # target id -> definition hash
        self.by_hash = {}           # (slug, definition hash) -> target id
        for e in entries:
            for tid, text in target_texts(e):
                h = digest(plain(text), 6)
                self.hash[tid] = h
                self.by_hash.setdefault((target_slug(tid), h), tid)

    def now(self, target, h):
        """The id a stored target has today (a renumbered sense is followed), or None when its definition changed."""
        if self.hash.get(target) == h:
            return target
        return self.by_hash.get((target_slug(target), h))


def target_slug(target):
    return re.split("[#~]", target, maxsplit=1)[0]


def target_texts(entry):
    """``(target id, definition)`` for every sense, subsense, and phrase of an entry."""
    slug = entry["slug"]
    for s in entry.get("senses") or []:
        yield "%s#%s" % (slug, s.get("n")), s.get("definition") or ""
        for sub in s.get("subsenses") or []:
            yield "%s#%s%s" % (slug, s.get("n"), sub.get("letter") or ""), sub.get("definition") or ""
    for ph in entry.get("phrases") or []:
        yield "%s~%s" % (slug, ph.get("sub_id")), ph.get("definition") or ""


def current_choices(record, targets):
    """``{(start, end): target or None}`` for the choices of one sentence that still hold."""
    out = {}
    for start, end, target, h in (record or {}).get("links") or []:
        if target == NONE:
            out[start, end] = None
        else:
            now = targets.now(target, h)
            if now:
                out[start, end] = now
    return out


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def seen_state(entries):
    """What ``seen.tsv`` tracks: ``{slug or phrase id: (number of senses and subsenses, hash of the definitions)}``."""
    out = {}
    for e in entries:
        senses = []
        for tid, text in target_texts(e):
            if "~" in tid:
                out[tid] = (1, digest(plain(text), 6))
            else:
                senses.append(digest(plain(text), 6))
        out[e["slug"]] = (len(senses), digest(" ".join(sorted(senses)), 6))
    return out


def refresh_seen(entries, root=None, stamp=None, save=True):
    """Bring ``links/seen.tsv`` up to date; ``{key: (time it last grew, time its definitions last changed)}``."""
    path = Path(root or eexlib.ROOT) / "links" / "seen.tsv"
    old = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines()[1:]:
            key, n, h, grew, changed = line.split("\t")
            old[key] = (int(n), h, grew, changed)
    stamp = stamp or now_iso()
    new = {}
    for key, (n, h) in seen_state(entries).items():
        was = old.get(key)
        new[key] = (n, h, was[2] if was and n <= was[0] else stamp, was[3] if was and h == was[1] else stamp)
    if save and new != old:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("key\tn\thash\tgrew\tchanged\n" + "".join("%s\t%d\t%s\t%s\t%s\n" % (k, *new[k]) for k in sorted(new)),
                        encoding="utf-8")
    return {k: v[2:] for k, v in new.items()}


def due_words(words, record, targets, since):
    """The words of a sentence that need a choice: never answered, their sense reworded or gone, or an entry
    or phrase they could belong to newer than the choice (for a word that nothing fitted, reworded is enough)."""
    if not record:
        return list(words)
    chosen = current_choices(record, targets)
    due, covered = [], -1
    for w in words:
        if w["start"] < covered:
            continue
        key = (w["start"], w["end"])
        which = 1 if key in chosen and chosen[key] is None else 0
        newer = any(since.get(k, ("", ""))[which] > record["at"]
                    for k in {o["id"] if "~" in o["id"] else target_slug(o["id"]) for o in w["options"]})
        if key not in chosen or newer:
            due.append(w)
        elif w["span"] > 1 and chosen[key]:
            covered = w["end"]
    # a unit asked about again may turn out not to be one: ask about the words inside it too
    inside = [w for w in words if w not in due and any(d["span"] > 1 and d["start"] <= w["start"] and w["end"] <= d["end"] for d in due)]
    return [w for w in words if w in due or w in inside]


class Only:
    """The batches of an entry cut down to the words that are due (``{path: [word, ...]}``)."""

    def __init__(self, linker, texts, due):
        self.head, self.texts, self.due = linker.head, texts, due

    def batches(self, _slug):
        return pack({"path": path, "text": self.texts[path][0], "label": self.texts[path][1], "words": words}
                    for path, words in self.due.items())


class Updater:
    """One pass: find what is due, ask, store."""

    def __init__(self, entries, root=None, call=None, model=None):
        self.root = root
        self.linker = SenseLinker(entries)
        self.targets = Targets(entries)
        self.stamp = now_iso()
        self.since = refresh_seen(entries, root, self.stamp)
        self.call, self.model = call, model or openrouter.model_for(ROLE)

    def due(self, slug):
        """``({path: (text, label)}, due words by path)`` of one entry."""
        stored = load_links(slug, self.root)
        texts = {path: (text, label) for path, text, label in text_items(self.linker.by_slug[slug])}
        out, asked = {}, set()
        for path, (text, label) in texts.items():
            if text in asked:           # the same sentence twice in an entry shares its links
                continue
            asked.add(text)
            words = due_words(self.linker.words(text, slug, bool(label)), stored.get(digest(text)), self.targets, self.since)
            if words:
                out[path] = words
        return texts, out

    def run_entry(self, slug, due=None):
        """Ask about the due words of ``slug`` and store the answers; ``(words asked, unanswered, cost)``."""
        texts, words = due or self.due(slug)
        stored = load_links(slug, self.root)
        sentences = {k: v for k, v in stored.items() if k in {digest(t) for t, _label in texts.values()}}
        cost = asked = missing = 0
        if words:
            result = link_entry(Only(self.linker, texts, words), slug, self.model, REASONING, self.call)
            cost = result["usage"]["cost_usd"]
            answers = {}
            for x in result["links"]:
                answers.setdefault(x["path"], []).append(x["target"])
            for path, ws in words.items():
                got = answers.get(path) or [INVALID] * len(ws)
                asked += len(ws)
                missing += got.count(INVALID)
                if all(t == INVALID for t in got):
                    continue            # nothing learned: the old record stays, and stays due
                self.store(sentences, texts[path][0], ws, got)
        if sentences != stored:
            save_links(slug, sentences, self.model, self.root)
        return asked, missing, cost

    def store(self, sentences, text, words, got):
        key = digest(text)
        spans = [(w["start"], w["end"]) for w in words]
        rows = {}
        for (start, end), target in current_choices(sentences.get(key), self.targets).items():
            if not any(s <= start and end <= e for s, e in spans):
                rows[start, end] = target or NONE
        for w, target in settle(words, got):
            rows[w["start"], w["end"]] = target
        sentences[key] = {"at": self.stamp, "links": [[s, e, t, self.targets.hash.get(t, "")] for (s, e), t in sorted(rows.items())]}


def order(entries, root=None):
    """The order of work: entries already linked (a change is quick to put right), then those of the last
    two days, then the rest by frequency band."""
    recent = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=2)).strftime("%Y-%m-%d")

    def key(e):
        created = str((e.get("provenance") or {}).get("created") or "")
        group = 0 if links_path(e["slug"], root).is_file() else 1 if created >= recent else 2
        return group, int((e.get("frequency") or {}).get("band") or 9), e["slug"]
    return [e["slug"] for e in sorted(entries, key=key)]


# --------------------------------------------------------------------------
# Gaps: what the dictionary lacks
# --------------------------------------------------------------------------

def find_gaps(linker, targets, root=None):
    """``[(word, kind, entry, sentence)]``: every word of a text (NO_GAPS aside) with no entry and no queue row (one row a
    word), or with no fitting option (one row a sentence)."""
    out, no_entry = {}, {}
    listed = {link_words.form_key(row["headword"]) for row in eexlib.load_queue_rows(root or eexlib.ROOT)}
    for slug, e in linker.by_slug.items():
        stored = load_links(slug, root)
        for path, text, _label in text_items(e):
            if NO_GAPS.search(path):
                continue
            bare = AFFIX_RE.sub(" . ", eexlib.strip_markup(link_words.OVERRIDE_RE.sub(" . ", text)))
            for m in link_words.WORD_RE.finditer(bare):
                raw = m.group(0)
                key = eexlib.split_clitic(link_words._norm_token(raw))[0]
                if raw[0].isupper() or not key.isalpha() or len(key) < 2 or key in no_entry:
                    continue            # a capital: a name, or a first word that other sentences will show
                if key in linker.index.no_link or listed & {key, *link_words.rule_lemmas(key)}:
                    continue            # never linked, or on the to-do list already
                if not linker._hits(key):
                    no_entry[key] = (slug, plain(text))
            for (start, end), target in current_choices(stored.get(digest(text)), targets).items():
                if target is None:
                    word = link_words.form_key(text[start:end])
                    if linker.index.forms.get(word) and " " in word:
                        continue        # only not that unit here; its single words have their own choice
                    out[word, "no-sense", slug, plain(text)] = None
    for word, (slug, text) in no_entry.items():
        out[word, "no-entry", slug, text] = None
    return list(out)


def gaps_path(root=None):
    return Path(root or eexlib.ROOT) / "links" / "gaps.tsv"


def load_gaps(root=None):
    try:
        with open(gaps_path(root), encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    except OSError:
        return []


def save_gaps(rows, root=None):
    path = gaps_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = sorted(rows, key=lambda r: (r["word"], r["kind"], r["entry"], r["sentence"]))
    path.write_text("\n".join(["\t".join(GAP_FIELDS)] + ["\t".join(r[f].replace("\t", " ") for f in GAP_FIELDS) for r in rows]) + "\n",
                    encoding="utf-8")


def refresh_gaps(linker, targets, root=None):
    """Rewrite ``links/gaps.tsv``: rows whose word now has its link go, new ones come in as ``open``."""
    old = load_gaps(root)
    by_row = {(r["word"], r["kind"], r["entry"], r["sentence"]): r for r in old}
    by_word = {r["word"]: r for r in old if r["kind"] == "no-entry"}
    rows = []
    for word, kind, slug, sentence in find_gaps(linker, targets, root):
        was = by_row.get((word, kind, slug, sentence)) or (by_word.get(word) if kind == "no-entry" else None)
        rows.append(was or {"word": word, "kind": kind, "entry": slug, "sentence": sentence, "status": "open", "note": "",
                            "added": now_iso()[:10]})
    save_gaps(rows, root)
    return rows


def show_gaps(rows, n):
    """The ``n`` words with most open rows, meanings that exist nowhere before words with no entry."""
    words = {}
    for r in rows:
        words.setdefault(r["word"], []).append(r)
    waiting = [w for w in words if any(r["status"] == "open" for r in words[w])]
    waiting.sort(key=lambda w: (all(r["kind"] == "no-entry" for r in words[w] if r["status"] == "open"),
                                -sum(r["status"] == "open" for r in words[w]), w))
    for w in waiting[:n]:
        opened = [r for r in words[w] if r["status"] == "open"]
        print("%s  (%s, %d open)" % (w, opened[0]["kind"], len(opened)))
        for r in opened[:4]:
            print("    %s: %s" % (r["entry"], r["sentence"]))
        for note in sorted({"%s: %s" % (r["status"], r["note"]) for r in words[w] if r["status"] != "open"}):
            print("    decided before: %s" % note)
    print("%d words waiting, %d rows in all" % (len(waiting), len(rows)))


def show(linker, slug):
    for batch in linker.batches(slug):
        for sent in batch:
            print("%s  %s" % (sent["path"], plain(sent["text"])))
            for w in sent["words"]:
                print("    %s" % w["word"])
                for o in w["options"]:
                    print("        %-28s %s" % (o["id"], o["text"]))


def in_threads(work, items, jobs):
    """``work(item)`` for every item, in order, ``jobs`` at a time; the first error ends the pass and is raised.
    Plain threads: concurrent.futures needs the standard ``queue``, which tools/queue.py shadows here."""
    todo, lock, errors = iter(items), threading.Lock(), []

    def worker():
        while not errors:
            with lock:
                item = next(todo, None)
            if item is None:
                return
            try:
                work(item)
            except Exception as err:    # noqa: BLE001 - raised below
                errors.append(err)

    threads = [threading.Thread(target=worker) for _ in range(jobs)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if errors:
        raise errors[0]


def first_pass(spend, ledger):
    """Is the first pass over the existing entries under way?  It is while the owner's raised daily cap is in force."""
    return float(spend.load_ledger(ledger)[0]["daily_cap_usd"]) > spend.DEFAULT_CAP_USD


def cycle_limit(config, under_way):
    """What one call may spend: more during the first pass."""
    usual = float(config.get("max_usd_per_cycle", 1.5))
    return float(config.get("first_pass_max_usd_per_cycle", usual)) if under_way else usual


def end_first_pass(spend, ledger, stopped, unanswered):
    """Put the standing daily cap back once a pass over every entry ran to its end; True when it did."""
    if stopped or unanswered > FIRST_PASS_LEFT or not first_pass(spend, ledger):
        return False
    spend.set_cap(ledger, spend.DEFAULT_CAP_USD)
    return True


def update(args):
    entries = link_words.published_entries()
    config = (eexlib.load_json(eexlib.ROOT / "config" / "routine-config.json").get("sense_links") or {})
    reserve = args.reserve if args.reserve is not None else float(config.get("daily_reserve_usd", 4))
    meter = Meter("sense links")
    limit = args.max_usd if args.max_usd is not None else cycle_limit(config, first_pass(meter.spend, meter.ledger))
    up = Updater(entries, call=lambda *a, **kw: meter(*a, extra=FLEX, timeout=600, **kw))
    up.linker.index.lemmatizer          # built once, before the threads
    slugs = args.slugs or order(entries)
    unknown = [s for s in slugs if s not in up.linker.by_slug]
    if unknown:
        print("no reviewed entry: %s" % ", ".join(unknown), file=sys.stderr)
        return 1
    total = {"entries": 0, "words": 0, "unanswered": 0, "usd": 0.0}
    lock, stop, failed, running = threading.Lock(), [], [], []

    def one(slug):
        if stop:
            return
        due = up.due(slug)
        if not due[1]:
            up.run_entry(slug, due)     # drops the links of sentences that are gone
            return
        with lock:
            # what the calls under way will cost, at the average so far (a guess of two cents before the first)
            coming = (len(running) + 1) * (total["usd"] / total["entries"] if total["entries"] else 0.02)
            left = meter.left() - coming
            if total["usd"] + coming > limit or left < reserve:
                stop.append("the limit is near: US$%.2f of %.2f, and US$%.2f left today (US$%.2f kept back)"
                            % (total["usd"] + coming, limit, left, reserve))
                return
            running.append(slug)
        try:
            asked, missing, cost = up.run_entry(slug, due)
        except RuntimeError as err:
            stop.append(str(err))
            return
        with lock:
            running.remove(slug)
            for k, v in (("entries", 1), ("words", asked), ("unanswered", missing), ("usd", cost)):
                total[k] += v
            failed[:] = failed + [slug] if missing == asked else []
            if len(failed) >= 10:
                stop.append("ten entries in a row got no answer (last: %s)" % slug)

    try:
        in_threads(one, slugs, max(1, args.jobs))
    finally:
        meter.close()
    rows = refresh_gaps(up.linker, up.targets)
    print("sense links: %(entries)d entries, %(words)d words asked, %(unanswered)d unanswered, US$%(usd).4f" % total)
    if stop:
        print("stopped: %s" % stop[0])
    print("%d of %d entries have links; %d gap rows open" % (
        sum(links_path(e["slug"]).is_file() for e in entries), len(entries), sum(r["status"] == "open" for r in rows)))
    if not args.slugs and end_first_pass(meter.spend, meter.ledger, bool(stop), total["unanswered"]):
        print("FIRST PASS FINISHED: every entry has its links, and the daily cap is back to US$%.2f. Tell the owner, and "
              "bring config/budget.md and NEXT.md up to date." % meter.spend.DEFAULT_CAP_USD)
    return 0


def status():
    entries = link_words.published_entries()
    linker, targets, since = SenseLinker(entries), Targets(entries), refresh_seen(entries, save=False)
    count = {"examples": [0, 0, 0], "definitions, collocations, notes": [0, 0, 0]}
    for e in entries:
        stored = load_links(e["slug"])
        for _path, text, label in text_items(e):
            record = stored.get(digest(text))
            links = (record or {}).get("links") or []
            row = count["definitions, collocations, notes" if label else "examples"]
            row[0] += len(links)
            row[1] += sum(x[2] == NONE for x in links)
            row[2] += len(due_words(linker.words(text, e["slug"], bool(label)), record, targets, since))
    print("%d of %d entries have links" % (sum(links_path(e["slug"]).is_file() for e in entries), len(entries)))
    for name, row in count.items():
        print("%s: %d words chosen (%d of them none), %d due" % (name, *row))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("update", help="choose what is missing or out of date (paid)")
    p.add_argument("slugs", nargs="*", help="these entries only (default: all, most urgent first)")
    p.add_argument("--max-usd", type=float, help="spend at most about this much (default: config/routine-config.json)")
    p.add_argument("--reserve", type=float, help="stop when this much of the day's budget is left (default: the same file)")
    p.add_argument("--jobs", type=int, default=16, help="entries asked about at once (default 16)")
    sub.add_parser("status", help="how much is chosen, missing, and out of date")
    p = sub.add_parser("gaps", help="words that no entry or sense covers")
    p.add_argument("--n", type=int, default=10)
    p.add_argument("--set", nargs=2, metavar=("WORD", "STATUS"), help="settle every open row of a word: %s" % ", ".join(GAP_STATUSES))
    p.add_argument("--note", default="", help="what was decided, e.g. the queue row (with --set)")
    for name, text in (("show", "print the words and their options"), ("prompt", "print the prompts")):
        sub.add_parser(name, help=text).add_argument("slugs", nargs="+")
    args = ap.parse_args(argv)

    if args.command == "update":
        return update(args)
    if args.command == "status":
        return status()
    if args.command == "gaps":
        rows = load_gaps()
        if not args.set:
            show_gaps(rows, args.n)
            return 0
        word, new = args.set[0].lower(), args.set[1]
        hit = [r for r in rows if r["word"] == word and r["status"] == "open"]
        if new not in GAP_STATUSES or not hit:
            print("no open row for %r" % word if new in GAP_STATUSES else "status must be one of %s" % ", ".join(GAP_STATUSES), file=sys.stderr)
            return 1
        for r in hit:
            r["status"], r["note"] = new, args.note
        save_gaps(rows)
        print("%s: %d row(s) -> %s" % (word, len(hit), new))
        return 0
    linker = SenseLinker(link_words.published_entries())
    for slug in args.slugs:
        if slug not in linker.by_slug:
            print("no reviewed entry: %s" % slug, file=sys.stderr)
            return 1
        if args.command == "show":
            show(linker, slug)
        else:
            for batch in linker.batches(slug):
                print(build_prompt(batch, linker.head(slug))[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
