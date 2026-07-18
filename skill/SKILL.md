---
name: leadforge
description: Ahmad Bukhari's lead-generation engine — turn a plain-language description of an ideal customer into a ranked, contactable lead list. Use this whenever the user wants to find leads, prospects, or companies to reach out to; describes a target audience or niche ("small dental clinics in Texas", "Shopify brands that run ads"); asks to build a prospect list, replicate Hunter/Apollo/Clay, enrich or verify business emails, or prep an outreach list. Talk gibberish at it — it parses the niche, scrapes candidate sites, extracts and grades emails, scores fit × intent, and returns ranked leads. Free scraping stack, runs on Haiku or local models.
---

# leadforge — talk gibberish, get ranked leads

The engine behind the app. Same core, but here you drive it from Cowork with
your own connectors and controlled live sources. **Doctrine: the math ranks,
the model only reads** — so it runs the same on Haiku, Groq, or local
llama3.1.

## The pipeline

`ICP parse → discover candidates → fetch → extract → verify email → score → rank`

Each stage is deterministic except the optional ICP-gap fill. Emails are
graded A/B/C/F for deliverability risk (never faked as "100% valid").

## How to run it

The engine lives in `src/leadforge/`. Import and call `run()`:

```python
from leadforge.pipeline import run, Tier
icp, leads = run("small marketing agencies in the UK that run ads and are hiring",
                 tier=Tier.full(), source="fixture",
                 fixtures_dir="examples/fixtures")
```

- **Tiers.** `Tier.public()` = 3 leads, no export (the demo). `Tier.full()`
  = everything + export; `Tier.full(smtp=True)` adds SMTP mailbox probing
  (slower, and do it from an IP you don't mind being seen).
- **Model.** Pass `use_llm=True` to let a model fill ICP gaps; default is
  rules-only (zero model calls). Set `OLLAMA_MODEL` / `GROQ_API_KEY` /
  `GROQ_MODEL` to choose the model — Haiku-class is plenty.

## Live sources (this is where Cowork adds value over the app)

The bundled demo runs on a fixture catalog. For real runs, supply candidates:

```python
candidates = [{"domain": "acme.com", "url": "https://acme.com"}, ...]
icp, leads = run(query, tier=Tier.full(), source="live", candidates=candidates)
```

Get that candidate list from whatever the user has connected — a Cowork
connector (Apollo, Vibe Prospecting), a CSV they upload, a directory page
you crawl, or a search. Then leadforge does the extract → verify → score.
When you fetch live pages, respect robots.txt, per-site terms, and polite
rate limits; prefer role-based B2B addresses.

## After ranking — hand off to outreach

The scored leads carry `best_email`, `signals`, and `why`. To draft openers,
pair with the user's `salescout-agents` repo (personalized first lines from
the `signals`). Always leave the actual sending to the user, with a real
opt-out and provenance logged.

## Guardrails (bake in, don't skip)

Public/consented B2B data + opt-out + provenance = legitimate service.
EU personal emails need a lawful basis (legitimate-interest B2B is
defensible at normal volume). Never present an unverifiable email as
confirmed — the A/B/C/F grade is the honesty.
