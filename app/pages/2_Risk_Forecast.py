"""
The final model's 7-day volatility risk call, with its DataFacts panel.
Users can look up any day to see what the model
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
def pick_from_chart():
    """Clicking a day on the chart switches to "Pick a date" and selects that day."""
    points = st.session_state["rf_chart"].selection.points
    if points:
        st.session_state["rf_date"] = pd.Timestamp(points[0]["x"]).date()
        st.session_state["rf_mode"] = "Pick a date"


st.html('<div class="cl-eyebrow">Choose a day</div>')
mode = st.radio("Show", ["Latest forecast", "Pick a date"], key="rf_mode",
                horizontal=True, label_visibility="collapsed")
show_train = st.toggle(
    "Include training period (2021–2024)", value=False, key="show_train",
    help="Off: the chart and date picker cover 2025 only, which the model never saw during "
         "training. On: they also cover 2021–2024, where predictions come from walk-forward "
         "cross-validation.")
lo = first_day if show_train else test_start_day

# Keep the picked day inside the range on offer (e.g. after turning the training period off)
if not lo <= st.session_state.get("rf_date", last_day) <= last_day:
    st.session_state["rf_date"] = last_day
st.session_state.setdefault("rf_date", last_day)

chosen = last_day
if mode == "Pick a date":
    chosen = st.date_input("Date", key="rf_date", min_value=lo, max_value=last_day,
                           help="Or click any day on the chart.")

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
    shown = p if show_train else p[p["split"] == "test"]        # the toggle sets the chart's span
    fig = go.Figure()
    # Near-invisible markers make every day clickable (clicks only register on markers)
    KEEP = dict(selected=dict(marker=dict(opacity=0.01)), unselected=dict(marker=dict(opacity=0.01)))
    fig.add_trace(go.Scatter(x=shown["date"], y=shown["prob_high_vol"], name="Predicted probability",
                             mode="lines+markers", marker=dict(size=6, color="#ea580c", opacity=0.01),
                             **KEEP, line=dict(width=1.2, color="#ea580c"),
                             fill="tozeroy", fillcolor="rgba(234,88,12,0.10)"))
    # Was each day's call right? One row of ticks per kind of outcome, above the chart
    known = shown[shown["actual"].notna()]
    flagged, volatile = known["prob_high_vol"] >= threshold, known["actual"] == 1
    OUTCOMES = [("Caught", flagged & volatile, 1.16, "#15803d"),
                ("Missed", ~flagged & volatile, 1.11, "#dc2626"),
                ("False alarm", flagged & ~volatile, 1.06, "#d97706")]
    is_test = known["split"] == "test"
    for name, mask, y, color in OUTCOMES:
        # 2025 ticks are solid; 2021-2024 ticks are faded (cross-validated, used for tuning)
        for part, opacity, label in [(~is_test, 0.35, f"{name} (2021–24, CV)"), (is_test, 1.0, name)]:
            days = known.loc[mask & part, "date"]
            if days.empty:
                continue
            fig.add_trace(go.Scatter(x=days, y=[y] * len(days), mode="markers", name=name,
                                     legendgroup=name, showlegend=bool(opacity == 1.0 or not is_test.any()),
                                     opacity=opacity, selected=dict(marker=dict(opacity=1)),
                                     unselected=dict(marker=dict(opacity=1)),
                                     marker=dict(symbol="line-ns-open", size=9, color=color,
                                                 line=dict(width=2, color=color)),
                                     hovertemplate=label + "<extra></extra>"))
    fig.add_hline(y=threshold, line_dash="dot", line_color="#71717a",
                  annotation_text=f"Warning threshold ({threshold:.0%})",
                  annotation_position="top left", annotation_font_color="#52525b")
    if show_train and pd.notna(test_start):
        fig.add_vrect(x0=test_start, x1=p["date"].max(), fillcolor="rgba(24,24,27,0.05)",
                      line_width=0, annotation_text="2025 test", annotation_position="top left",
                      annotation_font_color="#71717a")
    fig.add_vline(x=row["date"], line_color="#18181b", line_width=1.5)
    fig.add_trace(go.Scatter(x=[row["date"]], y=[prob], mode="markers", name="Selected day",
                             selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)),
                             marker=dict(size=11, color="#ea580c",
                                         line=dict(width=2, color="#18181b"))))
    pad = pd.Timedelta(days=5)
    fig.update_layout(title="Predicted risk vs. what happened", height=420,
                      xaxis=dict(range=[shown["date"].min() - pad, shown["date"].max() + pad]),
                      yaxis=dict(range=[0, 1.2], tickformat=".0%", tickvals=[0, .2, .4, .6, .8, 1]),
                      margin=dict(t=50, b=10),
                      hovermode="x unified", legend=dict(orientation="h"), clickmode="event+select")
    st.plotly_chart(fig, width="stretch", theme=None, key="rf_chart",
                    on_select=pick_from_chart, selection_mode="points")
    def tally(part):
        f, v = flagged[part], volatile[part]
        return (f"caught {int((f & v).sum())} of {int(v.sum())} days that led into a volatile week, "
                f"missed {int((~f & v).sum())}, and raised {int((f & ~v).sum())} false alarms")
    lines = [f"**2025 test (out-of-sample):** {tally(is_test)}."]
    if show_train and (~is_test).any():
        lines.append(f"**2021–2024 (cross-validated, faded ticks):** {tally(~is_test)}. These "
                     f"predictions also chose the model's settings and the {threshold:.0%} threshold, so they "
                     "run a little optimistic; 2025 is the honest score.")
    st.caption("  \n".join(lines) + "  \nCorrect calls of a normal week aren't marked (they're most days).")
    st.caption("Orange area: the model's daily probability of a high-volatility week. "
               "Dotted line: the warning threshold; days above it are flagged High. "
               "Ticks along the top: green = caught, red = missed, amber = false alarm. "
               "**Click any day on the chart to see that day's forecast.**")

    dl = p[["date", "asset", "split", "model", "feature_set", "prob_high_vol", "pred", "actual"]]
    st.download_button("Download this asset's predictions (CSV)",
                       dl.assign(date=dl["date"].dt.strftime("%Y-%m-%d")).to_csv(index=False),
                       file_name=f"cryptolens_{asset}_predictions.csv", mime="text/csv")

datafacts.render(asset, entry, metrics, data_through=row["date"], prob=prob)
