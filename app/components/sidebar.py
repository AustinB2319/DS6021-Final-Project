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
    current = st.session_state.get("asset", assets[0])
    if current not in assets:
        current = assets[0]
    st.session_state["asset"] = st.sidebar.selectbox(
        "Asset", assets, index=assets.index(current), format_func=ASSET_NAMES.get)

    st.sidebar.divider()
    st.sidebar.caption("CryptoLens · DS 6021 Final Project")
    st.sidebar.caption("Educational project, not financial advice.")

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
