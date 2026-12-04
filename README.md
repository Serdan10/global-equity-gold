# Global Equity and Gold Portfolio

Interactive version of the backtest behind our investor prospectus (2270 Financial Modeling, Nova SBE, Group DE).

A long-term USD investor holds 90% in global shares (81% developed markets, 9% emerging markets) and 10% in physical gold, and restores these weights at the end of every quarter. The app compares this portfolio with two benchmarks that follow the same rules:

| Portfolio | URTH (developed equities) | IEMG (emerging equities) | GLD (gold) | SHY (short-term Treasuries) |
| --- | ---: | ---: | ---: | ---: |
| Gold (the strategy) | 81% | 9% | 10% | 0% |
| Equity (benchmark 1) | 90% | 10% | 0% | 0% |
| Treasury (benchmark 2) | 81% | 9% | 0% | 10% |

- **App:** <https://global-equity-gold.streamlit.app/>
- **Notebook (Google Colab):** <https://colab.research.google.com/drive/1zRSde7HfJVDwrnMWYDwlRsGjl1aiIfhm>

## What you can change

| Control | Range | Prospectus value |
| --- | --- | --- |
| Gold share of the portfolio | 0% to 30% | 10% |
| Emerging markets as a share of equities | 0% to 30% | 10% |
| Trading cost per dollar bought or sold | 0 to 100 basis points | 10 basis points |
| Rebalancing | never, annual, quarterly, monthly | quarterly |
| Sample period | any run of calendar years from 2015 to 2025 | 2015 to 2025 |

**Reset to prospectus** restores these values. The Treasury benchmark always holds the same share in SHY that the Gold portfolio holds in GLD.

The page shows a one-sentence takeaway for the current settings, eight key figures (ending value, average return, volatility, Sharpe ratio, largest drawdown, alpha, beta, information ratio) and five sections:

1. **Performance:** growth of $1, value relative to the Equity benchmark, table of all measures.
2. **Losses:** daily drawdowns, depth and length of the largest loss, the twelve worst months of the Equity benchmark.
3. **Relative to Equity:** beta, alpha, tracking error and information ratio, rolling 36-month estimates, calendar years.
4. **Costs and rebalancing:** turnover, cost levels, break-even cost, comparison of four rebalancing rules.
5. **Ten-year range:** 10,000 random ten-year sequences drawn from the months of the sample.

## Run locally

Use Python 3.12 or 3.13. From the repository root:

```sh
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The app opens at <http://localhost:8501>. The first run needs internet access, because the prices are downloaded from Yahoo Finance. No data files are stored in this repository.

## Deploy on Streamlit Community Cloud

1. Go to <https://share.streamlit.io> and sign in with GitHub.
2. Choose **Create app**, then **Deploy a public app from GitHub**.
3. Repository `Serdan10/global-equity-gold`, branch `main`, main file path `app.py`.
4. Under **Advanced settings** choose Python 3.12, then **Deploy**.

## Files

| File | Content |
| --- | --- |
| `app.py` | The page: controls, key figures and the five sections |
| `engine.py` | Data download and checks, backtest, performance measures (the same functions as in the notebook, no Streamlit code) |
| `charts.py` | Altair charts |
| `style.py` | Colours, CSS and the HTML for cards and tables |
| `tests/test_engine.py` | Checks of the engine against the prospectus figures and against independent calculations |
| `requirements.txt` | Pinned package versions |
| `.streamlit/config.toml` | Theme |

## Data and calculations

- **Prices:** daily closes in USD from Yahoo Finance, retrieved with `yfinance` and adjusted for splits and distributions, so returns include reinvested distributions and are net of fund expenses. The download covers 31 December 2014 to 31 December 2025 and is cached for 24 hours.
- **Checks:** every fund must have a positive close on each of the 2,767 trading days of the New York Stock Exchange in this period. If Yahoo returns an incomplete history, the app shows an error and offers to try again.
- **Backtest:** each portfolio starts with $1 at its target weights. Holdings drift with prices. On a rebalancing date (last NYSE close of the month, quarter or year) the portfolio trades back to target at the closing price, and the new holdings earn the return of the next trading day. Every dollar bought or sold is charged the chosen cost, and sales pay for purchases and costs.
- **Measures:** monthly simple returns between month-end closes. Average return = 12 × mean. Volatility = √12 × standard deviation. Sharpe ratio = mean return above cash (BIL) ÷ standard deviation of that excess return × √12. Beta = covariance ÷ variance of excess returns against the Equity benchmark, not annualized. Alpha = 12 × the regression intercept. Information ratio = mean return difference to Equity ÷ its standard deviation × √12. Drawdowns use daily values.
- **Simulation:** 10,000 ten-year sequences of whole months drawn with replacement from the sample, with a fixed random seed.

### Reference results

With the prospectus values the app shows the figures of the notebook and the prospectus:

| 2015 to 2025 | Ending value of $10,000 | Average return | CAGR | Volatility | Sharpe ratio | Largest drawdown |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gold | $31,307 | 11.29% | 10.93% | 13.23% | 0.72 | −30.63% |
| Equity | $30,399 | 11.19% | 10.64% | 14.47% | 0.65 | −33.86% |
| Treasury | $28,028 | 10.25% | 9.82% | 13.03% | 0.65 | −30.34% |

Gold against Equity: beta 0.908, alpha 0.96% per year, information ratio 0.05. Yahoo Finance recalculates adjusted prices when funds pay new distributions, so a later download can change the last cents.

To run the checks:

```sh
python -m pip install pytest
python -m pytest tests
```

## Use of generative AI

OpenAI's Codex (GPT-6.2 Astra) and Anthropic's Claude (Fable 5.2) were used to implement the portfolio backtest in Python, build the Streamlit app, and review and revise our writing. The code applies our rebalancing and trading-cost rules and compares the portfolio with both benchmarks. The group checked the backtest by running the notebook in a Google Colab session and reconciling the trades and costs for the first rebalance. We also checked the prospectus tables and charts and the app's default results against the notebook. Our group is responsible for the final strategy, assumptions, and interpretation.

Past performance does not predict future returns. Educational project, not investment advice.
