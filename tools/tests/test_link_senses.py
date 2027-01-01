#!/usr/bin/env python3
"""Tests for tools/link_senses.py on a small in-memory corpus; no network.

Run from the repository root:  python3 -m unittest discover -s tools/tests -t .
"""

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import eexlib  # noqa: E402
import link_senses as ls  # noqa: E402

_lemmatizer = ls.link_words.external_lemmatizer


def setUpModule():
    ls.link_words.external_lemmatizer = lambda known: None      # the built-in rules: loading lint_vocab's takes a second each time


def tearDownModule():
    ls.link_words.external_lemmatizer = _lemmatizer


def entry(headword, pos, senses, forms=None, phrases=()):
    return {
        "slug": eexlib.slugify(headword, pos, 1), "headword": headword, "pos": pos, "homograph": 1, "variants": [],
        "inflections": {"forms": forms or {}},
        "senses": [{"n": n, "signpost": s[0], "definition": s[1], "examples": [{"text": t} for t in s[2:]],
                    "subsenses": []} for n, s in enumerate(senses, 1)],
        "phrases": [{"sub_id": eexlib.slugify(t, "phr", 1)[:-4], "text": t, "definition": d, "examples": []} for t, d in phrases],
    }


CORPUS = [
    entry("country", "n", [("nation", "a nation"), ("outside towns", "land outside towns", "We walked in the **country**.")],
          {"plural": "countries"}),
    entry("leave", "v", [("go", "go away")], {"past_tense": "left"}),
    entry("left", "adj", [("side", "on the left side")]),
    entry("be", "v", [("describe", "describes")], {"past_tense": "was"}),
    entry("be", "aux", [("passive", "passive")]),
    entry("put", "v", [("place", "move to a place")]),
    entry("put down", "phrv", [("place", "stop holding")]),
    entry("temper", "n", [("nature", "how quickly someone gets angry", "He kept his temper in the country.")],
          phrases=[("keep your temper", "stay calm")]),
    entry("keep", "v", [("have", "continue to have")], {"past_tense": "kept"}),
]


class Words(unittest.TestCase):
    def setUp(self):
        self.linker = ls.SenseLinker(CORPUS)

    def ids(self, text, word, self_slug="none-n"):
        for w in self.linker.words(text, self_slug):
            if w["word"] == word:
                return [o["id"] for o in w["options"]]
        return None

    def test_every_sense_is_an_option(self):
        self.assertEqual(self.ids("Two countries met.", "countries"), ["country-n#1", "country-n#2"])

    def test_form_of_two_headwords_keeps_both(self):
        self.assertEqual(self.ids("He left early.", "left"), ["leave-v#1", "left-adj#1"])

    def test_auxiliary_is_offered_for_listed_forms(self):
        self.assertEqual(self.ids("It was sold.", "was"), ["be-aux#1", "be-v#1"])
        self.assertEqual(self.ids("They were sold.", "were"), ["be-aux#1", "be-v#1"])

    def test_separated_phrasal_verb(self):
        self.assertIn("put-down-phrv#1", self.ids("Put the heavy box down.", "Put"))
        self.assertNotIn("put-down-phrv#1", self.ids("Put the heavy box here.", "Put"))
        self.assertEqual(self.ids("Put down the box.", "Put down"), ["put-down-phrv#1"])

    def test_phrase_is_offered_to_each_of_its_words_only_when_all_are_there(self):
        self.assertIn("temper-n~keep-your-temper", self.ids("She kept her temper.", "kept"))
        self.assertIn("temper-n~keep-your-temper", self.ids("She kept her temper.", "temper"))
        self.assertNotIn("temper-n~keep-your-temper", self.ids("She kept her coat.", "kept"))

    def test_to_do_something_stands_for_any_verb(self):
        entries = CORPUS + [entry("order", "n", [("instruction", "an instruction")], phrases=[("in order to do something", "so that you can")])]
        words = ls.SenseLinker(entries).words("He ran in order to win.", "none-n")
        self.assertIn("order-n~in-order-to-do-something", [o["id"] for w in words if w["word"] == "order" for o in w["options"]])

    def test_own_headword_marks_overrides_and_no_link_words_are_skipped(self):
        words = self.linker.words("The **country** left [[keep-v|kept]] countries.", "country-n")
        self.assertEqual([w["word"] for w in words], ["left"])

    def test_offsets_point_into_the_source_text(self):
        text = "A **mark** and the country's edge."
        w = self.linker.words(text, "x-n")[0]
        self.assertEqual(text[w["start"]:w["end"]], "country")


