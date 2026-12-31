#!/usr/bin/env python3
"""sample.py -- the pilot's test set: 40 entries drawn with probability proportional to
their number of linkable example words, then 8 words from each, so that every word in the
dictionary's examples has about the same chance of selection.  Writes sample.json; with
--sheet prints the labelling sheet (sentence, word, options), which shows no model's answer."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import link_senses, link_words  # noqa: E402

SEED, ENTRIES, WORDS = 20261231, 40, 8


def main():
    linker = link_senses.SenseLinker(link_words.published_entries())
    if "--sheet" in sys.argv:
        shown = set()
        for n, it in enumerate(json.load(open(HERE / "sample.json"))["items"], 1):
            text = dict(link_senses.example_items(linker.by_slug[it["slug"]]))[it["path"]]
            w = next(w for w in linker.words(text, it["slug"]) if w["start"] == it["start"])
            print("%d [%s] %s >> %s" % (n, it["slug"], link_senses.plain(text), w["word"]))
            for s in w["slugs"]:
                if s in shown:
                    continue
                shown.add(s)
                for o in linker.sense_options(s):
                    print("    %s %s" % (o["id"], o["text"].split(" ", 1)[1] if "phrasal" not in o["text"] else o["text"]))
            again = [s for s in w["slugs"]]
            print("    = " + " ".join(again) + "".join(" | " + o["id"] for o in w["options"] if "~" in o["id"]))
        return
    rng = random.Random(SEED)
    pool = []
    for slug in sorted(linker.by_slug):
        words = [(p, w["start"], w["word"]) for p, t in link_senses.example_items(linker.by_slug[slug])
                 for w in linker.words(t, slug)]
        if len(words) >= WORDS:
            pool.append((slug, words))
    total = sum(len(w) for _s, w in pool)
    chosen = {}
    while len(chosen) < ENTRIES:
        slug, words = rng.choices(pool, weights=[len(w) for _s, w in pool])[0]
        chosen[slug] = words
    items = [{"slug": s, "path": p, "start": a, "word": w}
             for s in sorted(chosen) for p, a, w in sorted(rng.sample(chosen[s], WORDS))]
    json.dump({"seed": SEED, "entries": sorted(chosen), "words_in_dictionary": total,
               "words_in_sample_entries": sum(len(w) for w in chosen.values()), "items": items},
              open(HERE / "sample.json", "w"), indent=1, ensure_ascii=False)
    print(total, "words in all examples;", len(items), "sampled")


main()
