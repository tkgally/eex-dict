#!/usr/bin/env python3
"""Sense linker: for each word of an example sentence that has an entry, ask a
model which entry and sense the word has there, or whether none fits.

    python3 tools/link_senses.py --show <slug>                         # the words and their options; no call
    python3 tools/link_senses.py --prompt <slug>                       # the exact prompt(s); no call
    python3 tools/link_senses.py --model <slug or role> --out DIR <slugs>   # paid: one JSON file per entry in DIR

**Pilot tool (2026-12-31, experiments/sense-links-v1).** Nothing in the pipeline
or the site reads its output, and it never writes to entries/.  ``--out`` is
required and should be a directory under .tmp/ or an experiment.

How it works
------------
* Words are found the way tools/link_words.py finds them (the same index, the
  same closed ``no_link_words`` list, multi-word headwords first, the entry's own
  headword and ``[[slug|text]]`` overrides skipped), with one difference: a form
  that belongs to several headwords (*left*, *found*, *people*) is kept, because
  a chosen sense settles which one is meant.
* The options of a word are every sense and subsense of every entry it could
  belong to, plus two kinds that are offered only when the sentence contains
  their words: a phrase of any entry that the word is part of (*kept* and
  *temper* both get *keep your temper*), and a separated phrasal verb (*put* the
  box *down*).
* One call covers one entry's examples (at most MAX_ITEMS words a call); the
  options of a word are listed once per call.  The reply is a JSON object, item
  number to option number, 0 for "none fits".  A missing or impossible answer is
  recorded as ``invalid``, never guessed.
* A target is ``<slug>#<sense>`` (``country-n#3``, ``get-v#2a``) or
  ``<slug>~<sub_id>`` for a phrase (``temper-n~keep-your-temper``).

Every paid call goes through the budget ledger (tools/openrouter.py).
Standard library only.
"""

import argparse
import json
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eexlib  # noqa: E402
import link_words  # noqa: E402
import openrouter  # noqa: E402

MAX_ITEMS = 60          # words asked about in one call
PARTICLE_REACH = 6      # how many words after the verb a separated particle may stand
CHARS_PER_TOKEN = 3.5   # for the cost estimate only
NONE = "none"
INVALID = "invalid"

# Words of a phrase that need not be in the sentence: placeholders, articles, and words that vary with the speaker.
PHRASE_SLACK = frozenset("""
a an the someone something somebody somewhere someone's something's your yours yourself one's oneself doing etc
""".split())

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

