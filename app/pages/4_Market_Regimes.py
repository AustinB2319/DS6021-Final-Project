"""
K-means regimes and the PCA view behind them. Works with any number of regimes
and any regime names, and with assets that have no regimes (e.g. SOL has no
free on-chain data).
"""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components import loaders, theme
from components.sidebar import setup
from config import ASSET_NAMES

asset = setup("Market Regimes", icon="🧭")

regimes, profiles, pca, master = (loaders.regimes(), loaders.regime_profiles(),
                                  loaders.pca_variance(), loaders.master())
if regimes is None:
    loaders.missing_notice("regimes.csv", "Shawn")
    st.stop()

palette = loaders.regime_palette(regimes)                    # {name: color}, low -> high
labels = {n: loaders.regime_label(n) for n in palette}
covered = sorted(regimes["asset"].unique())
st.caption("Regimes come from K-means clustering on PCA components. The scaler, PCA and "
           "K-means are fit on 2021–2024 only and then applied to 2025, so 2025 regimes "
           "use nothing from the test period. Assets covered: "
           + ", ".join(a.upper() for a in covered) + ".")
st.caption("We also tested the regimes as extra inputs to the risk model. They didn't improve "
           "it, because they're built from the same on-chain data the model already uses. So "
           "treat this page as a description of the market, not a driver of the forecast.")

r = regimes[regimes["asset"] == asset].sort_values("date")
if r.empty:
    st.info(f"No regimes for {ASSET_NAMES[asset]}. The regimes are built from on-chain "
            "activity, and free on-chain data doesn't exist for this asset. Pick "
            + " / ".join(a.upper() for a in covered) + " in the sidebar to see them.")
else:
    current = r.iloc[-1]["regime_name"]
    st.metric(f"{ASSET_NAMES[asset]}: regime on {r.iloc[-1]['date']:%b %d, %Y}", labels[current])

    # ---- price colored by regime
    if master is not None:
        df = r.merge(master[["date", "asset", "close"]], on=["date", "asset"])
        fig = go.Figure(go.Scatter(x=df["date"], y=df["close"], mode="lines", showlegend=False,
                                   line=dict(width=1, color="rgba(63,63,70,0.35)"),
                                   hoverinfo="skip"))
        for name, color in palette.items():
            part = df[df["regime_name"] == name]
            fig.add_trace(go.Scatter(x=part["date"], y=part["close"], mode="markers",
                                     name=labels[name], marker=dict(size=4, color=color)))
        fig.update_yaxes(type="log", **theme.log_ticks(df["close"]))
        fig.update_layout(title="Price colored by regime", height=380,
                          margin=dict(t=50, b=10), legend=dict(orientation="h"))
        st.plotly_chart(fig, width="stretch", theme=None)

left, right = st.columns(2)
with left:
    shown = r if not r.empty else regimes
    fig = px.scatter(shown.assign(Regime=shown["regime_name"].map(labels)), x="pc1", y="pc2",
                     color="Regime", opacity=0.55,
                     title="Asset-days in PCA space" + ("" if not r.empty else " (all assets)"),
                     color_discrete_map={labels[n]: c for n, c in palette.items()},
                     category_orders={"Regime": [labels[n] for n in palette]},
                     labels={"pc1": "PC1", "pc2": "PC2"})
    fig.update_traces(marker_size=4)
    fig.update_layout(height=380, margin=dict(t=50, b=10))
    st.plotly_chart(fig, width="stretch", theme=None)
with right:
    if pca is not None:
        fig = px.bar(pca, x="component", y="explained_variance", text_auto=".0%",
                     title="Variance explained by each component (training data)",
                     labels={"component": "", "explained_variance": "Share of variance"})
        fig.update_traces(marker_color="#a1a1aa")
        fig.add_scatter(x=pca["component"], y=pca["cumulative_variance"], name="Cumulative",
                        mode="lines+markers", line=dict(color="#ea580c"))
        fig.update_layout(height=380, yaxis_tickformat=".0%", margin=dict(t=50, b=10),
                          showlegend=False)
        st.plotly_chart(fig, width="stretch", theme=None)

if profiles is not None:
    st.subheader("What each regime looks like")
    st.caption("Average of each clustering input within the regime (training period, all "
               "covered assets).")
    shown = profiles.drop(columns="regime_id").copy()
    shown["regime_name"] = shown["regime_name"].map(loaders.regime_label)
    st.dataframe(shown, hide_index=True, width="stretch")

if not r.empty:
    counts = r["regime_name"].value_counts(normalize=True)
    st.caption(f"{ASSET_NAMES[asset]} spent " + ", ".join(
        f"{counts.get(n, 0):.0%} of days in {labels[n].lower()}" for n in palette)
        + f" ({r['date'].min():%Y}–{r['date'].max():%Y}).")
