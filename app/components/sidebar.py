"""Shared page setup: page config, mock-data banner and the asset selector."""

import streamlit as st

from components import theme
from config import ASSET_NAMES, ASSETS, CONTRACT_FILES, LOGO_ICON, LOGO_WORDMARK, simulated_sections


def setup(title, icon="🔍", header=True):
    """Call first on every page. Returns the selected asset code.
    header=False skips the page title (the Home page shows the full logo instead)."""
    favicon = str(LOGO_ICON) if LOGO_ICON.exists() else icon
    st.set_page_config(page_title=f"{title} · CryptoLens", page_icon=favicon, layout="wide")
    theme.apply()
    if LOGO_WORDMARK.exists():
        st.logo(str(LOGO_WORDMARK), icon_image=str(LOGO_ICON), size="large")

    # Remember the asset across pages (widget state alone resets when you switch pages).
    # Only offer assets the data covers.
    from components.loaders import available_assets
    assets = available_assets()
    if st.session_state.get("asset") not in assets:
        st.session_state["asset"] = assets[0]
    # Seed the widget from the remembered asset (Streamlit clears widget state on page change),
    # and save the new pick in a callback, which runs before the page re-renders.
    st.session_state["asset_pick"] = st.session_state["asset"]
    st.sidebar.selectbox("Asset", assets, key="asset_pick", format_func=ASSET_NAMES.get,
                         on_change=lambda: st.session_state.update(asset=st.session_state["asset_pick"]))

    st.sidebar.divider()
    st.sidebar.caption("CryptoLens · DS 6021 Final Project")
    st.sidebar.html(
        '<div style="border:1px solid #2a2c31; border-left:3px solid #ff7a1a; border-radius:8px; '
        'padding:10px 12px; background:#17181b; font-size:0.8rem; line-height:1.45; color:#9a9ca3;">'
        '<div style="color:#ff7a1a; font-weight:700; letter-spacing:0.12em; font-size:0.72rem; '
        'margin-bottom:4px;">DISCLAIMER</div>'
        "This site does not encourage you to buy any cryptocurrency, or to invest at all. "
        "It reflects the work and opinions of a UVA MSDS Machine Learning I student group, "
        "not a financial advisor. Before investing in cryptocurrency, talk to a financial "
        "advisor and do your own research.</div>")

    simulated = simulated_sections()
    if simulated and len(simulated) == len(set(CONTRACT_FILES.values())):
        st.html('<div class="cl-demo"><b>Demo mode</b> · every number here is simulated mock '
                "data, not real results. Sections switch to real data as the team's files "
                "land in the repo.</div>")
    elif simulated:
        st.html('<div class="cl-demo"><b>Partly simulated</b> · still using mock data for: '
                f"{', '.join(simulated)}. Everything else is real.</div>")

    if header:
        st.html('<div class="cl-eyebrow">CryptoLens</div>')
        st.title(title)
    return st.session_state["asset"]
