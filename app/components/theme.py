"""
CryptoLens look: black and graphite surfaces, gray text, one orange accent.
Orange is reserved for what matters (high risk, stressed regime, events,
the selected model) so it always means "look here".
"""

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

ORANGE = "#ff7a1a"
ORANGE_SOFT = "rgba(255,122,26,0.14)"
INK = "#e7e7e9"
GRAY = "#9a9ca3"
GRAY_DARK = "#5c5f66"
LINE = "#2a2c31"
SURFACE = "#17181b"

# Charts sit on light cards for readability (and projectors); the page stays dark.
# Chart colors are tuned for the light card: dark text, light grids, a deeper orange.
CHART_BG = "#f4f4f5"
CHART_INK = "#18181b"        # titles, emphasis
CHART_TEXT = "#52525b"       # axis labels, legend
CHART_GRID = "#e2e2e6"
CHART_AXIS = "#c4c4ca"
CHART_ORANGE = "#ea580c"     # orange with enough contrast on the light card
CHART_ORANGE_SOFT = "rgba(234,88,12,0.10)"
CHART_GRAY = "#a1a1aa"       # secondary series
CHART_GRAY_DARK = "#71717a"  # reference lines, muted marks
CHART_LINE = "#3f3f46"       # neutral main line (e.g. price)

