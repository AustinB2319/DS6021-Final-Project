# AI usage log: Austin (app and integration)

**Tool:** Claude (Anthropic), mostly through the Claude app with my repo folder connected so it could read and
edit files directly.
**Period:** Nov 4 – Dec 2, 2026.
**Scope:** my part of CryptoLens: the Streamlit app (`app/`), the mock data and data contract, the repo setup,
porting Shawn's regimes into `src/unsupervised/regimes.py`, wiring everyone's files into the app, and the
regimes-as-features test in Section 7 of `notebooks/02_modeling.ipynb`.

## Overview

I used Claude as a planning partner and as the main coder for the app. My usual pattern was to ask it for options
first (layouts, repo structure, how to handle a problem), pick one, and then have it build it. It wrote most of the
app code. I ran everything locally with `streamlit run app/Home.py` before pushing, clicked through every page, and
asked it to explain anything I didn't follow. Changes went on `austin-branch` and into `main` through pull requests,
so I reviewed every diff before it merged.

Code it wrote in the notebooks and `scripts/make_mock_data.py` is flagged with:

```python
# [AI-GENERATED] Tool: Claude (Claude Code) | Log: ai/logs/austin.md | Reviewed by: Austin
```

The app files (`app/`) and `src/unsupervised/regimes.py` aren't tagged line by line. Treat them as written with
Claude and reviewed by me, as described below.

## What Claude helped with

### Planning and project setup
- **Project review:** I gave it the project guidelines, our team's assigned parts and our draft overview. It gave
  feedback on the idea and brainstormed data sources (Binance for prices, Coin Metrics for on-chain data).
- **Timeline:** a flexible month-long schedule with deadlines for each part.
- **README:** the first draft of the project README.
- **Repo setup:** how to add a `.gitignore`, what the folder structure should look like (`app/`, `src/`, `data/`,
  `models/`, `notebooks/`), and what `src/` is for.
- **Team workflow:** we talked through one branch per teammate vs. one shared branch and where collisions could
  happen. It wrote a short beginner guide for my teammates on cloning, switching to their branch and opening a PR.

### Data contract and mock data
- **`DATA_CONTRACT.md`:** spells out which files each teammate's part has to produce (names, columns, formats,
  owners), so the app could be built before the real data existed.
- **`scripts/make_mock_data.py`:** generates fake data in exactly that format, so I could build the app against it.

### The Streamlit app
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