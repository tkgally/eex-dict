#!/usr/bin/env python3
"""blind.py -- a sharper comparison of the close arms on all 2,866 words of the 40 entries.

`sheet` prints every word on which the ARMS do not all agree (outside the 320 already
labelled), with the distinct answers in shuffled order and no model names; the session's
rulings go in RULINGS below (the letters of the acceptable answers, or "-" for none);
`score` counts, for each arm, the disputed words it got right.  Words on which all the
arms agree cannot tell them apart and are not judged."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import link_senses, link_words  # noqa: E402

ARMS = ["gemini-flash", "helium-minimal", "helium-low", "helium-medium", "terra"]
RULINGS = """1ab 2ab 3b 4a 5a 6ab 7ab 8ab 9ab 10ab 11a 12ab 13a 14a 15ab 16ab 17a 18a 19a 20ab
21a 22ab 23ab 24b 25ab 26ab 27ac 28a 29a 30ab 31a 32ab 33ab 34ab 35a 36ab 37a 38b 39ab 40ab
41ab 42ab 43ab 44a 45ab 46ab 47ab 48ab 49c 50b 51b 52bc 53a 54a 55a 56a 57a 58ab 59ab 60a
61ab 62b 63a 64b 65ab 66b 67a 68ab 69bc 70ab 71ab 72c 73ab 74ab 75ab 76ab 77ab 78a 79ab 80ab
81b 82b 83ab 84ab 85ab 86ab 87a 88a 89ab 90ab 91b 92b 93a 94ab 95ab 96a 97ab 98b 99ab 100a
101ab 102ab 103ab 104ab 105a 106ab 107ab 108ab 109a 110a 111ab 112ab 113b 114b 115ab 116ab 117a 118ab 119ab 120a
121ab 122b 123a 124ab 125b 126ab 127ab 128b 129ab 130a 131a 132a 133ab 134ab 135a 136a 137b 138a 139ab 140a
141ab 142a 143ab 144ab 145ab 146a 147b 148ab 149ab 150ab 151b 152ab 153a 154b 155b 156a 157b 158ab 159a 160b
161ab 162ab 163ab 164b 165ab 166ab 167ab 168b 169ab 170a 171ab 172ab 173ab 174ab 175a 176ab 177a 178ab 179ab 180b
181ab 182ab 183ab 184a 185ab 186b 187a 188ab 189ab 190ab 191ab 192a 193ab 194b 195ab 196a 197b 198ab 199ab 200b
201b 202a"""
RAW = ROOT / ".tmp" / "sense-links-v1"


def disputed():
    if not RAW.is_dir():
        return json.load(open(HERE / "disputed.json"))
    done = {(g["slug"], g["path"], g["start"]) for g in json.load(open(HERE / "gold.json"))}
    got = {}
    for arm in ARMS:
        for p in (RAW / arm).glob("*.json"):
            r = json.load(open(p))
            for x in r["links"]:
                got.setdefault((r["slug"], x["path"], x["start"]), {})[arm] = x["target"]
    linker = link_senses.SenseLinker(link_words.published_entries())
    rng, out = random.Random(7), []
    for key in sorted(got):
        targets = sorted(set(got[key].values()))
        if key in done or len(targets) == 1:
            continue
        rng.shuffle(targets)
        entry = linker.by_slug[key[0]]
        text = dict(link_senses.example_items(entry))[key[1]]
        w = next(w for w in linker.words(text, key[0]) if w["start"] == key[2])
        gloss = {o["id"]: o["text"] for o in w["options"]}
        out.append({"slug": key[0], "path": key[1], "start": key[2], "word": w["word"], "text": link_senses.plain(text),
                    "answers": targets, "gloss": [gloss.get(t, "") for t in targets], "arms": got[key]})
    json.dump(out, open(HERE / "disputed.json", "w"), indent=1, ensure_ascii=False)
    return out


items = disputed()
if sys.argv[1] == "sheet":
    for n, d in enumerate(items, 1):
        print("%d %s >> %s" % (n, d["text"], d["word"]))
        for c, t, g in zip("abcdef", d["answers"], d["gloss"]):
            print("   %s %s %s" % (c, t, g))
elif sys.argv[1] == "score":
    rule = {}
    for tok in RULINGS.split():
        n = tok.rstrip("abcdef-")
        rule[int(n)] = tok[len(n):]
    assert sorted(rule) == list(range(1, len(items) + 1))
    wrong = {a: 0 for a in ARMS}
    for n, d in enumerate(items, 1):
        ok = {d["answers"]["abcdef".index(c)] for c in rule[n] if c != "-"}
        for a in ARMS:
            wrong[a] += d["arms"][a] not in ok
    print("words disputed %d, of which the ruling separates the arms on %d"
          % (len(items), sum(len(d["answers"]) > len(rule[n]) for n, d in enumerate(items, 1))))
    gold = json.load(open(HERE / "gold.json"))
    known = json.load(open(HERE / "answers.json"))
    for a in ARMS:
        g = sum(t not in [x["best"]] + x["also"] for x, t in zip(gold, known[a]["answers"]))
        print("%-15s wrong on %3d of the 2,546 others, %d of the 320; together %.1f%% right"
              % (a, wrong[a], g, 100 - 100 * (wrong[a] + g) / 2866))
