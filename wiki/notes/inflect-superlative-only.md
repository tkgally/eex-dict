# The inflection table cannot hold a superlative-only adjective

*Observed 2026-12-08 (run y7s3i4, cycle 2). No fix yet; a later run decides.*

**What happened.** Both reviewers asked that `mere-adj` record its superlative **merest** (*the merest hint*), which has no comparative (*merer* is not used). A row in `schema/inflection-exceptions.json` with `comparative: null` and `superlative: "merest"` makes `tools/inflect.py` produce the right forms, but `tools/tests/test_inflect.py` (`TableTests.test_shapes`) requires comparative and superlative to be both null or both set, so the unit tests fail.

**What was done instead.** The row was left as "not gradable"; sense 3 of `mere-adj` holds *the merest* with an explanation, and its examples mark **merest** by hand so the site still shows it in bold.

**Possible remedy.** Allow a superlative-only row when its `note` says so, and relax the test for that case. Other candidates: none known yet.
