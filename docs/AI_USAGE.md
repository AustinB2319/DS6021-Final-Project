# Use of generative AI: CryptoLens (Group 3)

DS 6021 asks every team to document its generative-AI use. This file combines the AI logs of the two team members
who used AI heavily: **Austin Blackburn** (app and integration) and **Diego McGrath** (data pipeline and models).
Each section is written by that person, in the first person.

## At a glance

| | Austin Blackburn | Diego McGrath |
|---|---|---|
| **Part** | Streamlit app, data contract, mock data, integration, regimes test | Data pipeline and predictive models |
| **Tool** | Claude (Anthropic), through the Claude app with the repo folder connected | Claude (Anthropic), through Claude Code in VS Code |
| **Period** | Nov 4 – Dec 6, 2026 | Nov 30 – Dec 1, 2026 |
| **What AI wrote** | Most of the app code, the mock data script, the regimes script port, Section 7 of the modeling notebook | Most of the code in both notebooks |
| **How it was checked** | Ran the app locally after every change, compared app numbers with the model files, reviewed every PR diff | Reviewed every result, plus built-in checks: data completeness, no look-ahead, leakage-safe evaluation, baselines, reproducibility |

**How AI-written code is flagged.** Code cells in the notebooks and `scripts/make_mock_data.py` that were written
with Claude start with:

```python
# [AI-GENERATED] Tool: Claude (Claude Code) | Log: docs/AI_USAGE.md | Reviewed by: <name>
```

The app (`app/`) and `src/unsupervised/regimes.py` aren't tagged line by line. They were written with Claude and
reviewed by Austin, as described in his section.

No CLAUDE.md or Claude Skills files are part of this repository, and we didn't keep versioned prompt files; the
sections below describe what we asked for and what we decided.

---

## Austin Blackburn: app and integration

**Tool:** Claude (Anthropic), mostly through the Claude app with my repo folder connected so it could read and
edit files directly.
**Scope:** my part of CryptoLens: the Streamlit app (`app/`), the mock data and data contract, the repo setup,
porting Shawn's regimes into `src/unsupervised/regimes.py`, wiring everyone's files into the app, and the
regimes-as-features test in Section 7 of `notebooks/02_modeling.ipynb`.

### Overview

I used Claude as a planning partner and as the main coder for the app. My usual pattern was to ask it for options
first (layouts, repo structure, how to handle a problem), pick one, and then have it build it. It wrote most of the
app code. I ran everything locally with `streamlit run app/Home.py` before pushing, clicked through every page, and
asked it to explain anything I didn't follow. Changes went on `austin-branch` and into `main` through pull requests,
so I reviewed every diff before it merged.

### What Claude helped with

**Planning and project setup**
- **Project review:** I gave it the project guidelines, our team's assigned parts and our draft overview. It gave
  feedback on the idea and brainstormed data sources (Binance for prices, Coin Metrics for on-chain data).
- **Timeline:** a flexible month-long schedule with deadlines for each part.
- **README:** the first draft of the project README, and keeping it in sync with the project at the end.
- **Repo setup:** how to add a `.gitignore`, what the folder structure should look like (`app/`, `src/`, `data/`,
  `models/`, `notebooks/`), and what `src/` is for.
- **Team workflow:** we talked through one branch per teammate vs. one shared branch and where collisions could
  happen. It wrote a short beginner guide for my teammates on cloning, switching to their branch and opening a PR.

**Data contract and mock data**
- **`DATA_CONTRACT.md`:** spells out which files each teammate's part has to produce (names, columns, formats,
  owners), so the app could be built before the real data existed.
- **`scripts/make_mock_data.py`:** generates fake data in exactly that format, so I could build the app against it.

**The Streamlit app**
- **First version:** a multipage app shell running on the mock data: Home, Asset Explorer, Risk Forecast, Model
  Comparison, Market Regimes and DataFacts. Claude also explained what Streamlit is and how deploying from `main`
  on Streamlit Community Cloud works.
- **Look and feel:** I wanted a dark theme with black, gray and orange. Claude mocked up options first, then built
  the theme (`app/components/theme.py`). Later I asked for lighter chart panels so the charts are easier to read.
- **Features:** I gave it two example dashboards from other students and asked what ours was missing. From its
  list I chose a date lookup on Risk Forecast, a threshold slider with a confusion matrix and ROC curves on Model
  Comparison, and a "bottom line" banner on Home. It also added our logo to the sidebar, the browser tab and the
  home page.
- **Leakage check:** I asked whether the Risk Forecast page leaks training data into a prediction. Claude explained
  where it could happen, and the page now only shows out-of-sample predictions (cross-validation predictions for
  2021–2024 and test predictions for 2025).
- **Sharing:** it helped me fix app visibility so my teammates could open the deployed link.

**Integrating teammates' work**
- **Shawn's part:**
  - Claude read Shawn's notebook and summarized what it covered, what overlapped with other people's parts, and
    what was left.
  - I chose to port his PCA + K-means regimes into a script, `src/unsupervised/regimes.py`. Claude wrote the
    port, keeping his method but fitting the scaler, PCA and K-means on 2021–2024 only, so 2025 isn't leaked.
  - It checked that the script reproduces his notebook's results, then exported the regime files the app reads.
