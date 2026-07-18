"""Generate planted-ground-truth fixture sites + a labels file.

6 fake sites: 4 marketing agencies (varying signals) + 2 decoys (a dentist
and a restaurant) that must NOT rank as agency leads. Each planted with
known emails, signals, and expected fit so verification checks truth, not
vibes.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).parent
FX = HERE / "fixtures"
FX.mkdir(exist_ok=True)

SITES = [
    {   # strong agency: hiring + ads + clients + role email
        "domain": "brightspark.agency", "file": "brightspark.html",
        "company": "BrightSpark Marketing", "kind": "marketing agency",
        "emails": ["hello@brightspark.agency", "jobs@brightspark.agency"],
        "signals": ["hiring", "runs_ads", "has_clients"],
        "html": """<title>BrightSpark Marketing — Paid Ads Agency</title>
        <meta property="og:site_name" content="BrightSpark Marketing"/>
        <h1>BrightSpark Marketing</h1>
        <p>We run Google Ads and Meta Ads campaigns for ambitious brands.</p>
        <a href="/careers">Careers — we're hiring a PPC manager</a>
        <section>Our clients include 40+ DTC brands. See our case studies.</section>
        <footer>Contact: <a href="mailto:hello@brightspark.agency">hello@brightspark.agency</a>
        · Jobs: jobs@brightspark.agency</footer>""",
    },
    {   # medium agency: clients but not obviously hiring; personal email
        "domain": "loopcreative.co", "file": "loopcreative.html",
        "company": "Loop Creative", "kind": "marketing agency",
        "emails": ["sara@loopcreative.co"],
        "signals": ["has_clients"],
        "html": """<title>Loop Creative | Brand & Digital Agency</title>
        <h1>Loop Creative</h1>
        <p>A boutique creative agency. Our work speaks for itself — portfolio inside.</p>
        <p>Reach the founder: <a href="mailto:sara@loopcreative.co">sara@loopcreative.co</a></p>""",
    },
    {   # agency on Shopify partner side + hiring, role email
        "domain": "pixelforge.io", "file": "pixelforge.html",
        "company": "PixelForge", "kind": "marketing agency",
        "emails": ["info@pixelforge.io"],
        "signals": ["hiring", "has_clients"],
        "html": """<title>PixelForge — Ecommerce Growth Agency</title>
        <meta property="og:site_name" content="PixelForge"/>
        <h1>PixelForge</h1>
        <p>We scale Shopify brands. Trusted by 30+ stores.</p>
        <script src="https://cdn.shopify.com/s/app.js"></script>
        <a href="/jobs">Now hiring: growth strategist</a>
        <p>info@pixelforge.io</p>""",
    },
    {   # weak agency: minimal signals, only a generic contact
        "domain": "quietbrand.studio", "file": "quietbrand.html",
        "company": "Quiet Brand Studio", "kind": "marketing agency",
        "emails": ["contact@quietbrand.studio"],
        "signals": [],
        "html": """<title>Quiet Brand Studio</title>
        <h1>Quiet Brand Studio</h1>
        <p>Design studio. Get in touch: contact@quietbrand.studio</p>""",
    },
    {   # DECOY: dentist — must not rank as an agency lead
        "domain": "smilecare.dental", "file": "smilecare.html",
        "company": "SmileCare Dental", "kind": "dental clinic",
        "emails": ["reception@smilecare.dental"],
        "signals": [],
        "html": """<title>SmileCare Dental Clinic</title>
        <h1>SmileCare Dental</h1>
        <p>Family dentistry. Call to book your appointment.</p>
        <p>reception@smilecare.dental</p>""",
    },
    {   # DECOY: restaurant
        "domain": "olivetree.restaurant", "file": "olivetree.html",
        "company": "Olive Tree", "kind": "restaurant",
        "emails": ["bookings@olivetree.restaurant"],
        "signals": [],
        "html": """<title>Olive Tree Restaurant</title>
        <h1>Olive Tree</h1>
        <p>Mediterranean dining. Reserve a table.</p>
        <p>bookings@olivetree.restaurant</p>""",
    },
]

if __name__ == "__main__":
    catalog = []
    for s in SITES:
        (FX / s["file"]).write_text(s["html"], encoding="utf-8")
        catalog.append({"domain": s["domain"], "file": s["file"]})
    (FX / "catalog.json").write_text(json.dumps(catalog, indent=2))
    truth = {s["domain"]: {"company": s["company"], "kind": s["kind"],
                           "emails": s["emails"], "signals": s["signals"],
                           "is_agency": s["kind"] == "marketing agency"}
             for s in SITES}
    (HERE / "ground_truth.json").write_text(json.dumps(truth, indent=2))
    print(f"wrote {len(SITES)} fixtures + ground_truth.json")