class Replies(unittest.TestCase):
    def setUp(self):
        self.linker = ls.SenseLinker(CORPUS)

    def test_reply_is_read_strictly(self):
        batch = [{"path": "p", "text": "He left the country.", "words": self.linker.words("He left the country.", "x-n")}]
        prompt, items = ls.build_prompt(batch)
        self.assertIn("1 left [A]; 2 country [B]", prompt)
        self.assertEqual(ls.read_reply({"1": 1, "2": "2"}, items), ["leave-v#1", "country-n#2"])
        self.assertEqual(ls.read_reply({"1": 0, "2": 9}, items), [ls.NONE, ls.INVALID])
        self.assertEqual(ls.read_reply({"1": True}, items), [ls.INVALID, ls.INVALID])
        self.assertEqual(ls.read_reply(None, items), [ls.INVALID, ls.INVALID])

    def test_link_entry_with_a_stub_model(self):
        def call(model, messages, purpose, estimate, **kw):
            return {"text": json.dumps({"1": 3, "2": 2}), "cost": 0.001, "tokens_in": 10, "tokens_out": 5}
        r = ls.link_entry(self.linker, "temper-n", "x/y", {"enabled": False}, call)
        self.assertEqual([(x["word"], x["target"]) for x in r["links"]],
                         [("kept", "invalid"), ("country", "country-n#2")])
        self.assertEqual(r["usage"]["calls"], 1)


class Prose(unittest.TestCase):
    """Definitions, collocations, and notes: which texts, which words, and the prompt."""

    def setUp(self):
        self.entries = copy.deepcopy(CORPUS)
        self.temper = self.entries[7]
        self.temper["usage_note"] = "**Keep** your **temper**, not *leave the country*."
        self.temper["senses"][0]["collocations"] = [{"type": "verb + noun", "items": ["keep in the country"]}]
        self.linker = ls.SenseLinker(self.entries)

    def test_a_word_in_bold_is_an_item_in_prose_only(self):
        note = self.temper["usage_note"]
        self.assertEqual([w["word"] for w in self.linker.words(note, "temper-n", True)], ["Keep", "leave", "country"])
        self.assertEqual([w["word"] for w in self.linker.words(note, "temper-n")], ["leave", "country"])

    def test_examples_and_prose_go_in_separate_calls(self):
        batches = list(self.linker.batches("temper-n"))
        self.assertEqual([bool(b[0]["label"]) for b in batches], [False, True])
        first, _ = ls.build_prompt(batches[0], self.linker.head("temper-n"))
        self.assertTrue(first.startswith("WORD LISTS"))
        second, _ = ls.build_prompt(batches[1], self.linker.head("temper-n"))
        self.assertTrue(second.startswith("ENTRY\ntemper (noun)\n  1 how quickly"), second)
        self.assertIn("<sense 1, collocation> keep in the country", second)
        self.assertIn("<note on usage> **Keep** your **temper**", second)

    def test_the_site_shows_the_choice_in_a_note(self):
        html = self.linker.index.link(self.temper["usage_note"], "temper-n", choices={(2, 6): "keep-v#1"})
        self.assertIn('<b class="mention"><a class="w" href="w/keep.html#keep-v-s1" data-hw="keep" data-s="keep-v#1"', html)

    def test_translators_notes_are_no_gaps(self):
        self.temper["adaptation"] = {"culture": "The zorble word."}
        self.temper["usage_note"] = "A blimble word."
        words = [r[0] for r in ls.find_gaps(ls.SenseLinker(self.entries), ls.Targets(self.entries), Path("/nonexistent"))]
        self.assertIn("blimble", words)
        self.assertNotIn("zorble", words)


