"""
App-wide settings. Each data file is resolved on its own: the app uses a
teammate's real file as soon as it exists in the repo and falls back to the
simulated one in mock/ until then. CRYPTOLENS_MOCK overrides this:

    (unset)            -> real file if it exists, else mock   (default)
    CRYPTOLENS_MOCK=1  -> always mock
    CRYPTOLENS_MOCK=0  -> always real (missing files show as "not available yet")
"""

import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MOCK_ROOT = REPO / "mock"
DATA_MODE = {"1": "mock", "0": "real"}.get(os.getenv("CRYPTOLENS_MOCK", ""), "auto")

# Every file the app reads, relative to the repo root, with a label for the banner
CONTRACT_FILES = {
    "data/processed/master.csv": "price data",
    "data/processed/features.csv": "features",
    "data/external/events.csv": "events",
    "data/processed/regimes.csv": "regimes",
    "data/processed/regime_profiles.csv": "regimes",
    "data/processed/pca_explained_variance.csv": "regimes",
    "data/processed/predictions.csv": "predictions",
    "models/metrics.json": "model scores",
}


# Real files may use the pipeline's own names; these count as the contract file
ALIASES = {
    "data/processed/master.csv": ["data/processed/cryptolens_master_clean.csv"],
    "data/processed/features.csv": ["data/processed/cryptolens_features.csv"],
}


def resolve(rel):
    """Return (path, source) for a contract file; source is "real", "mock" or None."""
    if DATA_MODE != "mock":
        for candidate in [rel, *ALIASES.get(rel, [])]:
            if (REPO / candidate).exists():
                return REPO / candidate, "real"
    mock = MOCK_ROOT / rel
    if DATA_MODE != "real" and mock.exists():
        # Mock events are labeled "[MOCK]"; never draw them on real price charts
        if rel == "data/external/events.csv" and resolve("data/processed/master.csv")[1] == "real":
            return None, None
        return mock, "mock"
    return None, None


def simulated_sections():
    """Labels of the sections still running on mock data (deduplicated, in order)."""
    labels = [label for rel, label in CONTRACT_FILES.items() if resolve(rel)[1] == "mock"]
    return list(dict.fromkeys(labels))

ASSET_DIR = Path(__file__).resolve().parent / "assets"
LOGO_FULL = ASSET_DIR / "logo_full.png"
LOGO_WORDMARK = ASSET_DIR / "logo_wordmark.png"
LOGO_ICON = ASSET_DIR / "logo_icon.png"

ASSETS = ["btc", "eth", "xrp", "sol"]
ASSET_NAMES = {"btc": "Bitcoin (BTC)", "eth": "Ethereum (ETH)",
               "xrp": "XRP", "sol": "Solana (SOL)"}
ONCHAIN_ASSETS = ["btc", "eth", "xrp"]          # Coin Metrics Community has no SOL

REGIME_COLORS = {"calm": "#a1a1aa", "normal": "#52525b", "stressed": "#ea580c"}
# For any other regime names: grays from lowest regime_id up, orange for the highest
REGIME_RAMP = ["#a1a1aa", "#52525b", "#71717a", "#3f3f46", "#d4d4d8"]
FEATURE_SET_NAMES = {"market": "Market only", "market_onchain": "Market + on-chain"}
MODEL_NAMES = {"baseline": "Naive baseline", "logistic": "Logistic regression",
               "knn": "KNN", "tree": "Classification tree", "ensemble": "Tree ensemble",
               "har": "HAR time series"}
