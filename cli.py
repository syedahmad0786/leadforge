"""leadforge CLI — python cli.py "your gibberish here" [--full] [--smtp] [--llm]"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))
from leadforge.pipeline import Tier, run, to_rows

def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    flags = {a for a in argv if a.startswith("--")}
    if not args:
        print('usage: python cli.py "describe your ideal customer" [--full] [--smtp] [--llm]')
        return 1
    query = " ".join(args)
    tier = Tier.full(smtp="--smtp" in flags) if "--full" in flags else Tier.public()
    icp, leads = run(query, tier=tier, use_llm="--llm" in flags,
                     source="fixture", fixtures_dir=Path(__file__).parent/"examples"/"fixtures")
    print(f"Understood: {icp.summary()}  (tier: {tier.name})\n")
    print(f"{'GR':2} {'SCORE':>5}  {'COMPANY':24} {'BEST EMAIL':30} {'EGRADE':6} SIGNALS")
    for r in to_rows(leads):
        print(f"{r['grade']:2} {r['score']:5}  {(r['company'] or '-')[:24]:24} "
              f"{(r['best_email'] or '-')[:30]:30} {(r['email_grade'] or '-'):6} {r['signals']}")
    if not tier.export:
        print("\nPublic tier: 3 leads, no export. Use --full for the whole list.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
