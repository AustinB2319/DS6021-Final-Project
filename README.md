# CryptoLens
 
**Predicting 7-day cryptocurrency volatility risk and market regimes, with transparent "DataFacts" behind every prediction.**
 
DS 6021: Introduction to Predictive Modeling · Final Project · Group 3
 
**Live app:** https://cryptolens-ds6021-dngt49c9gwjjcvhiezyzfy.streamlit.app/

**Slides:** [`docs/slides.pdf`](docs/slides.pdf) · **AI usage:** [`docs/AI_USAGE.md`](docs/AI_USAGE.md)
 
---
 
## Table of contents
 
1. [Overview](#overview)
2. [Research question](#research-question)
3. [Team](#team)
4. [Data sources](#data-sources)
5. [Repository structure](#repository-structure)
6. [Getting started](#getting-started)
7. [Running the pipeline](#running-the-pipeline)
8. [Methodology](#methodology)
9. [The CryptoLens app](#the-cryptolens-app)
10. [Results](#results)
11. [Use of generative AI](#use-of-generative-ai)
12. [Limitations](#limitations)
---
 
## Overview
 
CryptoLens is an interactive risk-intelligence app for Bitcoin (BTC), Ethereum (ETH) and XRP. Instead of predicting exact prices, which is a losing game, we classify whether an asset is likely to enter a **high-volatility week over the next 7 days**, and forecast **how volatile** that week will be. We also use unsupervised learning to identify distinct **on-chain activity regimes**.

Solana (SOL) was in the original plan but was dropped: the free Coin Metrics Community API has no on-chain data for it, so it can't take part in the market vs. on-chain comparison.
 
Every prediction in the app comes with a **DataFacts** panel, a "nutrition label" for the model. It shows:
 
- where the data came from and how fresh it is
- which variables and model produced the prediction
- the model's validation metrics
- any known gaps or limitations
## Research question
 
> **Can market data combined with blockchain/on-chain activity improve predictions of 7-day cryptocurrency volatility risk compared with market data alone?**
 
To answer it, we compare two feature sets head-to-head:
 
| | Features |
|---|---|
| **Model 1** | Market variables only (returns, volatility, trading volume, momentum, drawdown) |
| **Model 2** | Market variables + on-chain variables (transaction counts, active addresses, network fees, MVRV) |

Every model is fit on both feature sets so the comparison is like-for-like. Market sentiment (the Fear & Greed Index) was also tested as an extra market feature. It didn't improve the models, so it is left out of the final versions (see Results).
 
Secondary question: can clustering and dimensionality reduction (K-means, PCA) find interpretable regimes in on-chain activity?
 
## Team
 
| Member | Role |
|---|---|
| Austin Blackburn | App development & integration |
| Shawn June | On-chain research & unsupervised learning (PCA, K-means regimes) |
| Diego McGrath | Predictive modeling & evaluation |
| Aeden Rask | Feature engineering & EDA |
| Imaan Shakoor | Data engineering and primary PowerPoint contributor |
 
## Data sources
 
**Study period:** Jan 1, 2021 – Dec 31, 2025 · **Frequency:** daily · **Assets:** BTC, ETH, XRP
 
| Source | What we use | Access | Why |
|---|---|---|---|
| [Binance Public Data](https://data.binance.vision) | Daily open/high/low/close, volume, quote volume, trade count, taker-buy volume (`BTCUSDT`, `ETHUSDT`, `XRPUSDT` spot pairs) | Free bulk downloads, no key | Deep, consistent exchange-level history |
| [Coin Metrics Community API](https://docs.coinmetrics.io) | Transaction count, active addresses, total fees, MVRV (market value ÷ realized value), circulating supply | Free, no key (CC BY-NC) | Standardized on-chain metrics across chains |
| [Alternative.me Fear & Greed Index](https://alternative.me/crypto/fear-and-greed-index/) | Daily sentiment score (0–100) + 5-level classification | Free, no key | Market-wide sentiment; adds a categorical variable. Tested in the models, not kept (see Results) |
 
**Coverage:** Binance and Coin Metrics have no gaps for the three coins over 2021–2025. The Fear & Greed Index is missing one day (2024-10-26), which is filled with the previous day's value. Coin Metrics has no free on-chain data for SOL, which is why SOL was dropped.
 
Raw and cleaned data are saved in `data/raw/` and `data/processed/`:
- `data/raw/binance/BTCUSDT_1d_raw.csv`, `ETHUSDT_1d_raw.csv`, `XRPUSDT_1d_raw.csv`: daily Binance candles.
- `data/raw/coinmetrics/coinmetrics_raw.csv`: on-chain pull used for the regimes.
- `data/raw/coinmetrics/coinmetrics_raw_with_mvrv.csv`: the same metrics plus MVRV, used for the predictive models.
- `data/raw/fear_greed/fear_greed_raw.csv`: Fear & Greed history.
 
## Repository structure
 
```
DS6021-Final-Project/
├── app/                          # Streamlit app
│   ├── Home.py                   # entry point
│   ├── assets/                   # logo images
│   ├── pages/                    # Asset Explorer, Risk Forecast, Model Comparison, Market Regimes
│   └── components/               # DataFacts panel, data loaders, theme, sidebar
├── notebooks/
│   ├── 01_data_pipeline.ipynb    # download, clean, merge, engineer features + target
│   ├── 01b_eda.ipynb             # exploratory data analysis of the features and target
│   └── 02_modeling.ipynb         # time-series + classification models; exports the app's model files
├── src/unsupervised/
│   ├── regimes.py                # PCA + K-means on-chain activity regimes (script)
│   └── CryptoLens_Project.ipynb  # regime analysis notebook
├── data/
│   ├── raw/
│   │   ├── binance/              # BTCUSDT/ETHUSDT/XRPUSDT_1d_raw.csv (monthly zips in zips/, git-ignored)
│   │   ├── coinmetrics/          # coinmetrics_raw.csv (regimes), coinmetrics_raw_with_mvrv.csv (models)
│   │   └── fear_greed/           # fear_greed_raw.csv
│   └── processed/
│       ├── cryptolens_master_clean.csv      # merged daily data, one row per date × asset
│       ├── cryptolens_features.csv          # model-ready features + target
│       ├── cryptolens_data_dictionary.csv   # every column, its source and meaning
│       ├── predictions.csv                  # daily risk probabilities from every model (app)
│       ├── test_forecasts_2025.csv          # every model's 2025 forecast, side by side
│       └── regimes.csv, regime_profiles.csv, pca_*.csv, regime_cluster_selection.csv   # regimes
├── models/                       # fitted models (.joblib), metrics.json, experiment_log.csv, results_summary.csv
├── mock/                         # simulated data the app falls back to until real files exist
├── scripts/make_mock_data.py     # builds the mock data
├── docs/
│   ├── slides.pdf                # final presentation
│   └── AI_USAGE.md               # how we used generative AI
├── DATA_CONTRACT.md              # file formats each team member hands off
├── requirements.txt
└── README.md
```
 
### File naming conventions
 
- Data files: `snake_case.csv`, versioned with `_v1`, `_v2`, … when the schema changes
- Columns: `snake_case`, with one row per `date` × `asset`
- Dates: UTC, ISO format (`YYYY-MM-DD`)
- Asset codes: `btc`, `eth`, `xrp`
## Getting started
 
**Requirements:** Python 3.11+
 
```bash
git clone https://github.com/AustinB2319/DS6021-Final-Project.git
cd DS6021-Final-Project
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install jupyter                # to run the notebooks (or open them in VS Code)
```
 
No API keys are needed: Binance Public Data, the Coin Metrics Community API and the Fear & Greed Index are all free and open.
 
## Running the pipeline
 
Run the steps in order. Each notebook does *Run All* from top to bottom; paths are relative to the repo root, so they work from any clone.
 
| Step | What to run | Output | Time |
|---|---|---|---|
| 1. Data + features | `notebooks/01_data_pipeline.ipynb` | Raw files in `data/raw/`; `cryptolens_master_clean.csv`, `cryptolens_features.csv`, `cryptolens_data_dictionary.csv` in `data/processed/` | ~1 min (first run downloads ~180 Binance zips) |
| 1b. EDA (optional) | `notebooks/01b_eda.ipynb` | Charts and tables only; reads `cryptolens_features.csv` | seconds |
| 2. Regimes | `python src/unsupervised/regimes.py --offline` | `regimes.csv`, `regime_profiles.csv`, `pca_*.csv` in `data/processed/` | seconds |
| 3. Models | `notebooks/02_modeling.ipynb` | `data/processed/predictions.csv`; `models/metrics.json`, `models/experiment_log.csv`, `models/*.joblib` | ~1–2 min |
 
Downloads are cached in `data/raw/`, so re-running doesn't call the APIs again. Set `REFRESH_ONCHAIN` / `REFRESH_FNG = True` in the first notebook to re-pull. All random seeds are fixed, so re-running reproduces the same numbers.
 
Launch the app locally:
 
```bash
streamlit run app/Home.py
```
 
## Methodology
 
### Target variable
 
**Realized volatility** is the root-mean-square of daily log returns, in % per day. Two targets are built from it:

- **`high_vol_7d`** (classification) = 1 if an asset's realized volatility over the **next 7 days** is above that asset's 75th percentile, else 0.
- **Next-7-day volatility** (time-series forecast) is the same number, predicted directly.
 
The percentile thresholds are computed on the **2021–2024 training data only**, so no information from the test period leaks into the labels. About 25% of training weeks and 16% of 2025 weeks are high-volatility.
 
### Avoiding look-ahead bias
 
- Features dated day *t* use only information available by the end of day *t*. The target covers days *t+1* through *t+7*. A built-in check in the pipeline verifies this alignment.
- **Train/development:** 2021–2024. **Final test:** 2025, evaluated once, at the end. The last week of 2024 is left out of training because its 7-day target reaches into 2025.
- Model tuning uses walk-forward cross-validation (`TimeSeriesSplit`, 5 folds, 7-day gap between each training and validation block), not random K-fold. The 7-day windows overlap, so random splits would inflate scores.
- Scalers, thresholds, PCA and K-means are fit on 2021–2024 only.
### Features
 
| Type | Features |
|---|---|
| Numeric (market) | 1/7/30-day log returns; 7/30-day realized volatility; 1/7/30-day high–low range (Parkinson) volatility; volume and trade-count changes; volume z-score; taker-buy ratio; 30-day momentum; 30-day drawdown |
| Numeric (sentiment) | Fear & Greed score and its 7-day change (tested; not in the final models) |
| Numeric (on-chain) | 7-day log change and 30-day z-score of transaction count, active addresses and fees (USD); MVRV level (log) and 7-day change |
| Categorical | Asset (used in the models as a dummy variable); day of week, weekend flag, month, trend state (above/below 30-day average) and Fear & Greed class (in the dataset) |
 
### Models
 
| Approach | Models |
|---|---|
| Baseline | Naive persistence: next week = last week (forecast), or "high" if last week was already above the threshold (classification) |
| Time series (volatility forecast) | Moving average (30 days), exponential smoothing (EWMA), ARIMA, **HAR** (regression on 1/7/30-day volatility), HAR + on-chain |
| Supervised classification | **Logistic regression** (L1/L2 penalty and strength tuned by CV log loss), classification tree (depth and leaf size tuned by CV ROC-AUC) |
| Unsupervised | PCA on six on-chain activity features keeps 4 components (87% of variance); K-means with k = 2 (best silhouette score among k = 2–6) gives **Lower** and **Elevated on-chain activity** regimes |
 
For the app, the HAR forecast is also turned into a probability of a high-volatility week, so it can be compared with the classifiers.
 
**Evaluation metrics:**
- **Classification:** ROC-AUC, F1, precision and recall on the high-volatility class.
- **Volatility forecast:** RMSE and MAE.
- All are compared against the naive baseline. A block-bootstrap of 2025 checks how often the on-chain version beats the market-only version.
 
All experiments are logged in [`models/experiment_log.csv`](models/experiment_log.csv) (every tuning run and selected model).
 
## The CryptoLens app
 
Built with **Streamlit** and deployed on **Streamlit Community Cloud**. The app reads precomputed predictions; it doesn't retrain models live.
 
Pick an asset (BTC, ETH or XRP) in the sidebar; it carries across every page.

| Page | What it shows |
|---|---|
| **Home** | The bottom-line result (all three coins, 2025 test) and a snapshot of the selected coin as of Dec 31, 2025: last close, next-week risk call and on-chain regime |
| **Asset Explorer** | Price (log or linear scale) and 30-day realized volatility for any date range, with an optional 7-day line |
| **Risk Forecast** | The final model's 7-day risk call for any day: click a day on the chart or pick a date. Shows what actually happened, marks every call as caught, missed or false alarm, and includes a **DataFacts** panel (sources, variables, model, validation metrics, limitations). 2025 is shown by default; a toggle adds the cross-validated 2021–2024 predictions, faded and scored separately |
| **Model Comparison** | Every model, market-only vs. market + on-chain, against the naive baseline; a threshold slider with a live confusion matrix and ROC curves |
| **Market Regimes** | The K-means regimes over time, the assets in PCA space, variance explained, and what each regime looks like |

Predictions shown for 2021–2024 come from the cross-validation folds and 2025 predictions come from the final test, so every prediction in the app is out-of-sample. The 2021–2024 predictions were also used to tune the model and pick its 30% warning threshold, so the app labels 2025 as the honest score. A sidebar disclaimer notes the app is not financial advice.
 
## Results
 
All results are on the **2025 test set** (BTC, ETH, XRP).

**High-volatility week (classification)**
 
| Model | Features | ROC-AUC | F1 | Recall (high vol) |
|---|---|---|---|---|
| Naive baseline (persistence) | Market | 0.58 | 0.30 | 0.30 |
| Logistic regression | Market only | 0.67 | 0.33 | 0.39 |
| **Logistic regression** (final model) | **Market + on-chain** | **0.70** | **0.38** | **0.50** |
| Classification tree | Market only | 0.61 | 0.17 | 0.12 |
| Classification tree | Market + on-chain | 0.61 | 0.17 | 0.12 |
| HAR (as a probability) | Market only | 0.68 | 0.26 | 0.22 |
| HAR (as a probability) | Market + on-chain | 0.69 | 0.40 | 0.57 |

**Next-7-day volatility (forecast)**

| Model | RMSE (% per day) | Better than naive |
|---|---|---|
| Naive (last 7 days) | 2.15 | – |
| Moving average (30 days) | 1.84 | 14% |
| Exponential smoothing | 1.77 | 18% |
| ARIMA | 1.78 | 17% |
| HAR | 1.69 | 22% |
| **HAR + on-chain** | **1.66** | **23%** |
 
**Key findings**
1. **On-chain data helps, but modestly.**
   - It raises logistic regression's ROC-AUC by 0.03 and lowers HAR's forecast error by 1.6%.
   - In block-bootstrap resamples of 2025, the on-chain version wins 97% (logistic) and 88% (HAR) of the time: consistent, though modest in size.
   - The gain comes from XRP and ETH; BTC doesn't benefit.
   - By coin, the final model's 2025 ROC-AUC is 0.87 for BTC, 0.68 for XRP and 0.51 for ETH; it caught 60%, 60% and 37% of their high-volatility days. ETH is close to a coin flip, and BTC had only 20 volatile days in 2025, so its score is less reliable. (The pooled 0.70 ranks all coin-days together, so it isn't the average of the three.)
2. **The useful on-chain signals are MVRV and unusual network activity.** MVRV is how far price is above what holders paid: high MVRV means holders sit on big profits, and turbulence becomes more likely. Week-to-week changes in on-chain counts add nothing.
3. **Fear & Greed sentiment was tested and dropped.** Adding it to logistic regression slightly *lowered* 2025 ROC-AUC (0.702 → 0.690 with on-chain; 0.672 → 0.669 without). The index is largely built from price volatility, momentum and volume, which the market features already capture.
4. **Simple linear models win.** HAR beat ARIMA and exponential smoothing; logistic regression beat the classification tree, whose sharp rules didn't carry over to 2025. Risk builds up from many small signals, which linear models add together well.
5. **The regimes describe the market but don't improve the forecast.** We added the regime label and the four PCA components to the final logistic regression. 2025 ROC-AUC stayed at about 0.70 (0.700 with the label, 0.697 with the components). That makes sense: the regimes are built from the same on-chain features the model already uses. So we keep them in the app as a description of the market, not as a model input (Section 7 of `02_modeling.ipynb`).
6. **Volatility is predictable even though price direction isn't.** Daily returns show no useful autocorrelation, but the size of daily moves is strongly persistent. That's why CryptoLens predicts risk, not price.

Full analysis: `notebooks/01_data_pipeline.ipynb` (data and features), `notebooks/01b_eda.ipynb` (exploratory analysis: the target's distribution, volatility over time, categorical drivers, the leverage effect, feature correlations and multicollinearity, and a PCA preview) and `notebooks/02_modeling.ipynb` (models, diagnostics, and the export of `predictions.csv`, `metrics.json` and `experiment_log.csv`).
 
## Use of generative AI

Per the course policy, we document all generative-AI use in [`docs/AI_USAGE.md`](docs/AI_USAGE.md): which tool
each of us used, what it helped with, the decisions we made, and how we checked the output. It covers Austin (app,
data contract, mock data, integration and the regimes test) and Diego (data pipeline and models).
Aeden's EDA notebook was also written with Claude; its cells are flagged and were reviewed by Aeden.

AI-written code in the notebooks and scripts is flagged at the top of the cell or block:
```python
# [AI-GENERATED] Tool: <tool> | Log: docs/AI_USAGE.md | Reviewed by: <name>
```
The app (`app/`) and `src/unsupervised/regimes.py` were written with Claude and reviewed by Austin; they aren't
flagged line by line, and `docs/AI_USAGE.md` describes that work.

## Limitations
 
- Crypto markets change structurally (ETFs, regulation, exchange collapses), so patterns from 2021–2024 may not hold going forward.
- Only one test year (2025), which was unusually calm for BTC (6% high-volatility weeks vs. 25% in training).
- The final model is weak on ETH (2025 ROC-AUC 0.51), so its ETH warnings deserve little weight.
- The app's data ends Dec 31, 2025; it shows historical forecasts, not live ones.
- Daily data only: each week's realized volatility is estimated from 7 daily returns, so the target is noisy.
- Free on-chain data only. SOL has none (so it was dropped), and richer metrics such as exchange flows aren't available for every chain.
- Binance prices reflect a single exchange.
- **Disclaimer:** this project doesn't encourage buying any cryptocurrency or investing at all. It's the work of a UVA MSDS Machine Learning I student group, not a financial advisor. Talk to a financial advisor and do your own research before investing.
---
 
*Data attribution: Coin Metrics Community Data (CC BY-NC 4.0), Alternative.me Fear & Greed Index, Binance Public Data.*
