"""
regimes.py: leakage-safe on-chain activity regimes (PCA + K-means)

Script version of Shawn's analysis in src/unsupervised/CryptoLens_Project.ipynb
("Leakage-Safe Unsupervised Features for Predictive Modeling"). It reproduces his
method step for step and writes the outputs in the format DATA_CONTRACT.md
(section 6) specifies, so the app and the models can read them.

Method (unchanged from the notebook):
  1. Daily on-chain metrics for BTC, ETH, XRP from the Coin Metrics Community API
     (SOL has no free on-chain data).
  2. Features per asset: 7-day % change and 30-day rolling z-score of transaction
     count, active addresses and total fees; the on-chain activity score is the
     mean of the three z-scores (used only to name the regimes, not to cluster).
  3. Chronological split: 2021-2024 = train, 2025 = test.
  4. StandardScaler, PCA (enough components for >= 80% of variance) and K-means
     (k = 2..6, best silhouette) are all FIT ON TRAIN ONLY, then applied to 2025.
  5. Regimes are named by their average activity score on the training data.

Run from the repo root (needs internet the first time):
    python src/unsupervised/regimes.py
Re-run without downloading, using the saved raw file:
    python src/unsupervised/regimes.py --offline
Use a CSV you already have (e.g. the notebook's export):
    python src/unsupervised/regimes.py --input cryptolens_onchain_btc_eth_xrp_2021_2025.csv

Outputs
    data/raw/coinmetrics/coinmetrics_raw.csv          raw API pull
    data/processed/regimes.csv                         regime per asset-day (contract)
    data/processed/pca_explained_variance.csv          variance by component (contract)
    data/processed/regime_profiles.csv                 regime averages (contract)
    data/processed/regime_cluster_selection.csv        k vs. inertia / silhouette
    data/processed/pca_loadings.csv                    feature loadings per component
    models/regimes_pipeline.joblib                     fitted scaler + PCA + K-means

Original analysis: Shawn. Script port: Austin.
# [AI-GENERATED] Tool: Claude | Log: ai/logs/austin.md (2026-12-01) | Reviewed by: Austin
# Validation: results checked against the numbers recorded in Shawn's notebook
#             (printed at the end of every run)
"""

import argparse
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import requests
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

REPO = Path(__file__).resolve().parents[2]
RAW = REPO / "data" / "raw" / "coinmetrics" / "coinmetrics_raw.csv"
PROCESSED = REPO / "data" / "processed"
MODELS = REPO / "models"

API = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
ASSETS = ["btc", "eth", "xrp"]
METRICS = ["TxCnt", "AdrActCnt", "FeeTotNtv", "SplyCur"]
START, END = "2021-01-01", "2025-12-31"
TEST_START = pd.Timestamp("2025-01-01")
SEED = 42

FEATURES = [
    "TxCnt_7d_pct_change",
    "AdrActCnt_7d_pct_change",
    "FeeTotNtv_7d_pct_change",
    "TxCnt_30d_z",
    "AdrActCnt_30d_z",
    "FeeTotNtv_30d_z",
]

# Results recorded in Shawn's notebook (leakage-safe section), used to confirm the port
NOTEBOOK = {
    "rows": 5391, "train_rows": 4296, "test_rows": 1095,
    "pc1_variance": 0.376210, "n_components": 4, "best_k": 2,
    "train_lower": 2816, "train_elevated": 1480,
    "test_lower": 760, "test_elevated": 335,
}


# --------------------------------------------------------------------------- data
def download():
    """Pull daily metrics from the Coin Metrics Community API (free, no key)."""
    params = {"assets": ",".join(ASSETS), "metrics": ",".join(METRICS), "frequency": "1d",
              "start_time": START, "end_time": END, "page_size": 10000}
    rows, url = [], API
    while url:
        for attempt in range(3):
            try:
                r = requests.get(url, params=params, timeout=60)
                r.raise_for_status()
                break
            except requests.RequestException as err:
                if attempt == 2:
                    sys.exit(f"Could not reach Coin Metrics ({err}). Check your internet "
                             "connection, or use --offline / --input with a saved CSV.")
                time.sleep(2 * (attempt + 1))
        body = r.json()
        rows.extend(body.get("data", []))
        url, params = body.get("next_page_url"), None    # next page URL carries the params
    if not rows:
        sys.exit("Coin Metrics returned no data.")
    raw = pd.DataFrame(rows)
    RAW.parent.mkdir(parents=True, exist_ok=True)
    raw.to_csv(RAW, index=False)
    print(f"Downloaded {len(raw):,} rows -> {RAW.relative_to(REPO)}")
    return raw


