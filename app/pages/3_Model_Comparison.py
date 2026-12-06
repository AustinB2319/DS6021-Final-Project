"""
Market-only vs. market + on-chain, every model against the naive baseline,
plus an interactive look at the threshold trade-off (confusion matrix, ROC).
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components import loaders
from components.sidebar import setup
from config import FEATURE_SET_NAMES, MODEL_NAMES

setup("Model Comparison", icon="⚖️")

metrics, preds = loaders.metrics(), loaders.predictions()
if metrics is None:
    loaders.missing_notice("metrics.json", "Diego")
    st.stop()

st.markdown("**Research question:** does adding blockchain/on-chain activity improve "
            "7-day volatility-risk predictions over market data alone?")

# ---- headline comparison ----------------------------------------------------
rows = [{"Model": MODEL_NAMES.get(e["model"], e["model"]),
         "Feature set": FEATURE_SET_NAMES.get(e["feature_set"], e["feature_set"]),
         "Assets": ", ".join(a.upper() for a in e["assets"]),
         **{f"{k.upper().replace('_', '-')} (test)": e["test"][k]
            for k in ("roc_auc", "f1", "precision", "recall")},
         "ROC-AUC (CV)": e["cv"]["roc_auc"]} for e in metrics["models"]]
table = pd.DataFrame(rows)

METRIC_LABELS = {"ROC-AUC": "ROC-AUC", "F1": "F1", "RECALL": "Recall", "PRECISION": "Precision"}
metric = st.radio("Metric", list(METRIC_LABELS), horizontal=True, format_func=METRIC_LABELS.get)
col = f"{metric} (test)"
fig = px.bar(table, x="Model", y=col, color="Feature set", barmode="group", text_auto=".2f",
             category_orders={"Model": [MODEL_NAMES[k] for k in MODEL_NAMES
                                       if k in {e["model"] for e in metrics["models"]}]},
             title=f"{METRIC_LABELS[metric]} on the 2025 test set",
             color_discrete_map={"Market only": "#a1a1aa", "Market + on-chain": "#ea580c"})
fig.update_layout(height=400, yaxis_range=[0, 1], margin=dict(t=50, b=10),
                  legend=dict(orientation="h", y=-0.15))
st.plotly_chart(fig, width="stretch", theme=None)

st.caption("The market + on-chain models cover BTC, ETH and XRP only; free on-chain data "
           "doesn't exist for SOL. Compare the two feature sets on the same assets "
           "before drawing conclusions.")

st.dataframe(table.sort_values(["Model", "Feature set"]), hide_index=True, width="stretch")
st.download_button("Download model scores (CSV)", table.to_csv(index=False),
                   file_name="cryptolens_model_scores.csv", mime="text/csv")

final = metrics["final_model"]
st.success(f"**Final model:** {MODEL_NAMES.get(final['model'], final['model'])}, "
           f"{FEATURE_SET_NAMES.get(final['feature_set'], final['feature_set'])}")

# ---- threshold trade-off ----------------------------------------------------
st.divider()
st.subheader("Explore the trade-off")
st.caption("A model outputs a probability; the threshold decides when that counts as a "
           "\"high volatility\" warning. Lower it to catch more volatile weeks (higher "
           "recall) at the cost of more false alarms (lower precision). All numbers below "
           "are on the 2025 test set.")

if preds is None:
    loaders.missing_notice("predictions.csv", "Diego")
    st.stop()


def roc_curve(y, p):
    """False/true positive rates at every distinct threshold (no sklearn needed)."""
    order = np.argsort(-p)
    y, p = y[order], p[order]
    keep = np.r_[np.flatnonzero(np.diff(p)), len(p) - 1]
    tps, fps = np.cumsum(y)[keep], np.cumsum(1 - y)[keep]
    return np.r_[0, fps / max(fps[-1], 1)], np.r_[0, tps / max(tps[-1], 1)]


test = preds[(preds["split"] == "test") & preds["actual"].notna()]
models_available = [m for m in MODEL_NAMES if m in set(test["model"])]

c1, c2, c3 = st.columns([1, 1, 2])
model = c1.selectbox("Model", models_available, format_func=MODEL_NAMES.get, key="cmp_model",
                     index=models_available.index(final["model"])
                     if final["model"] in models_available else 0)
sets = sorted(test.loc[test["model"] == model, "feature_set"].unique())
feature_set = c2.selectbox("Feature set", sets, format_func=FEATURE_SET_NAMES.get, key="cmp_fs",
                           index=sets.index(final["feature_set"])
                           if final["feature_set"] in sets else 0)
# Each model has its own tuned threshold; the slider starts there and resets when the model changes
default_t = min(max(loaders.threshold_for(model, feature_set), 0.05), 0.95)
t = c3.slider("Decision threshold", 0.05, 0.95, default_t, 0.005, format="%.3f",
              key=f"cmp_t_{model}_{feature_set}",
              help=f"This model's tuned threshold is {default_t:.3f}.")

sel = test[(test["model"] == model) & (test["feature_set"] == feature_set)]
y = sel["actual"].astype(int).to_numpy()
p = sel["prob_high_vol"].to_numpy()
yhat = (p >= t).astype(int)

tp = int(((yhat == 1) & (y == 1)).sum()); fp = int(((yhat == 1) & (y == 0)).sum())
fn = int(((yhat == 0) & (y == 1)).sum()); tn = int(((yhat == 0) & (y == 0)).sum())
precision = tp / (tp + fp) if tp + fp else 0.0
recall = tp / (tp + fn) if tp + fn else 0.0
f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
accuracy = (tp + tn) / len(y) if len(y) else 0.0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Recall", f"{recall:.0%}", help="Share of truly volatile weeks the model flagged")
m2.metric("Precision", f"{precision:.0%}", help="Share of warnings that turned out to be right")
m3.metric("F1", f"{f1:.2f}")
m4.metric("Warnings issued", f"{yhat.mean():.0%} of days")

if model == "baseline":
    st.caption("The naive baseline only outputs 0 or 1, so the threshold has no effect on it.")

left, right = st.columns(2)
with left:
    cm = np.array([[tn, fp], [fn, tp]])
    labels = [["Correct: normal", "False alarm"], ["Missed", "Correct: volatile"]]
    text = [[f"{labels[i][j]}<br><b>{cm[i, j]:,}</b>" for j in range(2)] for i in range(2)]
    # Color by kind, not count: correct cells stay quiet, errors get the orange tint
    heat = go.Figure(go.Heatmap(
        z=[[0, 1], [1, 0]], x=["Predicted normal", "Predicted high"],
        y=["Actually normal", "Actually high"], zmin=0, zmax=1,
        text=text, texttemplate="%{text}", textfont=dict(size=14, color="#18181b"),
        colorscale=[[0, "#e4e4e7"], [1, "rgba(234,88,12,0.30)"]], showscale=False,
        hoverinfo="skip", xgap=3, ygap=3))
    heat.update_layout(title=f"Confusion matrix at threshold {t:.2f}", height=380,
                       margin=dict(t=50, b=10), xaxis=dict(showgrid=False),
                       yaxis=dict(autorange="reversed", showgrid=False))
    st.plotly_chart(heat, width="stretch", theme=None)

with right:
    roc = go.Figure()
    roc.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Random guessing",
                             line=dict(dash="dot", color="#a1a1aa", width=1)))
    for m in models_available:
        g = test[(test["model"] == m) & (test["feature_set"] == feature_set)]
        if g.empty:
            continue
        fpr, tpr = roc_curve(g["actual"].astype(int).to_numpy(), g["prob_high_vol"].to_numpy())
        auc = float(np.trapezoid(tpr, fpr)) if hasattr(np, "trapezoid") else float(np.trapz(tpr, fpr))
        chosen = m == model
        roc.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines", name=f"{MODEL_NAMES[m]} ({auc:.2f})",
                                 line=dict(width=2.5 if chosen else 1.2,
                                           color="#ea580c" if chosen else "#a1a1aa")))
    fpr_t = fp / (fp + tn) if fp + tn else 0.0
    roc.add_trace(go.Scatter(x=[fpr_t], y=[recall], mode="markers", name=f"Threshold {t:.2f}",
                             marker=dict(size=12, color="#ea580c", line=dict(width=2, color="#18181b"))))
    roc.update_layout(title=f"ROC curves · {FEATURE_SET_NAMES.get(feature_set, feature_set)}",
                      height=380, margin=dict(t=50, b=10),
                      xaxis=dict(title="False alarm rate", range=[0, 1], tickformat=".0%"),
                      yaxis=dict(title="Recall (volatile weeks caught)", range=[0, 1.02], tickformat=".0%"),
                      legend=dict(font=dict(size=10), x=0.42, y=0.05, bgcolor="rgba(244,244,245,0.9)"))
    st.plotly_chart(roc, width="stretch", theme=None)

st.caption("The dot on the ROC curve is where the chosen threshold puts this model. "
           "Area under the curve (in the legend) measures ranking quality regardless of threshold.")
