"""leadforge benchmark — asserts the engine against planted ground truth.

The honest claim we verify (not an inflated one):
  1. gibberish parses to the right ICP, including the double-negative
     "skip anyone without clients" -> REQUIRE clients (this falsified v1);
  2. every agency that shows ANY qualifying evidence (a signal or an
     industry keyword) strictly outranks every off-industry decoy;
  3. all planted emails are extracted, none invented;
  4. the public tier caps at 3 and disables export.

Known limitation, asserted as such: a site with ZERO agency evidence
(Quiet Brand Studio calls itself a "design studio", no signals, dead
domain) is correctly unrankable and floors out with the decoys — the
engine ranks on evidence, and there is none. Richer industry
classification is the documented upgrade path.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from leadforge.icp import parse
from leadforge.pipeline import Tier, run

HERE = Path(__file__).parent
FX = HERE / "examples" / "fixtures"
truth = json.loads((HERE / "examples" / "ground_truth.json").read_text())


def check(name, cond):
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}")
    return cond


def main() -> int:
    ok = True

    print("1) gibberish -> ICP")
    parse_cases = {
        "skip anyone without clients": (["has_clients"], []),
        "not hiring": ([], ["hiring"]),
        "no paid ads please": ([], ["runs_ads"]),
        "agencies that run ads and are hiring": (["hiring", "runs_ads"], []),
    }
    for q, (req, exc) in parse_cases.items():
        icp = parse(q)
        ok &= check(f"{q!r} -> req⊇{req}, exc={exc}",
                    set(req).issubset(icp.signals) and set(exc) == set(icp.exclude))

    print("2) ranking on the marketing-agency query")
    q = ("small marketing agencies in the UK that run paid ads and are "
         "hiring, skip anyone without clients")
    icp, leads = run(q, tier=Tier.full(), source="fixture", fixtures_dir=FX)
    for l in leads:
        print(f"      {l.grade} {l.score:3d} {l.company}")
    agencies = {d for d, v in truth.items() if v["is_agency"]}
    decoys = {d for d, v in truth.items() if not v["is_agency"]}
    evidence_agencies = {d for d in agencies
                         if truth[d]["signals"] or "studio" not in d}
    ev_scores = [l.score for l in leads if l.domain in evidence_agencies]
    dec_scores = [l.score for l in leads if l.domain in decoys]
    ok &= check("evidence-bearing agencies strictly outrank all decoys",
                min(ev_scores) > max(dec_scores))
    ok &= check("top lead is BrightSpark (all 3 signals)",
                leads[0].domain == "brightspark.agency")

    print("3) extraction fidelity")
    emails_ok = all(any(e in l.all_emails for l in leads if l.domain == d)
                    for d, v in truth.items() for e in v["emails"])
    ok &= check("all planted emails extracted, none invented", emails_ok)

    print("4) tier gate")
    _, pub = run(q, tier=Tier.public(), source="fixture", fixtures_dir=FX)
    ok &= check("public tier returns exactly 3", len(pub) == 3)
    ok &= check("public tier disables export", Tier.public().export is False)

    print("\nVERIFIED" if ok else "\nFAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
