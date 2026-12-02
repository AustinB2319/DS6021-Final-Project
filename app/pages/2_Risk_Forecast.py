"""
The final model's 7-day volatility risk call, with its DataFacts panel.
Users can look up any day (or jump to a market event) to see what the model
predicted and what actually happened the following week.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components import datafacts, loaders
from components.sidebar import setup
from config import ASSET_NAMES, MODEL_NAMES, ONCHAIN_ASSETS

asset = setup("Risk Forecast", icon="⚡")

preds, metrics = loaders.predictions(), loaders.metrics()
if preds is None or metrics is None:
    loaders.missing_notice("predictions.csv / metrics.json", "Diego")
    st.stop()

final = metrics["final_model"]
model = final["model"]
# Assets without on-chain data fall back to the market-only version of the final model
feature_set = final["feature_set"] if asset in ONCHAIN_ASSETS else "market"
entry = loaders.model_entry(model, feature_set)
threshold = loaders.threshold_for(model, feature_set)

p = (preds[(preds["asset"] == asset) & (preds["model"] == model)
           & (preds["feature_set"] == feature_set)]
     .sort_values("date").reset_index(drop=True))
first_day, last_day = p["date"].min().date(), p["date"].max().date()
test_dates = p.loc[p["split"] == "test", "date"]
test_start_day = test_dates.min().date() if len(test_dates) else first_day

# ---- choose the day to show ------------------------------------------------
st.html('<div class="cl-eyebrow">Choose a day</div>')
mode = st.radio("Show", ["Latest forecast", "Pick a date", "Jump to a market event"],
                horizontal=True, label_visibility="collapsed")
show_train = st.toggle(
    "Include training period (2021–2024)", value=False, key="show_train",
    help="By default you can only pick 2025 days, which the model never saw during "
         "training. Training-period predictions come from walk-forward cross-validation.")
lo = first_day if show_train else test_start_day

chosen = last_day
if mode == "Pick a date":
    chosen = st.date_input("Date", value=last_day, min_value=lo, max_value=last_day,
                           help="See what the model predicted on any available day.")
elif mode == "Jump to a market event":
    events = loaders.events()
    # Forecast from the day BEFORE each event, so it only uses information available then
    ev = (events[events["asset"].isin([asset, "all"])
                 & (events["date"] - pd.Timedelta(days=1)).dt.date.between(lo, last_day)]
          .sort_values("date") if events is not None else pd.DataFrame())
    if events is None:
        st.info("No market events yet. They'll appear here once `events.csv` is added to the repo.")
    elif ev.empty:
        st.info("No events in this period for this asset. Turn on the training period above "
                "to include 2021–2024." if not show_train else "No events for this asset.")
    else:
        label = st.selectbox("Event", ev.index, key="event_pick",
                             format_func=lambda i: f"{ev.at[i, 'date']:%b %d, %Y} · {ev.at[i, 'title']}")
        chosen = (ev.at[label, "date"] - pd.Timedelta(days=1)).date()
        st.caption("Shows the forecast from the day before the event, using only data "
                   "available then: did the model see the volatile week coming?")

row = p[p["date"].dt.date <= chosen].iloc[-1]
prob = row["prob_high_vol"]
is_high = prob >= threshold
in_test = row["split"] == "test"

# ---- what actually happened -------------------------------------------------
if pd.isna(row["actual"]):
    outcome, verdict, vcls = "Not known yet", "Fewer than 7 days of data after this date", ""
else:
    was_high = int(row["actual"]) == 1
    outcome = "High-volatility week" if was_high else "Normal week"
    verdict, vcls = {(True, True): ("Correct: flagged a week that turned volatile", "good"),
                     (False, False): ("Correct: called a normal week", "good"),
                     (True, False): ("False alarm: flagged, but the week was normal", "bad"),
                     (False, True): ("Missed: the week turned volatile", "bad")}[(is_high, was_high)]

feats = loaders.features()
realized = None
if feats is not None:
    match = feats[(feats["asset"] == asset) & (feats["date"] == row["date"])]
    if len(match) and pd.notna(match.iloc[0]["fwd_vol_7d"]):
        realized = match.iloc[0]["fwd_vol_7d"]

period = ("Out-of-sample: 2025 test period" if in_test
          else "Training period: cross-validated prediction")

left, right = st.columns([1, 2])
with left:
    cls = "high" if is_high else ""
    st.html(f"""
    <div class="cl-card {cls}">
      <div class="cl-eyebrow">{ASSET_NAMES[asset]} · 7-day risk forecast</div>
      <div class="cl-big {cls}">{"High volatility" if is_high else "Normal volatility"}</div>
      <div class="cl-sub">For the week after {row['date']:%b %d, %Y}</div>
      <div class="cl-bar"><div style="width:{prob:.0%}"></div></div>
      <div class="cl-sub"><span class="cl-mono">{prob:.0%}</span> probability of a high-volatility week
        · flagged at ≥ {threshold:.0%}</div>
      <div class="cl-divider"></div>
      <div class="cl-eyebrow cl-quiet">What actually happened</div>
      <div class="cl-outcome">{outcome}</div>
      {f'<div class="cl-sub">Realized volatility: <span class="cl-mono">{realized:.0%}</span> annualized</div>' if realized is not None else ''}
      <div class="cl-pill {vcls}">{verdict}</div>
      <div class="cl-sub cl-small">{period}</div>
    </div>""")
    st.caption(f"Model: {MODEL_NAMES.get(model, model)}. \"High\" means 7-day realized "
               "volatility above this asset's 75th percentile (2021–2024).")
    if not in_test:
        st.caption("⚠ Training-period predictions are only trustworthy because each one "
                   "comes from a model trained on earlier data (walk-forward cross-validation). "
                   "2025 predictions are fully out-of-sample.")

with right:
    test_start = p.loc[p["split"] == "test", "date"].min()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=p["date"], y=p["prob_high_vol"], name="Predicted probability",
                             line=dict(width=1.2, color="#ea580c"),
                             fill="tozeroy", fillcolor="rgba(234,88,12,0.10)"))
    hits = p[p["actual"] == 1]
    fig.add_trace(go.Scatter(x=hits["date"], y=[1.03] * len(hits), mode="markers",
                             name="Actual high-vol week",
                             marker=dict(symbol="line-ns-open", size=7, color="#52525b")))
    fig.add_hline(y=threshold, line_dash="dot", line_color="#71717a")
    if pd.notna(test_start):
        fig.add_vrect(x0=test_start, x1=p["date"].max(), fillcolor="rgba(24,24,27,0.05)",
                      line_width=0, annotation_text="2025 test", annotation_position="top left",
                      annotation_font_color="#71717a")
    fig.add_vline(x=row["date"], line_color="#18181b", line_width=1.5)
    fig.add_trace(go.Scatter(x=[row["date"]], y=[prob], mode="markers", name="Selected day",
                             marker=dict(size=11, color="#ea580c",
                                         line=dict(width=2, color="#18181b"))))
    # Zoom to the months around the selected day; double-click the chart to see 2021–2025
    x0 = max(row["date"] - pd.Timedelta(days=150), pd.Timestamp(lo))
    x1 = min(row["date"] + pd.Timedelta(days=60), p["date"].max())
    fig.update_layout(title="Predicted risk vs. what happened", height=420,
                      xaxis=dict(range=[x0, x1]),
                      yaxis=dict(range=[0, 1.08], tickformat=".0%"), margin=dict(t=50, b=10),
                      hovermode="x unified", legend=dict(orientation="h"))
    st.plotly_chart(fig, width="stretch", theme=None)
    st.caption("Zoomed to the months around the selected day. Double-click the chart "
               "to see all of 2021–2025.")

    dl = p[["date", "asset", "split", "model", "feature_set", "prob_high_vol", "pred", "actual"]]
    st.download_button("Download this asset's predictions (CSV)",
                       dl.assign(date=dl["date"].dt.strftime("%Y-%m-%d")).to_csv(index=False),
                       file_name=f"cryptolens_{asset}_predictions.csv", mime="text/csv")

datafacts.render(asset, entry, metrics, data_through=row["date"], prob=prob)