def clean(raw):
    """Same cleaning as the notebook: keep needed columns, parse types, sort."""
    df = raw[["asset", "time"] + METRICS].copy()
    df["asset"] = df["asset"].str.lower()
    df["date"] = pd.to_datetime(df["time"], utc=True).dt.tz_localize(None).dt.normalize()
    for col in METRICS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = (df[df["asset"].isin(ASSETS) & df["date"].between(START, END)]
          .drop(columns="time").sort_values(["asset", "date"]).reset_index(drop=True))
    dupes = df.duplicated(["asset", "date"]).sum()
    if dupes:
        sys.exit(f"{dupes} duplicate asset/date rows in the raw data.")
    return df


def add_features(df):
    """Same features as the notebook (7-day % change, 30-day rolling z-score)."""
    g = df.groupby("asset")

    def rolling_z(s, window=30):
        return (s - s.rolling(window).mean()) / s.rolling(window).std()

    for col in ("TxCnt", "AdrActCnt", "FeeTotNtv"):
        df[f"{col}_7d_pct_change"] = g[col].pct_change(periods=7)
        df[f"{col}_30d_z"] = g[col].transform(rolling_z)
    df["OnChain_Activity_Score"] = df[["TxCnt_30d_z", "AdrActCnt_30d_z", "FeeTotNtv_30d_z"]].mean(axis=1)
    return df[["asset", "date", "OnChain_Activity_Score"] + FEATURES].dropna().reset_index(drop=True)


# --------------------------------------------------------------------------- model
def regime_names(k):
    """Names ordered from lowest to highest training-period activity."""
    if k == 2:
        return ["Lower on-chain activity", "Elevated on-chain activity"]
    if k == 3:
        return ["Lower on-chain activity", "Moderate on-chain activity", "Elevated on-chain activity"]
    return [f"Activity level {i + 1} of {k}" for i in range(k)]


def fit_regimes(df):
    train = df[df["date"] < TEST_START].copy()
    test = df[df["date"] >= TEST_START].copy()

    scaler = StandardScaler().fit(train[FEATURES])
    X_train, X_test = scaler.transform(train[FEATURES]), scaler.transform(test[FEATURES])

    pca_full = PCA().fit(X_train)
    variance = pd.DataFrame({
        "component": [f"PC{i + 1}" for i in range(len(FEATURES))],
        "explained_variance": pca_full.explained_variance_ratio_,
        "cumulative_variance": pca_full.explained_variance_ratio_.cumsum(),
    })
    n_comp = int(np.argmax(variance["cumulative_variance"].to_numpy() >= 0.80) + 1)

    pca = PCA(n_components=n_comp).fit(X_train)
    P_train, P_test = pca.transform(X_train), pca.transform(X_test)

    selection = []
    for k in range(2, 7):
        km = KMeans(n_clusters=k, random_state=SEED, n_init=10)
        labels = km.fit_predict(P_train)
        selection.append({"k": k, "inertia": km.inertia_,
                          "silhouette_score": silhouette_score(P_train, labels)})
    selection = pd.DataFrame(selection)
    best_k = int(selection.loc[selection["silhouette_score"].idxmax(), "k"])

    kmeans = KMeans(n_clusters=best_k, random_state=SEED, n_init=10)
    train["cluster"] = kmeans.fit_predict(P_train)
    test["cluster"] = kmeans.predict(P_test)

    # Renumber clusters so regime_id 0 = lowest training activity, k-1 = highest
    order = train.groupby("cluster")["OnChain_Activity_Score"].mean().sort_values().index
    remap = {old: new for new, old in enumerate(order)}
    names = regime_names(best_k)
    for part, P in ((train, P_train), (test, P_test)):
        part["regime_id"] = part["cluster"].map(remap)
        part["regime_name"] = part["regime_id"].map(dict(enumerate(names)))
        for i in range(n_comp):
            part[f"pc{i + 1}"] = P[:, i]
    train["split"], test["split"] = "train", "test"

    loadings = pd.DataFrame(pca.components_.T, index=FEATURES,
                            columns=[f"PC{i + 1}" for i in range(n_comp)]).reset_index(names="feature")
    pipeline = {"features": FEATURES, "scaler": scaler, "pca": pca, "kmeans": kmeans,
                "cluster_to_regime_id": remap, "regime_names": names,
                "fit_period": [str(train["date"].min().date()), str(train["date"].max().date())]}
    return pd.concat([train, test], ignore_index=True), variance, selection, loadings, pipeline