class Units(unittest.TestCase):
    """A multi-word headword is asked about beside its single words; only what counts is kept."""

    def setUp(self):
        self.linker = ls.SenseLinker(CORPUS)
        self.words = self.linker.words("Put down the box.", "none-n")

    def test_the_unit_and_its_words_are_items(self):
        self.assertEqual([(w["word"], w["span"]) for w in self.words], [("Put down", 2), ("Put", 1)])

    def test_a_chosen_unit_hides_its_words(self):
        got = ls.settle(self.words, ["put-down-phrv#1", "put-v#1"])
        self.assertEqual([(w["word"], t) for w, t in got], [("Put down", "put-down-phrv#1")])

    def test_a_rejected_unit_leaves_its_words(self):
        got = ls.settle(self.words, [ls.NONE, "put-v#1"])
        self.assertEqual([(w["word"], t) for w, t in got], [("Put down", ls.NONE), ("Put", "put-v#1")])
        self.assertEqual(ls.settle(self.words, [ls.INVALID, "put-v#1"])[0][0]["word"], "Put")

    def test_the_site_follows_the_choice(self):
        link = self.linker.index.link
        text = "Put down the box."
        self.assertIn(">Put down</a>", link(text))
        html = link(text, choices={(0, 8): None, (0, 3): "put-v#1"})
        self.assertIn('href="w/put.html#put-v-s1" data-hw="put" data-s="put-v#1" tabindex="-1">Put</a> down', html)
        self.assertIn('data-s="put-down-phrv#1" tabindex="-1">Put down</a>', link(text, choices={(0, 8): "put-down-phrv#1"}))
        self.assertEqual(link("He left.", choices={(3, 7): None}), "He left.")
        self.assertIn('#leave-v-s1"', link("He left.", choices={(3, 7): "leave-v#1"}))      # two headwords: unlinked before
        self.assertIn('#temper-n-keep-your-temper" data-hw="temper" data-s="temper-n~keep-your-temper"',
                      link("He *kept* on.", choices={(4, 8): "temper-n~keep-your-temper"}))     # offsets count the marks