Reply with one JSON object and nothing else. Each key is an item number and each value an option number: {"1": 3, "2": 0}. \
Answer every item."""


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

def plain(text, headword_of=None):
    """Prose with the inline marks and link overrides reduced to their visible text."""
    def shown(m):
        if m.group(2):
            return m.group(2)
        return (headword_of or link_words.headword_from_slug)(m.group(1))
    return link_words.OVERRIDE_RE.sub(shown, eexlib.strip_markup(text))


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
        self.phrases = {}           # lemma -> [(slug, phrase, [lemmas of each word])]
        for slug, e in self.by_slug.items():
            for ph in e.get("phrases") or []:
                words = [w for w in link_words.form_key(ph.get("text") or "").split(" ") if w and w not in PHRASE_SLACK]
                if len(words) < 2:
                    continue
                sets = [self.lemmas(w) for w in words]
                for lemma in set().union(*sets):
                    self.phrases.setdefault(lemma, []).append((slug, ph, sets))

    # -- options ----------------------------------------------------------

    def sense_options(self, slug):
        """Every sense and subsense of an entry as ``{"id", "text"}``."""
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
        return out

    def phrase_options(self, word_lemmas, sentence):
        """The phrases a word is part of, when each of their words stands in the sentence (a list of lemma sets)."""
        found = {}
        for lemma in word_lemmas:
            for slug, ph, sets in self.phrases.get(lemma, ()):
                free = list(sentence)
                for wanted in sets:
                    hit = next((t for t in free if t & wanted), None)
                    if hit is None:
                        break
                    free.remove(hit)
                else:
                    found["%s~%s" % (slug, ph.get("sub_id"))] = 'phrase "%s": %s' % (ph.get("text"), plain(ph.get("definition")))
        return [{"id": i, "text": found[i]} for i in sorted(found)]

    def lemmas(self, key):
        """The headword keys one normalized word can belong to, and the word itself."""
        base = link_words.POSSESSIVE_RE.sub(r"\1", key)
        base = eexlib.split_clitic(base)[0]
        return {base} | set(self._hits(base))

    def _hits(self, key):
        """``{headword key: slugs}`` for a word: its listed forms, else its lemmas."""
        hit = self.index.forms.get(key)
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

    def words(self, text, self_slug):
        """The linkable words of one example: ``{"start", "end", "word", "slugs", "options"}`` in order.

        ``start`` and ``end`` are offsets in the source text, marks included.
        """
        self_key = self.index.slug_hw.get(self_slug)
        closed = [(s, e) for kind, _i, s, e in eexlib.iter_markup(text) if kind == "b"]
        closed += [m.span() for m in link_words.OVERRIDE_RE.finditer(text)]
        tokens = list(link_words.WORD_RE.finditer(text))
        keys = [link_words._norm_token(t.group(0)) for t in tokens]
        lemmas = [self.lemmas(k) for k in keys]
        out = []
        i = 0
        while i < len(tokens):
            t = tokens[i]
            if any(s <= t.start() < e for s, e in closed):
                i += 1
                continue
            span, slugs = self._multi(text, tokens, keys, i, closed)
            if span:
                end = tokens[i + span - 1].end()
            else:
                span = 1
                base = link_words.POSSESSIVE_RE.sub(r"\1", keys[i])
                hits = {} if base in self.index.no_link else self._hits(base)
                slugs = set() if self_key in hits else set().union(*hits.values()) if hits else set()
                end = t.start() + len(base) if len(base) < len(keys[i]) else t.end()
                if slugs:
                    slugs |= {s for hw in hits for s in self.aux.get(hw, ())}
                    slugs |= {s for hw in hits for s in self._separated(hw, keys, i) if s != self_slug}
            if self_slug in slugs:
                slugs = set()
            if slugs:
                ordered = sorted(slugs)
                options = [o for s in ordered for o in self.sense_options(s)]
                options += self.phrase_options(set().union(*lemmas[i:i + span]), lemmas)
                out.append({"start": t.start(), "end": end, "word": text[t.start():end],
                            "slugs": ordered, "options": options})
            i += span
        return out

    def _multi(self, text, tokens, keys, i, closed):
        """``(span, slugs)`` of the longest multi-word headword at token ``i``, else ``(0, set())``."""
        if keys[i] not in self.index.multi_first:
            return 0, set()
        for span in range(min(self.index.max_tokens, len(tokens) - i), 1, -1):
            gaps = (text[tokens[j].end():tokens[j + 1].start()] for j in range(i, i + span - 1))
            if not all(link_words.SOFT_SEP_RE.match(g) for g in gaps):
                continue
            if any(s <= tokens[i + span - 1].start() < e for s, e in closed):
                continue
            hit = self.index.forms.get(" ".join(keys[i:i + span]))
            if hit:
                return span, set().union(*hit.values())
        return 0, set()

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
        """The entry's examples as call-sized lists of ``{"path", "text", "words"}``."""
        batch, size = [], 0
        for path, text in example_items(self.by_slug[slug]):
            words = self.words(text, slug)
            if not words:
                continue
            if batch and size + len(words) > MAX_ITEMS:
                yield batch
                batch, size = [], 0
            batch.append({"path": path, "text": text, "words": words})
            size += len(words)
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