# --------------------------------------------------------------------------- outputs
def write_outputs(all_rows, variance, selection, loadings, pipeline):
    PROCESSED.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    pcs = [c for c in all_rows.columns if c.startswith("pc")]

    regimes = all_rows[["date", "asset", "split", "regime_id", "regime_name", *pcs,
                        "OnChain_Activity_Score"]].rename(
        columns={"OnChain_Activity_Score": "onchain_activity_score"})
    regimes = regimes.sort_values(["asset", "date"])
    regimes["date"] = regimes["date"].dt.strftime("%Y-%m-%d")
    regimes.to_csv(PROCESSED / "regimes.csv", index=False, float_format="%.6g")

    variance.to_csv(PROCESSED / "pca_explained_variance.csv", index=False, float_format="%.6g")

    train = all_rows[all_rows["split"] == "train"]
    profile = (train.groupby(["regime_id", "regime_name"])[FEATURES + ["OnChain_Activity_Score"]]
               .mean().reset_index())
    counts = all_rows.groupby("regime_id").size().rename("n_days")
    train_counts = train.groupby("regime_id").size().rename("n_train_days")
    profile = profile.join(counts, on="regime_id").join(train_counts, on="regime_id")
    profile.columns = [c.lower() for c in profile.columns]
    profile = profile[["regime_id", "regime_name", "n_days", "n_train_days",
                       *[f.lower() for f in FEATURES], "onchain_activity_score"]]
    profile.to_csv(PROCESSED / "regime_profiles.csv", index=False, float_format="%.4g")

    selection.to_csv(PROCESSED / "regime_cluster_selection.csv", index=False, float_format="%.6g")
    loadings.to_csv(PROCESSED / "pca_loadings.csv", index=False, float_format="%.4g")
    joblib.dump(pipeline, MODELS / "regimes_pipeline.joblib")
    return regimes, profile


def check_contract(regimes):
    assert regimes["date"].str.match(r"^\d{4}-\d{2}-\d{2}$").all(), "bad date format"
    assert set(regimes["asset"]) <= set(ASSETS), "unexpected asset codes"
    assert not regimes.duplicated(["date", "asset"]).any(), "duplicate asset-days"
    assert regimes["regime_name"].notna().all(), "unnamed regimes"
    assert set(regimes["split"]) == {"train", "test"}, "split must be train/test"


def compare_to_notebook(all_rows, variance, best_k, n_comp):
    train, test = all_rows[all_rows["split"] == "train"], all_rows[all_rows["split"] == "test"]
    got = {
        "rows": len(all_rows), "train_rows": len(train), "test_rows": len(test),
        "pc1_variance": round(float(variance.loc[0, "explained_variance"]), 6),
        "n_components": n_comp, "best_k": best_k,
        "train_lower": int((train["regime_id"] == 0).sum()),
        "train_elevated": int((train["regime_id"] == best_k - 1).sum()),
        "test_lower": int((test["regime_id"] == 0).sum()),
        "test_elevated": int((test["regime_id"] == best_k - 1).sum()),
    }
    print("\nCheck against Shawn's notebook:")
    print(f"  {'':16}{'notebook':>12}{'this run':>12}")
    matches = 0
    for key, expected in NOTEBOOK.items():
        same = abs(got[key] - expected) <= (0.002 if isinstance(expected, float) else 0)
        matches += same
        print(f"  {key:16}{expected:>12}{got[key]:>12}  {'ok' if same else '<- differs'}")
    if matches == len(NOTEBOOK):
        print("  All results match the notebook.")
    else:
        print("  Some results differ. Small differences usually mean Coin Metrics revised "
              "recent data since the notebook ran; large ones mean something changed in "
              "the method. Check before using these outputs.")
    return matches == len(NOTEBOOK)


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--offline", action="store_true",
                     help=f"use the saved raw file ({RAW.relative_to(REPO)}) instead of downloading")
    src.add_argument("--input", type=Path, help="use this CSV of raw Coin Metrics data instead")
    args = ap.parse_args()

    if args.input:
        raw = pd.read_csv(args.input)
        print(f"Loaded {len(raw):,} rows from {args.input}")
    elif args.offline:
        if not RAW.exists():
            sys.exit(f"{RAW.relative_to(REPO)} doesn't exist yet. Run once without --offline.")
        raw = pd.read_csv(RAW)
        print(f"Loaded {len(raw):,} rows from {RAW.relative_to(REPO)}")
    else:
        raw = download()

    df = add_features(clean(raw))
    all_rows, variance, selection, loadings, pipeline = fit_regimes(df)
    regimes, profile = write_outputs(all_rows, variance, selection, loadings, pipeline)
    check_contract(regimes)

    n_comp = len(pipeline["pca"].components_)
    best_k = len(pipeline["regime_names"])
    print(f"\nPCA: {n_comp} components explain "
          f"{variance.loc[n_comp - 1, 'cumulative_variance']:.0%} of training variance")
    print(f"K-means: k = {best_k} (best silhouette on 2021-2024)")
    print(profile[["regime_id", "regime_name", "n_days", "onchain_activity_score"]]
          .to_string(index=False))
    print(f"\nWrote {len(regimes):,} rows to data/processed/regimes.csv (+ profiles, PCA variance,")
    print("loadings, cluster selection) and models/regimes_pipeline.joblib")
    compare_to_notebook(all_rows, variance, best_k, n_comp)


if __name__ == "__main__":
    main()