class Store(unittest.TestCase):
    """What is asked again, and what is not, when the dictionary changes."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.entries = copy.deepcopy(CORPUS)
        self.asked = []
        real = ls.now_iso
        self.addCleanup(setattr, ls, "now_iso", real)
        self.day = 0

    def pass_(self, pick=lambda word, options: options[0]["id"]):
        """One update of temper-n with a stub model; the words it asked about."""
        self.asked = []
        self.day += 1
        ls.now_iso = lambda: "2026-01-0%dT00:00:00Z" % self.day
        up = ls.Updater(self.entries, self.root, model="x/y")
        due = up.due("temper-n")
        texts, words = due
        flat = [w for path, ws in words.items() if not texts[path][1] for w in ws]

        def call(model, messages, purpose, estimate, **kw):
            self.asked = [w["word"] for w in flat]
            _p, items = ls.build_prompt([{"path": p, "text": texts[p][0], "label": texts[p][1], "words": ws} for p, ws in words.items()])
            reply = {}
            for n, (_s, w, options) in enumerate(items, 1):
                target = pick(w["word"], w["options"])
                reply[str(n)] = 0 if target == ls.NONE else [o["id"] for o in options].index(target) + 1
            return {"text": json.dumps(reply), "cost": 0.0, "tokens_in": 1, "tokens_out": 1}
        up.call = call
        up.run_entry("temper-n", due)
        return self.asked

    def choices(self):
        text = "He kept his temper in the country."
        return ls.current_choices(ls.load_links("temper-n", self.root)[ls.digest(text)], ls.Targets(self.entries))

    def test_nothing_is_asked_twice(self):
        self.assertEqual(self.pass_(), ["kept", "country"])
        self.assertEqual(self.choices(), {(3, 7): "keep-v#1", (26, 33): "country-n#1"})
        self.assertEqual(self.pass_(), [])
        country = self.entries[0]

        # renumbered and nothing else: the link follows the definition, no call
        country["senses"].reverse()
        for n, s in enumerate(country["senses"], 1):
            s["n"] = n
        self.assertEqual(self.pass_(), [])
        self.assertEqual(self.choices()[26, 33], "country-n#2")

        # reworded: the old choice no longer counts and only that word is asked about
        country["senses"][1]["definition"] = "a land with its own government"
        self.assertNotIn((26, 33), self.choices())
        self.assertEqual(self.pass_(lambda w, o: ls.NONE), ["country"])
        self.assertEqual(self.choices(), {(3, 7): "keep-v#1", (26, 33): None})

        # another sense reworded: a word that nothing fitted is asked about again, and still nothing fits
        country["senses"][0]["definition"] = "land where few people live"
        self.assertEqual(self.pass_(lambda w, o: ls.NONE), ["country"])
        self.assertEqual(self.pass_(), [])

        # a sense added: a word with no fitting sense is asked about again
        country["senses"].append({"n": 3, "definition": "new", "examples": [], "subsenses": []})
        self.assertEqual(self.pass_(lambda w, o: "country-n#3"), ["country"])
        self.assertEqual(self.choices()[26, 33], "country-n#3")

        # an entry built later: its word is asked about, the others are left alone
        self.entries.append(entry("his", "det", [("belonging", "belonging to him")]))
        self.assertEqual(self.pass_(), ["his"])
        self.assertEqual(len(self.choices()), 3)

    def test_an_unanswered_word_stays_due(self):
        up = ls.Updater(self.entries, self.root, model="x/y",
                        call=lambda *a, **k: {"text": '{"1": 1}', "cost": 0.0, "tokens_in": 1, "tokens_out": 1})
        self.assertEqual(up.run_entry("temper-n"), (2, 1, 0.0))
        self.assertEqual([w["word"] for ws in up.due("temper-n")[1].values() for w in ws], ["country"])

    def test_gaps_keep_their_status_and_go_when_filled(self):
        self.entries[7]["senses"][0]["examples"].append({"text": "He skated near Paris."})
        linker, targets = ls.SenseLinker(self.entries), ls.Targets(self.entries)
        rows = ls.refresh_gaps(linker, targets, self.root)
        self.assertIn(("skated", "no-entry", "open"), [(r["word"], r["kind"], r["status"]) for r in rows])
        self.assertNotIn("paris", [r["word"] for r in rows])
        for r in rows:
            r["status"], r["note"] = "queued", "seen"
        ls.save_gaps(rows, self.root)
        again = ls.refresh_gaps(linker, targets, self.root)
        self.assertEqual({(r["status"], r["note"]) for r in again}, {("queued", "seen")})
        self.entries.append(entry("skate", "v", [("ice", "move on ice")], {"past_tense": "skated"}))
        left = ls.refresh_gaps(ls.SenseLinker(self.entries), ls.Targets(self.entries), self.root)
        self.assertNotIn("skated", [r["word"] for r in left])


class Repository(unittest.TestCase):
    """The stored links of this repository are well formed (runs in CI)."""

    def test_every_links_file(self):
        root = eexlib.ROOT / "links"
        for path in sorted(root.rglob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(path, ls.links_path(data["slug"]), path)
            for key, record in data["sentences"].items():
                self.assertRegex(key, r"^[0-9a-f]{10}$", path)
                self.assertRegex(record["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", path)
                for start, end, target, h in record["links"]:
                    self.assertTrue(0 <= start < end, path)
                    self.assertTrue(target == ls.NONE and h == "" or
                                    ls.re.fullmatch(r"[a-z0-9-]+(#\d+[a-z]?|~[a-z0-9-]+)", target) and len(h) == 6, (path, target))
        for row in ls.load_gaps():
            self.assertIn(row["status"], ls.GAP_STATUSES)


class Metering(unittest.TestCase):
    def test_many_calls_one_record_and_the_cap_holds(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            meter = ls.Meter("test", ledger, chat=lambda *a, **k: {"cost": 6.0, "tokens_in": 1, "tokens_out": 1})
            meter("x/y", [], "", 6.0)
            meter("x/y", [], "", 6.0)
            with self.assertRaises(RuntimeError):       # 12 unrecorded + 6 is over the 15-dollar cap
                meter("x/y", [], "", 6.0)
            meter.close()
            led = json.loads(ledger.read_text())
            self.assertEqual((len(led["calls"]), led["spent_usd"]), (1, 12.0))

    def test_the_first_pass_has_its_own_limit_and_ends_by_itself(self):
        config = {"max_usd_per_cycle": 1.5, "first_pass_max_usd_per_cycle": 3}
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            spend = ls.Meter("test", ledger).spend
            usual = spend.DEFAULT_CAP_USD
            cap = lambda: json.loads(ledger.read_text())["daily_cap_usd"]       # noqa: E731
            spend.set_cap(ledger, usual * 2)
            self.assertEqual(ls.cycle_limit(config, ls.first_pass(spend, ledger)), 3)
            self.assertFalse(ls.end_first_pass(spend, ledger, True, 0))         # stopped at a limit: entries are left
            self.assertFalse(ls.end_first_pass(spend, ledger, False, 5000))     # the service failed
            self.assertEqual(cap(), usual * 2)
            self.assertTrue(ls.end_first_pass(spend, ledger, False, 3))
            self.assertEqual(cap(), usual)
            self.assertFalse(ls.end_first_pass(spend, ledger, False, 0))        # once only
            self.assertEqual(ls.cycle_limit(config, ls.first_pass(spend, ledger)), 1.5)


if __name__ == "__main__":
    unittest.main()
