"""Lead scoring — fit × intent × reachability, fully explainable.

Every point is attributable (like ledger-sentinel's breakdown), so a human
can see WHY a lead ranked where it did. No model: scoring a lead against a
structured ICP is arithmetic, and arithmetic doesn't hallucinate.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .extract import Extraction
from .icp import ICP


@dataclass
class Lead:
    domain: str
    company: str | None
    best_email: str | None
    email_grade: str | None
    all_emails: list[str] = field(default_factory=list)
    signals: list[str] = field(default_factory=list)
    stack: list[str] = field(default_factory=list)
    fit: int = 0
    score: int = 0
    grade: str = "C"
    why: list[str] = field(default_factory=list)
    source: str = ""


def score_lead(ex: Extraction, icp: ICP, verdict=None, source: str = "") -> Lead:
    why: list[str] = []
    score = 0

    # 1) FIT — does the company match the ICP industry (keyword evidence)?
    fit = 0
    hay = f"{ex.company or ''} {' '.join(ex.signals)} {ex.domain}".lower()
    if icp.industry:
        words = [w for w in icp.industry.split() if len(w) > 3]
        matches = any(w in hay for w in words) or icp.industry.split()[0] in hay
        if matches or ex.industry_guess == icp.industry:
            fit += 40; why.append(f"+40 matches industry '{icp.industry}'")
        elif ex.industry_guess and ex.industry_guess != icp.industry:
            fit -= 30; why.append(f"-30 site looks like '{ex.industry_guess}', "
                                  f"not '{icp.industry}'")
        else:
            why.append(f"+0 no clear '{icp.industry}' evidence on site")
    else:
        fit += 20; why.append("+20 no industry filter set")

    # 2) INTENT — wanted signals present, excluded signals absent
    for s in icp.signals:
        if s in ex.signals:
            score += 15; why.append(f"+15 signal '{s}' present")
    for s in icp.exclude:
        if s in ex.signals:
            score -= 20; why.append(f"-20 excluded trait '{s}' present")

    # 3) REACHABILITY — can we actually contact them, and how sure are we?
    grade = verdict.grade if verdict else None
    best = verdict.email if verdict else (ex.role_emails[:1] or ex.personal_emails[:1] or [None])[0]
    reach = {"A": 30, "B": 20, "C": 12, "F": 0, None: 0}[grade]
    score += reach
    if best:
        why.append(f"+{reach} contact {best} (verify grade {grade or 'n/a'})")
    else:
        why.append("+0 no contact email found")

    total = max(0, min(100, fit + score))
    lead_grade = "A" if total >= 70 else "B" if total >= 45 else "C"
    return Lead(domain=ex.domain, company=ex.company, best_email=best,
                email_grade=grade, all_emails=ex.emails, signals=ex.signals,
                stack=ex.stack, fit=fit, score=total, grade=lead_grade,
                why=why, source=source)
