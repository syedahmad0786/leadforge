"""leadforge LIVE DEMO — talk gibberish, get ranked leads.

Two tiers, one gate:
- PUBLIC (default): 3 leads, no export, runs on the bundled sample niche —
  the marketing funnel. Proves capability, gives nothing bulk-usable away.
- FULL: unlock with a passphrase (LEADFORGE_FULL secret) for you/clients —
  all leads, export, and optional SMTP verification.

Runs on the bundled fixture catalog by default (no live scraping in the
public demo — that stays in your controlled internal runs)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import streamlit as st

from aixcel_brand import brand, footer
from leadforge.icp import parse
from leadforge.pipeline import Tier, run, to_rows

FX = ROOT / "examples" / "fixtures"

st.set_page_config(page_title="leadforge — talk gibberish, get leads",
                   page_icon="🎯", layout="wide")
brand("🎯 leadforge",
      "**Describe your ideal customer in plain words → get a ranked, "
      "contactable lead list.** No forms, no filters to configure — say it "
      "however it comes out. Free scraping stack under the hood; the math "
      "ranks, the model only reads. "
      "[Code](https://github.com/syedahmad0786/leadforge)",
      chips=["gibberish → ICP", "free scraping stack", "email verify A/B/C",
             "runs on Haiku / local", "no API keys"])

# --- tier gate ----------------------------------------------------------------
def _full_unlocked() -> bool:
    secret = os.getenv("LEADFORGE_FULL") or st.secrets.get("LEADFORGE_FULL", "")
    if not secret:
        return False
    with st.sidebar:
        st.markdown("**Full access**")
        pw = st.text_input("Passphrase", type="password")
    return pw == secret

full = _full_unlocked()
tier = Tier.full() if full else Tier.public()
st.caption(f"Tier: **{tier.name}** — "
           + ("all leads + export unlocked." if full
              else "showing top 3, no export. This is the public demo."))

left, right = st.columns([1, 2], gap="large")
with left:
    st.subheader("1 · Say what you're after")
    q = st.text_area("Talk gibberish — niche, place, size, signals…",
                     "small marketing agencies in the UK that run paid ads "
                     "and are hiring, skip anyone without clients", height=120)
    go = st.button("Find leads", type="primary", use_container_width=True)

if go or "lf_leads" not in st.session_state:
    icp, leads = run(q, tier=tier, source="fixture", fixtures_dir=FX)
    st.session_state.lf_icp, st.session_state.lf_leads = icp, leads

icp, leads = st.session_state.lf_icp, st.session_state.lf_leads

with left:
    st.markdown("**Understood as:**")
    st.info(icp.summary())
    st.caption(f"industry: `{icp.industry}` · region: `{icp.region}` · "
               f"size: `{icp.size}` · require: `{icp.signals}` · "
               f"exclude: `{icp.exclude}`")

with right:
    st.subheader(f"2 · {len(leads)} ranked leads")
    rows = to_rows(leads)
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with st.expander("Why these ranks? (every point explained)"):
        for l in leads:
            st.markdown(f"**{l.grade} · {l.score} · {l.company}**")
            for w in l.why:
                st.caption(w)

    if tier.export:
        st.download_button("Export leads CSV",
                           pd.DataFrame(rows).to_csv(index=False).encode(),
                           "leadforge_leads.csv", "text/csv", type="primary")
    else:
        st.warning("🔒 Public demo shows 3 leads, export disabled. The full "
                   "engine returns the whole list with verified emails and "
                   "CSV export — that's the client version.")

st.divider()
st.caption("Email grades — A: SMTP-confirmed · B: MX ok, provider blocks "
           "probing / catch-all · C: syntax+MX ok · F: undeliverable. "
           "Honest by design: we grade deliverability risk, never fake "
           "'100% valid'.")
footer("the math ranks, the model only reads — so it runs the same on "
       "Haiku, Groq, or local llama3.1")
