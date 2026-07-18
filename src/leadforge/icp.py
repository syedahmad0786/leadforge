"""Gibberish -> structured ICP (Ideal Customer Profile).

You talk normally ("find me small marketing agencies in the UK that do
paid ads and are probably hiring"), this returns a structured filter the
rest of the pipeline runs on.

Doctrine: rules-first, LLM-fallback. A deterministic keyword pass handles
the common cases for free with no model at all; the LLM only fills gaps.
That's why this runs fine on Haiku or local llama3.1 — the model isn't
carrying the accuracy, the rules are.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field, asdict

# --- deterministic vocabularies (extend freely) -------------------------------
INDUSTRIES = {
    "marketing agency": ["marketing agenc", "ad agenc", "advertising agenc",
                         "creative agenc", "digital agenc", "growth agenc"],
    "dental clinic": ["dental", "dentist", "orthodont"],
    "medical clinic": ["clinic", "medical practice", "physio", "chiropract"],
    "ecommerce brand": ["ecommerce", "e-commerce", "shopify", "dtc", "online store"],
    "saas": ["saas", "software company", "b2b software"],
    "restaurant": ["restaurant", "cafe", "coffee shop", "eatery"],
    "law firm": ["law firm", "attorney", "legal practice", "solicitor"],
    "real estate": ["real estate", "realtor", "property"],
}
REGIONS = {
    "US": ["us", "usa", "united states", "america", "u.s."],
    "UK": ["uk", "united kingdom", "britain", "england", "london"],
    "CA": ["canada", "canadian"],
    "AU": ["australia", "australian"],
    "EU": ["europe", "european", "eu"],
}
SIZE = {
    "solo": ["solo", "freelanc", "one person", "1 person"],
    "small": ["small", "boutique", "1-10", "under 10", "<10", "startup"],
    "mid": ["mid", "medium", "10-50", "growing"],
    "large": ["large", "enterprise", "50+", "big"],
}
# intent / qualifying signals we can later look for on their site
SIGNAL_VOCAB = {
    "hiring": ["hiring", "recruit", "careers", "join our team", "we're growing"],
    "runs_ads": ["paid ads", "ppc", "google ads", "meta ads", "ad spend",
                 "runs ads", "run ads", "running ads", "paid media", "paid social"],
    "has_clients": ["client", "portfolio", "case stud", "our work"],
    "no_online_booking": ["no online booking", "call to book", "phone only"],
    "uses_shopify": ["shopify"],
    "recently_funded": ["funded", "raised", "series a", "seed round"],
}
# Tokens that flip polarity. "skip anyone WITHOUT clients" has TWO of them
# (skip + without) = a double negative = REQUIRE clients. So we count parity,
# not mere presence — odd count excludes, even count (incl. plain phrasing)
# requires. This exact case falsified v1, which read it backwards.
NEG_TOKENS = ["not", "no", "without", "except", "avoid", "exclude",
              "skip", "ignore", "drop", "don't", "dont", "never"]


@dataclass
class ICP:
    industry: str | None = None
    region: str | None = None
    size: str | None = None
    signals: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)   # free-text leftovers
    raw: str = ""

    def summary(self) -> str:
        bits = [self.size, self.industry, f"in {self.region}" if self.region else None]
        head = " ".join(b for b in bits if b) or "businesses"
        tail = f" · signals: {', '.join(self.signals)}" if self.signals else ""
        exc = f" · exclude: {', '.join(self.exclude)}" if self.exclude else ""
        return head + tail + exc

    def as_dict(self) -> dict:
        return asdict(self)


def _first_hit(text: str, table: dict[str, list[str]]) -> str | None:
    for label, needles in table.items():
        if any(n in text for n in needles):
            return label
    return None


def _all_hits(text: str, table: dict[str, list[str]]) -> list[str]:
    return [label for label, needles in table.items()
            if any(n in text for n in needles)]


def parse_rules(text: str) -> ICP:
    """Deterministic pass — no model. Handles the bulk of real phrasings."""
    t = f" {text.lower().strip()} "
    icp = ICP(raw=text)
    icp.industry = _first_hit(t, INDUSTRIES)
    icp.region = _first_hit(t, REGIONS)
    icp.size = _first_hit(t, SIZE)

    # signals, with parity-based negation over the preceding clause so
    # double negatives ("skip anyone without clients") resolve to REQUIRE.
    for sig, needles in SIGNAL_VOCAB.items():
        for n in needles:
            idx = t.find(n)
            if idx == -1:
                continue
            window = t[max(0, idx - 40):idx]
            # count polarity flips as whole words in the window
            flips = sum(len(re.findall(rf"\b{re.escape(tok)}\b", window))
                        for tok in NEG_TOKENS)
            if flips % 2 == 1:
                icp.exclude.append(sig)
            else:
                icp.signals.append(sig)
            break
    icp.signals = sorted(set(icp.signals))
    icp.exclude = sorted(set(icp.exclude))
    return icp


LLM_SYSTEM = (
    "Extract a B2B lead-targeting profile from the user's text. Reply ONLY "
    'with JSON: {"industry": str|null, "region": "US"|"UK"|"CA"|"AU"|"EU"|null, '
    '"size": "solo"|"small"|"mid"|"large"|null, "signals": [str], '
    '"exclude": [str]}. Signals are qualifying traits like hiring, runs_ads, '
    "has_clients, uses_shopify, recently_funded. Keep it terse."
)


def _get_llm(temperature: float = 0.0):
    if os.getenv("GROQ_API_KEY"):
        from langchain_groq import ChatGroq
        return ChatGroq(model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
                        temperature=temperature)
    from langchain_ollama import ChatOllama
    return ChatOllama(model=os.getenv("OLLAMA_MODEL", "llama3.1"),
                      temperature=temperature,
                      num_ctx=int(os.getenv("OLLAMA_NUM_CTX", "8192")))


def parse(text: str, use_llm: bool = False) -> ICP:
    """Rules first; if key fields are missing AND use_llm, let a model fill.

    The rules alone are enough for the demo and for most real phrasings.
    use_llm is opt-in so the pipeline runs with zero model calls by default.
    """
    icp = parse_rules(text)
    if use_llm and (icp.industry is None or icp.region is None):
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            reply = _get_llm().invoke(
                [SystemMessage(content=LLM_SYSTEM), HumanMessage(content=text)])
            m = re.search(r"\{.*\}", reply.content, re.S)
            if m:
                data = json.loads(m.group(0))
                icp.industry = icp.industry or data.get("industry")
                icp.region = icp.region or data.get("region")
                icp.size = icp.size or data.get("size")
                icp.signals = sorted(set(icp.signals) | set(data.get("signals") or []))
                icp.exclude = sorted(set(icp.exclude) | set(data.get("exclude") or []))
        except Exception:
            pass    # rules result stands; never let a model failure break parsing
    return icp
