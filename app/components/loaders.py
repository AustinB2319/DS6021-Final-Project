"""Cached readers for every file in DATA_CONTRACT.md. Pages never read files directly."""

import json

import pandas as pd
import streamlit as st

from config import REGIME_COLORS, REGIME_RAMP, resolve


@st.cache_data
def _read_csv(path, mtime):            # mtime in the key: a replaced file is re-read
    df = pd.read_csv(path)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    return df


def _csv(rel):
    path, _ = resolve(rel)
    return _read_csv(path, path.stat().st_mtime) if path else None


def master():
    return _csv("data/processed/master.csv")

def features():
    return _csv("data/processed/features.csv")

def regimes():
    return _csv("data/processed/regimes.csv")

def regime_profiles():
    return _csv("data/processed/regime_profiles.csv")

def pca_variance():
    return _csv("data/processed/pca_explained_variance.csv")

def predictions():
    return _csv("data/processed/predictions.csv")

def events():
    return _csv("data/external/events.csv")


@st.cache_data
def _read_json(path, mtime):
    return json.loads(path.read_text())


def metrics():
    path, _ = resolve("models/metrics.json")
    return _read_json(path, path.stat().st_mtime) if path else None


def regime_label(name):
    """Display form of a regime name: "calm" -> "Calm", "lower_onchain" -> "Lower onchain"."""
    name = str(name).replace("_", " ")
    return name[:1].upper() + name[1:]


def regime_palette(regimes_df):
    """{regime_name: color}, ordered by regime_id. Known names keep their colors;
    otherwise lowest regimes are gray and the highest is orange."""
    order = (regimes_df[["regime_id", "regime_name"]].drop_duplicates("regime_id")
             .sort_values("regime_id")["regime_name"].tolist())
    if all(str(n).lower() in REGIME_COLORS for n in order):
        return {n: REGIME_COLORS[str(n).lower()] for n in order}
    ramp = REGIME_RAMP[: max(len(order) - 1, 0)]
    return {n: (ramp[i] if i < len(order) - 1 else "#ff7a1a") for i, n in enumerate(order)}


def model_entry(model, feature_set):
    m = metrics()
    if m is None:
        return None
    return next((e for e in m["models"]
                 if e["model"] == model and e["feature_set"] == feature_set), None)


def missing_notice(name, owner):
    st.info(f"`{name}` isn't available yet. It's {owner}'s handoff; this section "
            "fills in automatically once the file lands.")