- **Diego's part:**
  - After Diego's models merged, I asked Claude to run the app on his real files and fix anything that broke.
  - It fixed four mismatches between his files and the app: different file names, uppercase coin codes, daily vs.
    annualized volatility units, and SOL having no data.
  - It then checked that every model's recall and precision in the app match his `metrics.json`.
- **Fear & Greed:** it confirmed what Diego's notebook found. The Fear & Greed Index didn't help, so it's left out
  of the final models, and the app's DataFacts page says so.

**Regimes as classifier inputs**
- **What I asked:** test whether Shawn's regime label and PCA components improve Diego's logistic regression,
  using Diego's exact setup (same split, CV folds, grid and threshold rule), and log the runs.
- **What Claude did:**
  - Wrote Section 7 of `notebooks/02_modeling.ipynb` and checked that the rows without regimes reproduce Diego's
    numbers exactly (CV ROC-AUC 0.689 / 0.681, 2025 ROC-AUC 0.672 / 0.702).
  - Ran the comparison and added 6 runs to `models/experiment_log.csv`.
- **Result:** the regimes don't improve the final model, because they're built from the same on-chain features it
  already uses. We kept them in the app as a description of the market, and Claude added a caption to the Market
  Regimes page saying so.

**Final polish**
- **Bug fixes I found while testing the live app:** the asset picker sometimes ignored a second click, XRP's
  log-scale price axis showed garbled labels below $1, and Model Comparison still listed two placeholder models
  (KNN, tree ensemble) we never built. Claude found the cause of each and fixed it.
- **Risk Forecast improvements I asked for:**
  - Clicking any day on the chart now selects it.
  - Each call is marked as caught, missed or a false alarm.
  - The training-period toggle now changes the chart.
  - The warning threshold is labeled.
  - When I asked whether showing hits for 2021–2024 was fair, Claude explained that those predictions are
    cross-validated but were also used for tuning. So the page now fades them and reports them separately from
    the 2025 test score.
- **Cleanup:**
  - Dated the home-page snapshot (Dec 31, 2025), since the data isn't live.
  - Added a sidebar disclaimer.
  - Removed leftover features we didn't build (the event overlay, the "jump to a market event" option) and
    placeholder files.
  - Added a final-status note to the data contract.
- **Presentation:** a 2-minute script for my app demo, simplified for a general audience, and a check of our
  submission against the rubric.

**Other**
- **Git help:** switching and checking branches, previewing a teammate's branch, opening PRs, and why a local app
  didn't show changes until it was restarted (and why the deployed app needed a reboot after one update).
- **Reviewing Shawn's later branch:** Claude summarized his added random-forest forecasts and flagged that they
  conflicted with Diego's results and were tuned on the test year. We decided to leave that work on his branch.

### How I checked the output
- I ran the app locally after every change and clicked through each page before pushing.
- Claude also tested each page for every coin with Streamlit's test runner and in a headless browser, and showed
  me screenshots before I accepted visual changes.
- I compared the numbers the app shows with the source files (`metrics.json`, `predictions.csv`, Shawn's notebook).
- I reviewed each pull request's diff before merging into `main`.
- Where I didn't understand something (leakage, thresholds, regimes, how Streamlit deploys), I asked Claude to
  explain it before I accepted the change.

---

## Diego McGrath: data pipeline and models

**Tool:** Claude (Anthropic), through Claude Code in VS Code.
**Scope:** my part of CryptoLens: the data pipeline (`notebooks/01_data_pipeline.ipynb`), the models
(`notebooks/02_modeling.ipynb`), and the model files behind the app's Risk Forecast and Model Comparison pages.

### Overview

I used Claude as a coding and analysis partner. I gave it the project rubric, our team outline and data contract, and
the course's time-series notebook as a style reference. Before writing code, I asked it to **recommend an approach**;
I then approved, changed or rejected each recommendation.

Claude wrote most of the code, ran the notebooks, and summarized the results. I reviewed every output to make sure the
numbers and charts made sense and weren't nonsensical. I also read through the code to understand what each part does
and why it's there.

### What Claude helped with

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

### Decisions I made

Claude proposed options; these were my calls:

- Dropped **SOL**, since there is no free on-chain data for it (agreed with the team).
- Kept **three main model types**: time series, classification and the team's clustering.
- Added **HAR** to the app so the time-series model appears next to the classifiers.
- Featured **logistic regression (market + on-chain)** as the app's final model.
- Tested the **Fear & Greed Index**. It didn't improve the models, so I **dropped it** from the final models and kept
  the test as evidence.

### How the outputs were checked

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

### Files affected

- `notebooks/01_data_pipeline.ipynb`, `notebooks/02_modeling.ipynb`
- `data/raw/binance/`, `data/raw/coinmetrics/coinmetrics_raw_with_mvrv.csv`, `data/raw/fear_greed/`
- `data/processed/cryptolens_*.csv`, `data/processed/predictions.csv`, `data/processed/test_forecasts_2025.csv`
- `models/metrics.json`, `models/experiment_log.csv`, `models/results_summary.csv`, `models/*.joblib`
- `requirements.txt`, `.gitignore`, `README.md` (my sections), `app/config.py` (one line adding HAR to the model list)
