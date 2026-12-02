"""Writes docs/adr/0014-divergence-records.md from data13.DIVERGENCES, so the ADR, the report (Section 8) and model 11.6 agree.

    python docs/ch13/build/make_adr.py
"""
import os

import data13 as D

OUT = os.path.join(D.ROOT, "docs", "adr", "0014-divergence-records.md")
lines = [
    "# ADR 0014: Divergence records between the model and the built product",
    "",
    "Status: **Accepted** (decision date: 2026-12-01). Generated from `docs/ch13/build/data13.py` by `docs/ch13/build/make_adr.py`; do not edit by hand.",
    "",
    "## Context",
    "",
    "The product was built from the Innoslate model, and then changed by decisions the model did not follow. Chapter 13 compares the two. Where they disagree, either the model or the product changes, or the disagreement is recorded here. "
    "This ADR records %d divergences. Each names the model entities that are stale in model 11.5, the requirements (rows of the Chapter 13 traceability table) it explains, and the ADR holding the reasoning. "
    "Model 11.6 (`docs/model/EcoCommute_11.6_C13_integration.xml`) appends a 'Divergence DR-nn' paragraph to every stale entity; the requirement text is not rewritten to match the build." % len(D.DIVERGENCES),
    "",
]
for dr in D.DIVERGENCES:
    lines += ["## %s  %s" % (dr[0], dr[1]), "", "- **Why the build differs.** %s" % dr[2], "- **Stale in the model.** %s" % dr[3],
              "- **Requirements it explains.** %s" % (", ".join(dr[4]) or "none (route-level)"), "- **Reasoning recorded in.** ADR %s" % dr[5], ""]
lines += ["## Stubbed secondary use cases", ""] + ["- %s %s: %s" % s for s in D.STUBS] + [""]
open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
print("wrote", OUT)
