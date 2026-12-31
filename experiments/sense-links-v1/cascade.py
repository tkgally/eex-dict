#!/usr/bin/env python3
"""cascade.py -- two cheap models answer every word; Gemini Helium decides only where they differ.

Runs the deciding calls for real on the 40 entries (at the half-price "flex" tier), and the
first model once more at that tier, to see whether the tier is honoured and what it bills.
Raw replies in .tmp/sense-links-v1/{judge-flex,gemini-flash-flex}/ (resumable)."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import eexlib, link_senses, link_words  # noqa: E402

RAW = ROOT / ".tmp" / "sense-links-v1"
FIRST, SECOND = "gemini-flash", "luna-low-20"


def answers(arm):
    return {(r["slug"], x["path"], x["start"]): x["target"]
            for r in (json.load(open(p)) for p in (RAW / arm).glob("*.json")) for x in r["links"]}


class Only:
    """A linker that offers only the disputed words."""
    def __init__(self, linker, keys):
        self.linker, self.keys = linker, keys

    def batches(self, slug):
        for batch in self.linker.batches(slug):
            kept = [dict(s, words=[w for w in s["words"] if (slug, s["path"], w["start"]) in self.keys]) for s in batch]
            kept = [s for s in kept if s["words"]]
            if kept:
                yield kept


def main():
    a, b = answers(FIRST), answers(SECOND)
    keys = {k for k in a if a[k] != b.get(k)}
    linker = link_senses.SenseLinker(link_words.published_entries())
    linker.index.lemmatizer
    meter = link_senses.Meter("sense links v1 cascade")

    def flex(*args, **kw):
        return meter(*args, extra={"service_tier": "flex"}, timeout=600, **kw)

    jobs = {"judge-flex": (Only(linker, keys), "google/gemini-helium", {"effort": "medium"}),
            "gemini-flash-flex": (linker, "google/gemini-3.8-flash", {"effort": "low"})}

    def one(job):
        arm, slug = job
        path = RAW / arm / (slug + ".json")
        if not path.exists():
            t0 = time.time()
            r = link_senses.link_entry(*jobs[arm][:1], slug, *jobs[arm][1:], flex)
            r["seconds"] = round(time.time() - t0, 1)
            if all(x["target"] != link_senses.INVALID for x in r["links"]):
                eexlib.save_json(path, r)

    try:
        with ThreadPoolExecutor(max_workers=16) as pool:
            list(pool.map(one, [(arm, s) for s in json.load(open(HERE / "sample.json"))["entries"] for arm in jobs]))
    finally:
        meter.close()
    for arm in jobs:
        rs = [json.load(open(p)) for p in (RAW / arm).glob("*.json")]
        secs = sorted(r["seconds"] for r in rs)
        print("%-18s %d entries %d words  in %d out %d  US$%.4f  median %.0fs, slowest %.0fs" % (
            arm, len(rs), sum(len(r["links"]) for r in rs), sum(r["usage"]["tokens_in"] for r in rs),
            sum(r["usage"]["tokens_out"] for r in rs), sum(r["usage"]["cost_usd"] for r in rs), secs[len(secs) // 2], secs[-1]))


if __name__ == "__main__":
    (RAW / "judge-flex").mkdir(exist_ok=True), (RAW / "gemini-flash-flex").mkdir(exist_ok=True)
    main()