pio.templates["cryptolens"] = go.layout.Template(layout=dict(
    paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG,
    font=dict(family="Inter, sans-serif", color=CHART_TEXT, size=12),
    title=dict(font=dict(color=CHART_INK, size=15)),
    colorway=[CHART_ORANGE, CHART_LINE, CHART_GRAY, CHART_GRAY_DARK],
    xaxis=dict(gridcolor=CHART_GRID, linecolor=CHART_AXIS, zerolinecolor=CHART_AXIS),
    yaxis=dict(gridcolor=CHART_GRID, linecolor=CHART_AXIS, zerolinecolor=CHART_AXIS),
    hoverlabel=dict(bgcolor="#ffffff", bordercolor=CHART_AXIS, font=dict(color=CHART_INK)),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=CHART_TEXT)),
    margin=dict(l=16, r=16),
))
pio.templates.default = "plotly_white+cryptolens"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;800&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, [class*="css"], .stMarkdown, p, label {{ font-family: 'Inter', sans-serif; }}
h1, h2, h3 {{ font-family: 'Inter', sans-serif; font-weight: 800 !important; letter-spacing: -0.02em; }}
h1 {{ font-size: 2.1rem !important; }}
[data-testid="stSidebar"] {{ background: #0f1012; border-right: 1px solid {LINE}; }}
[data-testid="stMetricValue"] {{ font-family: 'JetBrains Mono', monospace; font-weight: 700; color: {INK}; }}
[data-testid="stMetricLabel"] p {{ color: {GRAY}; text-transform: uppercase; font-size: 0.72rem; letter-spacing: 0.08em; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ border-color: {LINE} !important; border-radius: 10px; }}
.cl-eyebrow {{ color: {ORANGE}; font: 600 0.72rem 'JetBrains Mono', monospace; letter-spacing: 0.16em; text-transform: uppercase; }}
.cl-card {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px; padding: 22px 24px; }}
.cl-card.high {{ border-color: {ORANGE}; background: linear-gradient(180deg, {ORANGE_SOFT}, {SURFACE} 70%); }}
.cl-big {{ font: 800 2.6rem 'Inter', sans-serif; color: {INK}; letter-spacing: -0.03em; line-height: 1.1; margin: 6px 0 2px; }}
.cl-big.high {{ color: {ORANGE}; }}
.cl-sub {{ color: {GRAY}; font-size: 0.9rem; }}
.cl-bar {{ height: 8px; background: {LINE}; border-radius: 4px; margin: 16px 0 6px; overflow: hidden; }}
.cl-bar > div {{ height: 100%; background: {ORANGE}; }}
.cl-mono {{ font-family: 'JetBrains Mono', monospace; color: {INK}; }}
code {{ color: #d4d4d8 !important; background: #222428 !important; }}
.cl-divider {{ border-top: 1px solid {LINE}; margin: 18px 0 14px; }}
.cl-quiet {{ color: {GRAY}; }}
.cl-small {{ font-size: 0.78rem; margin-top: 10px; }}
.cl-outcome {{ font: 700 1.35rem 'Inter', sans-serif; color: {INK}; margin: 4px 0 2px; }}
.cl-pill {{ display: inline-block; margin-top: 10px; padding: 4px 10px; border-radius: 999px; font-size: 0.82rem;
            border: 1px solid {LINE}; color: {GRAY}; }}
.cl-pill.good {{ border-color: #3a3c42; color: {INK}; background: #1f2024; }}
.cl-pill.bad {{ border-color: rgba(255,122,26,0.5); color: #ffb27a; background: {ORANGE_SOFT}; }}
.cl-hero {{ background: linear-gradient(135deg, {ORANGE_SOFT}, {SURFACE} 60%); border: 1px solid {LINE};
            border-left: 4px solid {ORANGE}; border-radius: 12px; padding: 22px 26px; margin: 4px 0 18px; }}
.cl-hero-head {{ font: 800 1.55rem 'Inter', sans-serif; color: {INK}; letter-spacing: -0.02em; line-height: 1.25; margin: 6px 0 8px; }}
.cl-hero-head em {{ color: {ORANGE}; font-style: normal; }}
.cl-stats {{ display: flex; gap: 12px; flex-wrap: wrap; margin-top: 14px; }}
.cl-stat {{ flex: 1 1 140px; background: #0f1012; border: 1px solid {LINE}; border-radius: 10px; padding: 12px 14px; }}
.cl-stat .k {{ color: {GRAY}; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.08em; }}
.cl-stat .v {{ font: 700 1.35rem 'JetBrains Mono', monospace; color: {INK}; margin-top: 4px; }}
.cl-stat .v.accent {{ color: {ORANGE}; }}
.cl-demo {{ background: {ORANGE_SOFT}; border: 1px solid rgba(255,122,26,0.35); border-left: 4px solid {ORANGE};
            border-radius: 8px; padding: 10px 14px; color: #ffb27a; font-size: 0.88rem; margin-bottom: 8px; }}
.cl-demo b {{ color: {ORANGE}; }}
[data-testid="stSidebarHeader"] img[data-testid="stLogo"] {{ height: 3.4rem; max-width: 100%; }}
[data-testid="stSidebarHeader"] {{ padding-top: 1.4rem; margin-bottom: 0.4rem; }}
[data-testid="stPlotlyChart"] {{ background: {CHART_BG}; border-radius: 12px; overflow: hidden; padding: 6px 4px 2px; }}
/* DataFacts: a nutrition label, inverted for dark mode */
.df-label {{ border: 2px solid {INK}; border-radius: 4px; padding: 14px 18px 10px; background: #0b0b0c; }}
.df-title {{ font: 800 2rem 'Inter', sans-serif; color: {INK}; letter-spacing: -0.02em; line-height: 1; }}
.df-sub {{ color: {GRAY}; font-size: 0.82rem; margin: 4px 0 8px; }}
.df-rule-xl {{ border-top: 10px solid {INK}; margin: 6px 0; }}
.df-rule-md {{ border-top: 4px solid {INK}; margin: 6px 0; }}
.df-row {{ display: flex; justify-content: space-between; border-top: 1px solid {GRAY_DARK}; padding: 6px 0; font-size: 0.92rem; color: {INK}; }}
.df-row b {{ font-weight: 800; }}
.df-row span.v {{ font-family: 'JetBrains Mono', monospace; }}
.df-warn {{ border-top: 1px solid {GRAY_DARK}; padding: 6px 0; font-size: 0.86rem; color: {ORANGE}; }}
.df-foot {{ color: {GRAY}; font-size: 0.75rem; padding-top: 6px; border-top: 4px solid {INK}; margin-top: 6px; }}
</style>
"""


def log_ticks(values):
    """Tick positions and labels (1-2-5 steps) for a log-scale price axis."""
    import math
    lo, hi = float(min(values)), float(max(values))
    vals = [m * 10 ** k for k in range(math.floor(math.log10(lo)) - 1, math.ceil(math.log10(hi)) + 1)
            for m in (1, 2, 5) if lo / 1.1 <= m * 10 ** k <= hi * 1.1]
    text = [f"${v:,.0f}" if v >= 10 else f"${v:g}" for v in vals]
    return dict(tickmode="array", tickvals=vals, ticktext=text)


def apply():
    st.html(CSS)
