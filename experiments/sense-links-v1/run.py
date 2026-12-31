#!/usr/bin/env python3
"""run.py -- every arm over the 40 sample entries (all their example words, as in production).

One process and one thread pool, so the budget ledger has one writer.  Results go to
.tmp/sense-links-v1/<arm>/<slug>.json (resumable); score.py keeps what the report needs."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import eexlib, link_senses, link_words  # noqa: E402

OFF, LOW = {"enabled": False}, {"effort": "low"}
ARMS = {
    "haiku": ("anthropic/claude-haiku-5.5", OFF), "haiku-low": ("anthropic/claude-haiku-5.5", LOW),
    "luna": ("openai/gpt-6-luna", OFF), "luna-low": ("openai/gpt-6-luna", LOW),
    "deepseek-flash": ("deepseek/deepseek-v4.1-flash", OFF),
    "gemini-flash": ("google/gemini-3.8-flash", LOW),
    "terra": ("openai/gpt-6.1-terra", OFF),
    # the follow-up the owner asked for the same day
    "helium-minimal": ("google/gemini-helium", {"effort": "minimal"}), "helium-low": ("google/gemini-helium", LOW),
    "helium-medium": ("google/gemini-helium", {"effort": "medium"}),
    # the cheap models again with at most 20 words a call instead of 60
    "haiku-20": ("anthropic/claude-haiku-5.5", OFF), "luna-20": ("openai/gpt-6-luna", OFF),
    "luna-low-20": ("openai/gpt-6-luna", LOW), "deepseek-flash-20": ("deepseek/deepseek-v4.1-flash", OFF),
}


def main():
    arms = sys.argv[1:] or [a for a in ARMS if not a.endswith("-20")]
    if arms[0].endswith("-20"):         # run the short-list arms on their own
        link_senses.MAX_ITEMS = 20
    linker = link_senses.SenseLinker(link_words.published_entries())
    linker.index.lemmatizer
    meter = link_senses.Meter("sense links v1 pilot")
    slugs = json.load(open(HERE / "sample.json"))["entries"]

    def one(job):
        arm, slug = job
        path = ROOT / ".tmp" / "sense-links-v1" / arm / (slug + ".json")
        if path.exists():
            return
        t0 = time.time()
        r = link_senses.link_entry(linker, slug, ARMS[arm][0], ARMS[arm][1], meter)
        r["seconds"] = round(time.time() - t0, 1)
        if any(x["target"] != link_senses.INVALID for x in r["links"]):
            path.parent.mkdir(parents=True, exist_ok=True)
            eexlib.save_json(path, r)

    try:
        with ThreadPoolExecutor(max_workers=16) as pool:
            list(pool.map(one, [(a, s) for s in slugs for a in arms]))
    finally:
        meter.close()
    for arm in arms:
        rs = [json.load(open(p)) for p in (ROOT / ".tmp" / "sense-links-v1" / arm).glob("*.json")]
        links = [x for r in rs for x in r["links"]]
        print("%-15s %d entries %d words %d invalid  in %d out %d  US$%.4f  median %.0fs" % (
            arm, len(rs), len(links), sum(x["target"] == "invalid" for x in links),
            sum(r["usage"]["tokens_in"] for r in rs), sum(r["usage"]["tokens_out"] for r in rs),
            sum(r["usage"]["cost_usd"] for r in rs), sorted(r["seconds"] for r in rs)[len(rs) // 2] if rs else 0))


main()
