#!/usr/bin/env python3
"""Tests for tools/link_senses.py on a small in-memory corpus; no network.

Run from the repository root:  python3 -m unittest discover -s tools/tests -t .
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import eexlib  # noqa: E402
import link_senses as ls  # noqa: E402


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

    def test_separated_phrasal_verb(self):
        self.assertIn("put-down-phrv#1", self.ids("Put the heavy box down.", "Put"))
        self.assertNotIn("put-down-phrv#1", self.ids("Put the heavy box here.", "Put"))
        self.assertEqual(self.ids("Put down the box.", "Put down"), ["put-down-phrv#1"])

    def test_phrase_is_offered_to_each_of_its_words_only_when_all_are_there(self):
        self.assertIn("temper-n~keep-your-temper", self.ids("She kept her temper.", "kept"))
        self.assertIn("temper-n~keep-your-temper", self.ids("She kept her temper.", "temper"))
        self.assertNotIn("temper-n~keep-your-temper", self.ids("She kept her coat.", "kept"))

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


if __name__ == "__main__":
    unittest.main()
