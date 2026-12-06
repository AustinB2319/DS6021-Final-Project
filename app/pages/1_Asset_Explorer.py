"""Price and volatility history for any date range."""

import plotly.graph_objects as go
import streamlit as st

from components import loaders, theme
from components.sidebar import setup
from config import ASSET_NAMES

asset = setup("Asset Explorer", icon="📈")

master, feats = loaders.master(), loaders.features()
if master is None:
    loaders.missing_notice("master.csv", "Imaan")
    st.stop()

m = master[(master["asset"] == asset) & (master["date"] >= "2021-01-01")].sort_values("date")

start, end = st.slider("Date range", min_value=m["date"].min().date(),
                       max_value=m["date"].max().date(),
                       value=(m["date"].min().date(), m["date"].max().date()))
m = m[(m["date"].dt.date >= start) & (m["date"].dt.date <= end)]

# ---- price
fig = go.Figure(go.Scatter(x=m["date"], y=m["close"], mode="lines", name="Close",
                           line=dict(width=1.5, color="#3f3f46")))
log_scale = st.toggle("Log scale", value=True)
if log_scale and len(m):
    fig.update_yaxes(type="log", **theme.log_ticks(m["close"]))
fig.update_layout(title=f"{ASSET_NAMES[asset]} daily close (USDT)", height=420,
                  margin=dict(t=50, b=10), hovermode="x unified", legend=dict(orientation="h"))
st.plotly_chart(fig, width="stretch", theme=None)

# ---- volatility
if feats is not None:
    f = feats[(feats["asset"] == asset) & (feats["date"].dt.date >= start)
              & (feats["date"].dt.date <= end)].sort_values("date")
    vol = go.Figure()
    vol.add_trace(go.Scatter(x=f["date"], y=f["mkt_vol_30d"], name="30-day", line=dict(width=1.8, color="#ea580c")))
    if st.toggle("Show 7-day volatility", value=False):
        vol.add_trace(go.Scatter(x=f["date"], y=f["mkt_vol_7d"], name="7-day",
                                 line=dict(width=1, color="#a1a1aa")))
    vol.update_layout(title="Realized volatility (annualized)", height=300, yaxis_tickformat=".0%",
                      margin=dict(t=50, b=10), hovermode="x unified", legend=dict(orientation="h"))
    st.plotly_chart(vol, width="stretch", theme=None)
else:
    loaders.missing_notice("features.csv", "Aeden")

# ---- download the data behind these charts
out = m[["date", "asset", "open", "high", "low", "close", "volume"]].copy()
if feats is not None:
    out = out.merge(f[["date", "mkt_vol_7d", "mkt_vol_30d"]], on="date", how="left")
out["date"] = out["date"].dt.strftime("%Y-%m-%d")
st.download_button("Download this data (CSV)", out.to_csv(index=False),
                   file_name=f"cryptolens_{asset}_{start}_{end}.csv", mime="text/csv")
