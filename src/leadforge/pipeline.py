"""The engine: ICP -> discover -> fetch -> extract -> verify -> score -> rank.

Two tiers, one gate (Tier). Public caps results and disables export/SMTP;
full does everything. Same code path — the gate is data, not a fork.

Discovery is pluggable. `fixture` discovery reads a local catalog (demo +
verification). `live` discovery is where a search/directory provider plugs
in — left as a clearly marked seam so the free engine stays self-contained.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .extract import extract
from .fetch import fetch_fixture, fetch_live
from .icp import ICP, parse
from .score import Lead, score_lead
from .verify import best_email


@dataclass
class Tier:
    name: str = "full"
    max_results: int = 1000
    export: bool = True
    smtp_verify: bool = False        # off by default even in full: slow + IP-sensitive

    @staticmethod
    def public() -> "Tier":
        return Tier(name="public", max_results=3, export=False, smtp_verify=False)

    @staticmethod
    def full(smtp: bool = False) -> "Tier":
        return Tier(name="full", max_results=1000, export=True, smtp_verify=smtp)


def _fixture_catalog(fixtures_dir: str | Path) -> list[dict]:
    cat = Path(fixtures_dir) / "catalog.json"
    return json.loads(cat.read_text(encoding="utf-8"))


def run(query: str, tier: Tier | None = None, use_llm: bool = False,
        source: str = "fixture", fixtures_dir: str | Path = None,
        candidates: list[dict] | None = None) -> tuple[ICP, list[Lead]]:
    """query = gibberish. Returns (parsed ICP, ranked leads capped to tier)."""
    tier = tier or Tier.full()
    icp = parse(query, use_llm=use_llm)

    # DISCOVER -> a list of {domain, html_path|url}
    if candidates is None:
        if source == "fixture":
            cat = _fixture_catalog(fixtures_dir)
            candidates = [{"domain": c["domain"],
                           "html_path": str(Path(fixtures_dir) / c["file"])}
                          for c in cat]
        else:
            raise ValueError("live discovery needs a search provider; pass "
                             "candidates=[{'domain':..., 'url':...}] explicitly")

    leads: list[Lead] = []
    for c in candidates:
        html = (fetch_fixture(c["html_path"]) if "html_path" in c
                else fetch_live(c["url"]))
        ex = extract(html, c["domain"])
        verdict = best_email(ex, smtp=tier.smtp_verify)
        leads.append(score_lead(ex, icp, verdict=verdict, source=source))

    # RANK + gate
    leads.sort(key=lambda l: -l.score)
    return icp, leads[:tier.max_results]


def to_rows(leads: list[Lead]) -> list[dict]:
    return [{"company": l.company, "domain": l.domain, "grade": l.grade,
             "score": l.score, "best_email": l.best_email,
             "email_grade": l.email_grade, "signals": ", ".join(l.signals),
             "stack": ", ".join(l.stack), "all_emails": ", ".join(l.all_emails)}
            for l in leads]