def build_prompt(batch):
    """``(user prompt, items)``; item ``n`` (from 1) is ``items[n-1]`` = ``(sentence, word, options)``."""
    lists = {}                      # tuple of slugs -> {"name", "words", "options"}
    for sent in batch:
        for w in sent["words"]:
            group = lists.setdefault(tuple(w["slugs"]), {"name": list_name(len(lists)), "options": [], "ids": set()})
            for o in w["options"]:
                if o["id"] not in group["ids"]:
                    group["ids"].add(o["id"])
                    group["options"].append(o)
    lines = ["WORD LISTS"]
    for slugs, group in lists.items():
        heads = sorted({link_words.headword_from_slug(s) for s in slugs})
        lines.append("[%s] %s" % (group["name"], ", ".join(heads)))
        lines += ["  %d %s" % (n, o["text"]) for n, o in enumerate(group["options"], 1)]
    lines += ["", "SENTENCES"]
    items = []
    for sent in batch:
        lines.append(plain(sent["text"]))
        cells = []
        seen = {}
        for w in sent["words"]:
            group = lists[tuple(w["slugs"])]
            items.append((sent, w, group["options"]))
            key = w["word"].lower()
            seen[key] = seen.get(key, 0) + 1
            nth = " (number %d in the sentence)" % seen[key] if seen[key] > 1 else ""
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
    """Ask ``model`` about every linkable word in the examples of ``slug``; the result as a dict."""
    model = openrouter.model_for(model)
    call = call or openrouter.call_with_budget      # one ledger record a call; pass a Meter for many entries
    reasoning = reasoning or openrouter.reasoning_for(model)
    links, usage = [], {"calls": 0, "cost_usd": 0.0, "tokens_in": 0, "tokens_out": 0}
    for batch in linker.batches(slug):
        prompt, items = build_prompt(batch)
        thinking = 0 if reasoning.get("enabled") is False else 6000
        max_tokens = 200 + 10 * len(items) + thinking
        estimate = openrouter.estimate_cost(model, int((len(SYSTEM) + len(prompt)) / CHARS_PER_TOKEN),
                                            10 * len(items) + thinking // 6)
        try:
            r = call(model, [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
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


def show(linker, slug):
    for batch in linker.batches(slug):
        for sent in batch:
            print("%s  %s" % (sent["path"], plain(sent["text"])))
            for w in sent["words"]:
                print("    %s" % w["word"])
                for o in w["options"]:
                    print("        %-28s %s" % (o["id"], o["text"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slugs", nargs="+")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--show", action="store_true", help="print the words and their options")
    mode.add_argument("--prompt", action="store_true", help="print the prompts")
    mode.add_argument("--model", help="an OpenRouter slug or a role of config/models.md (paid)")
    ap.add_argument("--out", type=Path, help="directory for the results (with --model)")
    ap.add_argument("--effort", choices=("low", "medium", "high"), help="reasoning effort (default: the model's review setting)")
    ap.add_argument("--jobs", type=int, default=6, help="calls in parallel (default 6)")
    args = ap.parse_args(argv)
    if args.model and not args.out:
        ap.error("--model needs --out")
    if args.out and (eexlib.ROOT / "entries") in [args.out.resolve(), *args.out.resolve().parents]:
        ap.error("--out may not be inside entries/")
    linker = SenseLinker(link_words.published_entries())
    unknown = [s for s in args.slugs if s not in linker.by_slug]
    if unknown:
        ap.error("no reviewed entry: %s" % ", ".join(unknown))
    if args.show:
        for slug in args.slugs:
            show(linker, slug)
        return 0
    if args.prompt:
        for slug in args.slugs:
            for batch in linker.batches(slug):
                print(build_prompt(batch)[0] + "\n")
        return 0
    args.out.mkdir(parents=True, exist_ok=True)
    reasoning = {"effort": args.effort} if args.effort else None
    todo = [s for s in args.slugs if not (args.out / (s + ".json")).exists()]
    linker.index.lemmatizer             # built once, before the threads
    meter = Meter("sense links")

    def one(slug):
        result = link_entry(linker, slug, args.model, reasoning, meter)
        eexlib.save_json(args.out / (slug + ".json"), result)
        return result

    results = []
    try:
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            for r in pool.map(one, todo):
                results.append(r)
    finally:
        meter.close()
    links = [x for r in results for x in r["links"]]
    print("%d entries (%d already done), %d words: %d linked, %d none, %d invalid; US$%.4f" % (
        len(results), len(args.slugs) - len(todo), len(links),
        sum(x["target"] not in (NONE, INVALID) for x in links),
        sum(x["target"] == NONE for x in links), sum(x["target"] == INVALID for x in links),
        sum(r["usage"]["cost_usd"] for r in results)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
