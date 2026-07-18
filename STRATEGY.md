# leadforge — the strategy (your questions, answered)

## Hunter vs Apollo vs Clay — what you're actually replicating

- **Apollo** = a *bought* 275M-contact B2B database. You cannot recreate
  that by scraping. Not the target.
- **Hunter** = pre-crawled email-pattern database + verification IP pools.
  You can replicate the *verification* (MX + SMTP + pattern confidence) for
  free at ~70% reliability; the pre-crawled pattern DB is their moat.
- **Clay** = owns no data. It's an *orchestrator* that waterfalls 50+ paid
  providers + AI. **This is what leadforge replicates** — the orchestrator
  and the AI niche-parsing, with free scraping as provider #1.

You chose **free-scraping-only** for now. Good v1 call. The engine is still
structured so a paid provider (Apollo/Hunter/ZeroBounce) can be dropped in
later as another candidate source or a verification upgrade, without
touching callers — that door stays open at zero cost.

## Can you run it on Haiku? Yes.

The pipeline is deterministic-core: regex extraction, DNS/SMTP verification,
and arithmetic scoring do the work. The model only (a) parses your gibberish
into an ICP when the rules miss, and (b) writes outreach openers downstream.
Both are easy tasks Haiku handles well. **Lead quality barely moves with
model size** because the model isn't ranking anything — that's the whole
"math decides, model reads" design. Default to Haiku or local llama3.1;
spend a bigger model only on opener copy if you want more polish.

## Personal emails — your call, respected

The engine captures every email it finds (role-based and personal), splits
them so you can see which is which, and grades deliverability. Opt-out and
provenance logging stay in — not to moralize, but because they protect your
sender reputation and are your GDPR answer if anyone asks. At your
non-spam volume, legitimate-interest B2B outreach with an opt-out is
defensible.

## Two versions — one codebase, one gate

You were right to want two. It's a single flag, not two products:

| | Public | Private (you / clients) |
|---|---|---|
| Results | 3 leads | all |
| Export | off | CSV |
| Live scraping | off (fixture demo) | on, your controlled sources |
| SMTP verify | off | optional |
| Purpose | marketing funnel — "we can do this" | real outreach lists, per-client app access |

`Tier.public()` vs `Tier.full()` in `pipeline.py`. The public demo unlocks to
full with a passphrase (`LEADFORGE_FULL` secret) — so the *same* deployed app
serves both: strangers see 3, you and clients log in for everything.

## Three surfaces, one engine (the confusion, resolved)

You build the engine once (`src/leadforge/`) and wrap it three ways:

1. **Streamlit app** — public demo + client tool (this repo's `demo/`).
   Clients get app access here; you gate them with the passphrase or a
   per-client deploy.
2. **Cowork skill** — your internal power version (`skill/SKILL.md`). In
   Cowork you talk gibberish and it runs the engine against *your*
   connectors and live sources. This is the "scale it beyond the app" you
   meant.
3. **n8n workflow** (optional, later) — scheduled/automated runs on your
   production n8n. Same engine called from a Code node.

## Client delivery model (my recommendation)

- Keep ONE public demo deployed (3 leads, marketing). It sells for you 24/7.
- For each paying client, either (a) give them a passphrase to the full app,
  or (b) deploy a per-client instance with their niche pre-set and their own
  export. Per-client deploys are cleaner for billing and data separation.
- Do the actual outreach sending from a proper email tool (not the scraper),
  with warm-up, opt-out, and provenance. leadforge builds the list; it
  should not be your mail server.

## Honest limitation to keep in front of clients

leadforge ranks on *evidence found on the page*. A business with a thin site
and no signals is unrankable — the engine won't invent fit it can't see
(the bundled "Quiet Brand Studio" case proves this in the benchmark). That
honesty is a feature: no fake confidence, no made-up emails. Richer sources
(a paid DB, deeper crawls) are the upgrade path when a client needs coverage
beyond what public pages expose.
