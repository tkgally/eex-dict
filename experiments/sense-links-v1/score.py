#!/usr/bin/env python3
"""score.py -- the arms, today's pop-up, and pairs of arms against the hand-labelled key.

"right" = the best target or another target that shows a learner the right meaning;
"exact" = the best target only.  Writes answers.json (the sampled words) and results.json."""
import itertools, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import link_senses, link_words  # noqa: E402

GOLD = json.load(open(HERE / "gold.json"))
RAW = ROOT / ".tmp" / "sense-links-v1"
WORDS_ALL = json.load(open(HERE / "sample.json"))["words_in_dictionary"]
GRAMMAR = {"pron", "det", "aux", "modal", "conj", "prep", "num", "interj"}


def today(linker):
    """What the live site shows for each item: right alone, right among others, wrong, or no link."""
    out = []
    for g in GOLD:
        hits = linker.index.forms.get(link_words.form_key(g["word"])) or linker._hits(link_words.form_key(g["word"]))
        good = {g["best"], *g["also"]}
        if len(hits) != 1:
            out.append("no link")
            continue
        page = linker.index.headwords[next(iter(hits))]["slugs"]
        shown = {"%s#1" % s for s in page}
        out.append(("only the right one" if len(shown) == 1 else "right one among others") if shown & good else "wrong")
    return out


def main():
    linker = link_senses.SenseLinker(link_words.published_entries())
    arms = {}
    if RAW.is_dir():
        for d in sorted(p for p in RAW.iterdir() if p.is_dir()):
            got, use = {}, {"words": 0, "cost": 0.0, "in": 0, "out": 0, "invalid": 0, "none": 0}
            for p in d.glob("*.json"):
                r = json.load(open(p))
                use["cost"] += r["usage"]["cost_usd"]; use["in"] += r["usage"]["tokens_in"]; use["out"] += r["usage"]["tokens_out"]
                for x in r["links"]:
                    got[r["slug"], x["path"], x["start"]] = x["target"]
                    use["words"] += 1; use["invalid"] += x["target"] == "invalid"; use["none"] += x["target"] == "none"
            arms[d.name] = {"answers": [got.get((g["slug"], g["path"], g["start"]), "invalid") for g in GOLD], "use": use}
        json.dump(arms, open(HERE / "answers.json", "w"), indent=1)
    else:
        arms = json.load(open(HERE / "answers.json"))
    right = lambda a, g: a in (g["best"], *g["also"])  # noqa: E731
    content = [i for i, g in enumerate(GOLD) if not any(s.rsplit("-", 1)[-1] in GRAMMAR for s in g["entries"])]
    hard = [i for i in content if GOLD[i]["options"] >= 5]
    res = {"today": {k: today(linker).count(k) for k in ("only the right one", "right one among others", "wrong", "no link")}}
    print("today", res["today"], "| content words", len(content), "| with 5+ options", len(hard))
    print("%-34s %6s %6s %8s %6s  %s" % ("arm", "right", "exact", "content", "hard", "US$ all examples"))
    for name, a in arms.items():
        ok = [right(x, g) for x, g in zip(a["answers"], GOLD)]
        r = {"right": sum(ok), "exact": sum(x == g["best"] for x, g in zip(a["answers"], GOLD)),
             "content": sum(ok[i] for i in content), "hard": sum(ok[i] for i in hard),
             "invalid": a["use"]["invalid"], "cost_all_examples": round(a["use"]["cost"] / a["use"]["words"] * WORDS_ALL, 2)}
        res[name] = r
        print("%-34s %5.1f%% %5.1f%% %7.1f%% %5.1f%%  %6.2f" % (name, r["right"] / 3.2, r["exact"] / 3.2,
              100 * r["content"] / len(content), 100 * r["hard"] / len(hard), r["cost_all_examples"]))
    print("\npairs: share agreeing, right when agreeing, wrong left in agreement")
    for x, y in itertools.combinations(arms, 2):
        same = [i for i in range(len(GOLD)) if arms[x]["answers"][i] == arms[y]["answers"][i] != "invalid"]
        good = sum(right(arms[x]["answers"][i], GOLD[i]) for i in same)
        res["%s+%s" % (x, y)] = {"agree": len(same), "right": good}
        print("%-34s %5.1f%% %6.1f%% %4d" % (x + " + " + y, len(same) / 3.2, 100 * good / len(same), len(same) - good))
    json.dump(res, open(HERE / "results.json", "w"), indent=1)
    if "--misses" in sys.argv:
        for i, g in enumerate(GOLD):
            bad = {n: a["answers"][i] for n, a in arms.items() if not right(a["answers"][i], g)}
            if bad:
                print("%d %s >> %s | key %s %s | %s" % (g["n"], g["text"], g["word"], g["best"], g["also"] or "", bad))


main()
