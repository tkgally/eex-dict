# Budget

- **Cap:** US$30.00 per UTC day for paid model calls, all runs combined, measured by the billed `usage.cost` that OpenRouter returns when a request includes `usage: {"include": true}`.
- **The cap is raised for a time.** The standing cap is US$15.00. The owner raised it on 2027-01-01 until the links in all existing entries are done (`wiki/decisions/sense-links.md`, "Pace"). `tools/link_senses.py update` puts US$15.00 back by itself when that pass ends; the session that sees it happen removes this line and corrects the one above. The cap in force is `daily_cap_usd` in the ledger (`python3 tools/spend.py status`); `spend.py cap` changes it, on the owner's word only.
- **Before any paid call:** `python3 tools/spend.py check --cost <estimate>`; the tool refuses an estimate that would take the day over the cap, and the run then does a $0 unit instead.
- **After every paid call:** `python3 tools/spend.py record --cost <actual> --purpose <what> --model <slug>` (the tool library `tools/openrouter.py` does both when called through `call_with_budget`).
- **Per run:** `config/routine-config.json` sets a per-run ceiling (`per_run_cap_usd`) below the daily cap; it applies to each cycle of a run (`routine-prompt.md`).
- **The ledger:** `config/budget-ledger.json`, written only by `tools/spend.py`; the day resets at UTC midnight and the previous day's total moves to `history`.
- **The key** is `OPENROUTER_API_KEY` in the environment. Never print, log, or commit it. No `OPENROUTER_API_KEY` means no paid calls: the run does an unpaid unit and says so.
- **The founding session** (2026-09-16) worked under the same cap; its pronunciation test and seed-set reviews were allowed to spread across two UTC days.
