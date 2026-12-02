# AI usage log: Diego (predictive modeling)

**Tool:** Claude (Anthropic), through Claude Code in VS Code.
**Period:** Nov 30 – Dec 1, 2026.
**Scope:** my part of CryptoLens: the data pipeline (`notebooks/01_data_pipeline.ipynb`), the models
(`notebooks/02_modeling.ipynb`), and the model files behind the app's Risk Forecast and Model Comparison pages.

## Overview

I used Claude as a coding and analysis partner. I gave it the project rubric, our team outline and data contract, and
the course's time-series notebook as a style reference. Before writing code, I asked it to **recommend an approach**;
I then approved, changed or rejected each recommendation.

Claude wrote most of the code, ran the notebooks, and summarized the results. I reviewed every output to make sure the
numbers and charts made sense and weren't nonsensical. I also read through the code to understand what each part does
and why it's there.

Code cells written with Claude are flagged at the top:

```python
# [AI-GENERATED] Tool: Claude (Claude Code) | Log: ai/logs/diego.md | Reviewed by: Diego
```

## What Claude helped with

1. **Planning.** Reviewed our first notebook against the rubric and suggested a structure. It flagged problems such as
   the PCA/K-means being fit on the 2025 test year (leakage) and SOL having no on-chain data.
2. **Data pipeline.** Code to:
   - Load the Binance monthly files. This included catching that Binance switched to microsecond timestamps in 2025.
   - Pull Coin Metrics on-chain data (including MVRV) and the Fear & Greed Index.
   - Clean and merge the sources, and build the features and the 7-day volatility target.
3. **Time-series models.** Naive, moving average, exponential smoothing, ARIMA, HAR and HAR + on-chain, following the
   course time-series notebook.
4. **Classification models.** Logistic regression (penalty tuned with time-ordered cross-validation) and a
   classification tree, compared against a simple persistence rule.
5. **Testing the research question.** Market-only vs. market + on-chain comparisons, plus a bootstrap check of how
   often the on-chain version wins.
6. **App files.** Exporting `predictions.csv`, `metrics.json`, `experiment_log.csv` and the fitted models in the
   format our `DATA_CONTRACT.md` requires.
7. **Repo setup.** Moving the notebooks into the repo, updating `requirements.txt`, and updating the README sections
   for my part.
8. **Explanations.** Plain-language explanations of concepts I wanted to understand better (HAR, MVRV, ROC-AUC, the
   cross-validation setup), which I used to write and check the interpretations.

## Decisions I made

Claude proposed options; these were my calls:

- Dropped **SOL**, since there is no free on-chain data for it (agreed with the team).
- Kept **three main model types**: time series, classification and the team's clustering.
- Added **HAR** to the app so the time-series model appears next to the classifiers.
- Featured **logistic regression (market + on-chain)** as the app's final model.
- Tested the **Fear & Greed Index**. It didn't improve the models, so I **dropped it** from the final models and kept
  the test as evidence.

## How the outputs were checked

**My review:**
- I read the results and charts after every run and checked they were sensible. For example, volatility spikes line
  up with known crashes (May 2021, Terra and FTX in 2022), and every model beats the naive baseline.
- I asked follow-up questions whenever something didn't look right or wasn't clear.

**Checks built into the notebooks** (they stop with an error if something is wrong):
- **Data completeness:** 1,826 days per coin, no duplicate rows, no failed price checks, 2025 timestamps converted
  correctly.
- **No look-ahead:** an assertion confirms the target only uses the 7 days *after* each date.
- **Leakage-safe evaluation:** thresholds, scalers and tuning use 2021–2024 only; 2025 is used once for testing.
- **Baselines:** every model is compared against a naive or persistence baseline.
- **Assumptions:** regression assumption checks, with robust standard errors where they fail.
- **Data contract:** the exported files pass the checklist from `DATA_CONTRACT.md`.
- **App test:** the app's Home, Risk Forecast and Model Comparison pages were loaded for every coin with Streamlit's
  test runner, using the exported files.
- **Reproducibility:** fixed random seeds; two back-to-back runs, and a run in a fresh environment built from
  `requirements.txt`, give identical results.

## Files affected

- `notebooks/01_data_pipeline.ipynb`, `notebooks/02_modeling.ipynb`
- `data/raw/binance/`, `data/raw/coinmetrics/coinmetrics_raw_with_mvrv.csv`, `data/raw/fear_greed/`
- `data/processed/cryptolens_*.csv`, `data/processed/predictions.csv`, `data/processed/test_forecasts_2025.csv`
- `models/metrics.json`, `models/experiment_log.csv`, `models/results_summary.csv`, `models/*.joblib`
- `requirements.txt`, `.gitignore`, `README.md` (my sections), `app/config.py` (one line adding HAR to the model list)
