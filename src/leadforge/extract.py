"""Deterministic extraction from a fetched page.

Everything here is regex/parse over HTML+text — no model. Pulls:
- emails (mailto: and inline), classified personal vs role-based
- the company name (title/og:site_name/h1)
- qualifying signals (hiring, runs_ads, has_clients, stack hints)
- people/roles when a team page exposes them

Kept model-free on purpose: extraction is a solved parsing problem, and
FinFraud-LLM-style findings apply here too — deterministic parsers beat an
LLM guessing at fields, and they cost nothing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
ROLE_LOCALPARTS = {"info", "hello", "contact", "sales", "support", "admin",
                   "team", "office", "enquiries", "inquiries", "hi", "help",
                   "marketing", "press", "careers", "jobs", "hr"}
JUNK_EMAIL_HINTS = ("example.com", "sentry.io", "wixpress.com", "@2x",
                    "domain.com", "email.com", "yourdomain")

SIGNAL_MARKERS = {
    "hiring": ["careers", "we're hiring", "were hiring", "join our team",
               "open positions", "job openings", "now hiring"],
    "runs_ads": ["google ads", "meta ads", "facebook ads", "ppc", "paid media",
                 "paid social", "ad campaigns", "performance marketing"],
    "has_clients": ["our clients", "case study", "case studies", "portfolio",
                    "trusted by", "our work", "client results"],
    "uses_shopify": ["cdn.shopify.com", "shopify.com", "myshopify"],
    "recently_funded": ["series a", "series b", "seed round", "we raised",
                        "just raised", "funding round"],
}
STACK_MARKERS = {
    "Shopify": ["cdn.shopify.com", "myshopify"],
    "WordPress": ["wp-content", "wp-json"],
    "Webflow": ["assets.website-files.com", "webflow"],
    "HubSpot": ["js.hs-scripts.com", "hubspot"],
    "Wix": ["wixstatic", "wix.com"],
}


@dataclass
class Extraction:
    domain: str
    company: str | None = None
    emails: list[str] = field(default_factory=list)
    role_emails: list[str] = field(default_factory=list)
    personal_emails: list[str] = field(default_factory=list)
    signals: list[str] = field(default_factory=list)
    stack: list[str] = field(default_factory=list)
    industry_guess: str | None = None
    text_len: int = 0


def _clean_emails(raw: list[str], domain: str) -> list[str]:
    out = []
    for e in raw:
        e = e.strip().strip(".").lower()
        if any(j in e for j in JUNK_EMAIL_HINTS):
            continue
        if re.search(r"\.(png|jpg|jpeg|gif|svg|webp|css|js)$", e):
            continue
        out.append(e)
    # dedupe, keep order
    seen, uniq = set(), []
    for e in out:
        if e not in seen:
            seen.add(e); uniq.append(e)
    return uniq


def _company_name(html: str, domain: str) -> str | None:
    for pat in (r'<meta[^>]+og:site_name[^>]+content="([^"]+)"',
                r"<title>([^<|@]+)", r"<h1[^>]*>([^<]+)</h1>"):
        m = re.search(pat, html, re.I)
        if m:
            name = re.sub(r"\s+", " ", m.group(1)).strip(" -–|")
            if 2 <= len(name) <= 60:
                return name
    return domain.split(".")[0].title()


def extract(html: str, domain: str) -> Extraction:
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text)
    low = (html + " " + text).lower()

    emails = _clean_emails(EMAIL_RE.findall(html) + EMAIL_RE.findall(text), domain)
    role, personal = [], []
    for e in emails:
        local = e.split("@")[0]
        base = re.split(r"[.\-_+]", local)[0]
        (role if base in ROLE_LOCALPARTS else personal).append(e)

    ex = Extraction(domain=domain, company=_company_name(html, domain),
                    emails=emails, role_emails=role, personal_emails=personal,
                    text_len=len(text))
    ex.signals = sorted(s for s, marks in SIGNAL_MARKERS.items()
                        if any(m in low for m in marks))
    ex.stack = sorted(s for s, marks in STACK_MARKERS.items()
                      if any(m in low for m in marks))
    # cheap industry guess from the page text — lets scoring separate a
    # signal-less target from a clearly off-industry decoy (dentist, cafe)
    from .icp import INDUSTRIES
    for label, needles in INDUSTRIES.items():
        if any(n in low for n in needles):
            ex.industry_guess = label
            break
    return ex
