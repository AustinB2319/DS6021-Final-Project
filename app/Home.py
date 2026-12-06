"""CryptoLens home page. Run from the repo root:  streamlit run app/Home.py"""

import streamlit as st

from components import loaders
from components.sidebar import setup
from config import ASSET_NAMES, FEATURE_SET_NAMES, LOGO_FULL, MODEL_NAMES

asset = setup("Home", header=not LOGO_FULL.exists())

intro = ("**Predicting 7-day cryptocurrency volatility risk and market regimes, "
         "with transparent DataFacts behind every prediction.**\n\n"
         "Rather than forecasting prices, CryptoLens asks a narrower question: *is this asset "
         "likely to enter a high-volatility week?* It also asks whether blockchain activity "
         "improves that prediction beyond market data alone.")
if LOGO_FULL.exists():
    logo_col, text_col = st.columns([1, 2.2], vertical_alignment="center")
    logo_col.image(str(LOGO_FULL), width="stretch")
    text_col.markdown(intro)
else:
    st.markdown(intro)

master, preds, regimes, metrics = (loaders.master(), loaders.predictions(),
                                   loaders.regimes(), loaders.metrics())

# ---- bottom-line banner: every number comes from metrics.json ---------------
if metrics is not None:
    fm = metrics["final_model"]
    best = loaders.model_entry(fm["model"], fm["feature_set"])
    base = next((e for e in metrics["models"] if e["model"] == "baseline"), None)
    mkt = loaders.model_entry(fm["model"], "market")
    onc = loaders.model_entry(fm["model"], "market_onchain")
    if best is not None:
        auc = best["test"]["roc_auc"]
        lift = auc - base["test"]["roc_auc"] if base else None
        oc_delta = (onc["test"]["roc_auc"] - mkt["test"]["roc_auc"]) if (mkt and onc) else None
        if oc_delta is None:
            oc_line = ""
        elif oc_delta > 0.005:
            oc_line = (f" Adding on-chain data raised ROC-AUC by <em>{oc_delta:+.2f}</em> "
                       "for the same model.")
        else:
            oc_line = " Adding on-chain data <em>did not improve</em> the same model."
        name = MODEL_NAMES.get(fm["model"], fm["model"])
        fs_name = FEATURE_SET_NAMES.get(fm["feature_set"], fm["feature_set"]).lower()
        n_models = len({e["model"] for e in metrics["models"]})
        st.html(f"""
        <div class="cl-hero">
          <div class="cl-eyebrow">The bottom line · 2025 test set</div>
          <div class="cl-hero-head">The {name.lower()} ({fs_name}) caught
            <em>{best['test']['recall']:.0%}</em> of high-volatility weeks.{oc_line}</div>
          <div class="cl-stats">
            <div class="cl-stat"><div class="k">Best model</div><div class="v">{name}</div></div>
            <div class="cl-stat"><div class="k">Test ROC-AUC</div><div class="v accent">{auc:.2f}</div></div>
            <div class="cl-stat"><div class="k">vs. naive baseline</div>
              <div class="v">{f"{lift:+.2f}" if lift is not None else "n/a"}</div></div>
            <div class="cl-stat"><div class="k">On-chain effect</div>
              <div class="v">{f"{oc_delta:+.2f}" if oc_delta is not None else "n/a"}</div></div>
            <div class="cl-stat"><div class="k">Models compared</div><div class="v">{n_models}</div></div>
          </div>
        </div>""")

st.subheader(f"Snapshot: {ASSET_NAMES[asset]}")
if master is not None:
    as_of = master.loc[master["asset"] == asset, "date"].max()
    st.caption(f"As of {as_of:%b %d, %Y}, the last day in our dataset. "
               "These are not live prices.")
c1, c2, c3 = st.columns(3)

if master is not None:
    m = master[master["asset"] == asset].sort_values("date")
    last, prev = m.iloc[-1], m.iloc[-8]
    price = last["close"]
    c1.metric(f"Close on {last['date']:%b %d, %Y} (USDT)", f"{price:,.2f}" if price >= 1 else f"{price:.4f}",
              f"{last['close'] / prev['close'] - 1:+.1%} vs. 7 days ago")

if preds is not None and metrics is not None:
    final = metrics["final_model"]
    p = preds[(preds["asset"] == asset) & (preds["model"] == final["model"])]
    fs = final["feature_set"] if (p["feature_set"] == final["feature_set"]).any() else "market"
    p = p[p["feature_set"] == fs].sort_values("date")
    if len(p):
        prob = p.iloc[-1]["prob_high_vol"]
        c2.metric(f"Risk for the week after {p.iloc[-1]['date']:%b %d}", "High" if prob >= loaders.threshold_for(final["model"], fs) else "Normal",
                  f"{prob:.0%} probability", delta_color="off")

if regimes is not None:
    r = regimes[regimes["asset"] == asset].sort_values("date")
    if len(r):
        full = loaders.regime_label(r.iloc[-1]["regime_name"])        # e.g. "Lower on-chain activity"
        c3.metric(f"On-chain regime · {r.iloc[-1]['date']:%b %d, %Y}", full.split(" on-chain")[0],
                  help=f"{full}. See the Market Regimes page.")
    else:
        c3.metric("Market regime", "n/a",
                  help="Regimes are built from on-chain data, which isn't available for this asset.")

st.divider()
st.markdown(
    "**Explore**\n"
    "- **Asset Explorer**: price and volatility history for any date range\n"
    "- **Risk Forecast**: the model's 7-day risk call for any day since 2021, what actually "
    "happened, and its DataFacts\n"
    "- **Model Comparison**: market-only vs. market + on-chain against a naive baseline, "
    "plus a threshold slider, confusion matrix and ROC curves\n"
    "- **Market Regimes**: what K-means and PCA found in the data"
)
st.caption("Pick an asset in the sidebar; it carries across every page.")
