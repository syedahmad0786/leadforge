<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/pattern-Clay--style_orchestrator-blueviolet" alt="Pattern"/>
  <img src="https://img.shields.io/badge/runs_on-Haiku_%2F_local_llama3.1-7ee787" alt="Models"/>
  <img src="https://img.shields.io/badge/API_keys-none_required-7ee787" alt="No keys"/>
  <img src="https://img.shields.io/badge/verified-planted_ground_truth-7ee787" alt="Verified"/>
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT"/>
</p>

# leadforge — talk gibberish, get ranked leads

Describe your ideal customer however it comes out of your mouth —
*"small marketing agencies in the UK that run paid ads and are hiring, skip
anyone without clients"* — and get a ranked, contactable lead list.

```text
Understood: small marketing agency in UK · require: hiring, runs_ads, has_clients

GR SCORE  COMPANY                BEST EMAIL                 EGRADE  SIGNALS
A    85   BrightSpark Marketing  hello@brightspark.agency   A       has_clients, hiring, runs_ads
A    82   PixelForge             info@pixelforge.io         B       has_clients, hiring
B    67   Loop Creative          sara@loopcreative.co       C       has_clients
```

**[→ live demo](https://leadforge-live.streamlit.app)** — public tier shows
3 leads; the full engine (all leads + verified emails + export) is the client
version behind a passphrase.

## What it is (and isn't)

A **Clay-style orchestrator**, not an Apollo clone. Apollo's moat is a bought
275M-contact database you can't scrape into existence. Clay owns no data — it
orchestrates providers + AI. leadforge does the same, with the **free
scraping stack** (Crawl4AI / curl_cffi / Scrapy-class crawling) as provider
#1, and clean seams to add a paid DB later.

| Stage | How | Model? |
|---|---|---|
| gibberish → ICP | rules-first keyword + parity negation, LLM only fills gaps | optional |
| discover | fixture catalog (demo) or your live/connector candidates | no |
| fetch | curl_cffi stealth (live) / fixture (demo) | no |
| extract | regex: emails (role vs personal), signals, tech stack, industry | no |
| verify email | syntax + MX + optional SMTP probe → grade A/B/C/F | no |
| score | fit × intent × reachability, every point explained | no |

**The math ranks, the model only reads** — so it runs the same on Haiku,
Groq free tier, or local llama3.1. No API key needed for the core.

## Verified against planted ground truth

`python verify.py` → 6 fixture sites (4 agencies of varying evidence + a
dentist + a restaurant decoy), labels committed. It falsified v1 twice:

1. **Double negative read backwards.** *"skip anyone without clients"* parsed
   as *exclude* clients — the opposite of the intent (require clients). Fixed
   with parity counting over the clause; verified across four negation cases.
2. **A signal-less agency was indistinguishable from a dentist** — correctly,
   because its page showed zero agency evidence. Rather than fake it, the
   engine floors unrankable sites and we assert the honest claim: every
   *evidence-bearing* agency strictly outranks every decoy. Off-industry
   pages get a −30 fit penalty so a dentist never tops your agency list.

Final: parser 4/4, evidence-bearing agencies strictly rank above all decoys,
all planted emails extracted (none invented), public tier caps at 3.

## Two tiers, one gate

`Tier.public()` = 3 leads, no export (your marketing funnel).
`Tier.full()` = everything + CSV + optional SMTP verify (you / clients).
The deployed public app unlocks to full with a `LEADFORGE_FULL` passphrase,
so one deployment serves strangers (3 leads) and clients (everything).

## Quickstart

```bash
pip install -r requirements.txt
python examples/make_fixtures.py
python verify.py                                   # the benchmark
python cli.py "marketing agencies that run ads and are hiring" --full
streamlit run demo/streamlit_app.py
```

## Honest scope (v0.1)

Ranks on evidence found on public pages — a thin site with no signals is
unrankable, by design (no invented fit, no fake emails). SMTP verification is
~70% (big providers block probing; catch-all domains are unconfirmable) —
graded honestly, not hidden. Discovery in the demo is a fixture catalog; live
runs need you to supply candidate URLs (a crawl, a connector, or a CSV).
Email grades are deliverability *risk*, never a guarantee. Full strategy,
including the two-version client model, in [STRATEGY.md](STRATEGY.md).

---

<p align="center">Built by <a href="https://github.com/syedahmad0786">Ahmad Bukhari</a> — AI &amp; Automation Architect · <i>agentic systems that run real businesses, not just demos</i></p>
