"""Backtest engine of the Global Equity and Gold Portfolio.

The functions are the ones used in the group's Colab notebook, so the app and the notebook
give the same numbers for the same inputs. Nothing in this module depends on Streamlit.
"""
import time

import exchange_calendars as calendars
import numpy as np
import pandas as pd
import yfinance as yf
from scipy.optimize import fsolve

# ---------------- Sample period (set explicitly) ----------------
START = "2014-12-31"            # opening close: each portfolio starts here with a value of 1
END = "2025-12-31"              # last close used in the backtest

# ---------------- Instruments (Yahoo Finance tickers) ----------------
HOLDINGS = {
    "URTH": "Developed-market equities · iShares MSCI World ETF",
    "IEMG": "Emerging-market equities · iShares Core MSCI Emerging Markets ETF",
    "GLD": "Physical gold · SPDR Gold Shares",
    "SHY": "Short-term US Treasuries · iShares 1-3 Year Treasury Bond ETF",
}
CASH_PROXY = "BIL"              # 1-3 month US Treasury bills: cash return for Sharpe ratio, alpha and beta
TICKERS = list(HOLDINGS) + [CASH_PROXY]

# ---------------- Prospectus policy (the defaults of the app) ----------------
GOLD_SHARE = 0.10               # gold as a share of the whole portfolio
EM_SHARE_OF_EQUITY = 0.10       # emerging markets as a share of the equity allocation
REBALANCE = "Q"                 # "M" monthly, "Q" quarterly, "Y" annual, None = buy and hold
FEE_BPS = 10                    # cost per dollar bought or sold, in basis points
BENCHMARK = "Equity"            # benchmark for alpha, beta and the information ratio

# ---------------- Reporting conventions ----------------
INITIAL_INVESTMENT = 10_000
MONTHS_PER_YEAR = 12
ROLLING_MONTHS = 36
WORST_MONTHS = 12
FEE_GRID_BPS = [0, 10, 20, 50, 100]
RULES = {"Never": None, "Annual": "Y", "Quarterly": "Q", "Monthly": "M"}

# ---------------- Simulation of ten-year outcomes ----------------
N_SIMULATIONS = 10_000
HORIZON_YEARS = 10
SEED = 2270


# ============================================================================ data
def download_closes(tickers, start, end, attempts=3):
    # Adjusted daily closes for the tickers from start to end (both dates included).
    fetch_start = str(np.datetime64(start) - np.timedelta64(31, "D"))
    fetch_end = str(np.datetime64(end) + np.timedelta64(1, "D"))                    # yfinance excludes the end date
    for attempt in range(1, attempts + 1):
        raw = yf.download(tickers, start=fetch_start, end=fetch_end, interval="1d",
                          auto_adjust=True, progress=False, threads=False)
        if raw is not None and len(raw) > 0:
            closes = pd.DataFrame(raw["Close"]).reindex(columns=tickers).sort_index()
            if closes.notna().to_numpy().any(axis=0).all():           # every ticker has at least one price
                return closes
        time.sleep(5 * attempt)
    raise RuntimeError("Yahoo Finance did not return a complete price history.")


def checked_prices(closes, start, end):
    # Closes between start and end, after the same checks as in the notebook.
    assert closes.index.is_unique
    prices = closes.loc[start:end].dropna()
    assert (prices.stack() > 0).all() and np.isfinite(prices.stack()).all()
    sessions = calendars.get_calendar("XNYS", start=start, end=end).sessions
    assert len(sessions.difference(prices.index)) == 0, "A trading day is missing in the price data."
    assert len(prices.index.difference(sessions)) == 0, "The price data contain a date that is not a trading day."
    assert prices.index[0] == pd.Timestamp(start) and prices.index[-1] == pd.Timestamp(end), "START and END must be trading days."
    return prices


def year_end_closes(index):
    # Last close of every calendar year in the index: the dates at which a sample period can start or end.
    return index.to_series().groupby(index.year).last()


# ============================================================================ portfolios
def policy_weights(gold_share, em_share_of_equity):
    # Target weights of the three portfolios for a given gold share and emerging-market share of equities.
    equity = 1 - gold_share
    developed, emerging = equity * (1 - em_share_of_equity), equity * em_share_of_equity
    return pd.DataFrame({"Gold": [developed, emerging, gold_share, 0.0],
                         "Equity": [1 - em_share_of_equity, em_share_of_equity, 0.0, 0.0],
                         "Treasury": [developed, emerging, 0.0, gold_share]},
                        index=pd.Index(list(HOLDINGS)))


def rebalance_dates(index, frequency):
    # Last NYSE trading day of each month ("M"), quarter ("Q") or year ("Y") after the first date; empty for buy and hold.
    if frequency is None:
        return pd.DatetimeIndex([])
    days = calendars.get_calendar("XNYS", start=index[0], end=index[-1] + pd.Timedelta(days=31)).sessions
    period_ends = days.to_series().groupby(days.to_period(frequency)).last()      # the calendar runs past the sample end,
    return pd.DatetimeIndex(period_ends[(period_ends > index[0]) & (period_ends <= index[-1])])   # so partial periods drop out


def trade_to_target(before, target, fee_rate):
    # Trade the dollar holdings `before` to the `target` weights; fees reduce the value that is reinvested.
    gross_value = before.sum()
    net_value = gross_value
    for _ in range(100):
        fees = fee_rate * (target * net_value - before).abs().sum()
        if abs(gross_value - fees - net_value) < 1e-13:
            break
        net_value = gross_value - fees
    after = target * net_value
    trades = after - before
    return after, trades, fee_rate * trades.abs()


def backtest(prices, target, rebalance_on, fee_rate):
    # Daily dollar value of each holding for $1 invested at the first close, with a ledger of all rebalancing trades.
    asset_prices = prices[target.index]
    holdings = target.astype(float).copy()                       # $1 at target weights, no opening fee
    positions = pd.DataFrame(np.nan, index=asset_prices.index, columns=target.index)
    positions.iloc[0] = holdings
    ledger = {}
    rebalance_set = set(rebalance_on)
    checkpoints = sorted(rebalance_set | {asset_prices.index[-1]})
    start = asset_prices.index[0]
    for end in checkpoints:
        segment = asset_prices.loc[start:end]
        marked = segment.div(segment.iloc[0]).mul(holdings)      # holdings drift with prices, no trading
        positions.loc[marked.index[1:]] = marked.iloc[1:]
        holdings = marked.iloc[-1]
        if end in rebalance_set:                                 # trade at this close, new holdings earn from tomorrow
            before = holdings
            holdings, trades, fees = trade_to_target(before, target, fee_rate)
            positions.loc[end] = holdings
            ledger[end] = pd.DataFrame({"Before": before, "Trade": trades, "Fee": fees, "After": holdings})
        start = end
    wealth = positions.sum(axis=1)
    assert positions.notna().to_numpy().all() and (wealth > 0).all()
    return wealth, positions, ledger


def run_portfolios(prices, weights, frequency, fee_rate):
    # Backtest every portfolio in `weights` with the same rebalancing dates and cost level.
    dates = rebalance_dates(prices.index, frequency)
    wealth, positions, ledgers = pd.DataFrame(index=prices.index), {}, {}
    for name in weights:
        wealth[name], positions[name], ledgers[name] = backtest(prices, weights[name], dates, fee_rate)
    return wealth, positions, ledgers


# ============================================================================ measures
def monthly_returns(daily_values):
    # Simple returns between the last closes of consecutive months.
    ends = daily_values.index.to_series().groupby(daily_values.index.to_period("M")).last()
    return daily_values.loc[ends].pct_change().iloc[1:]


def performance_measures(wealth, cash_monthly):
    # Return and risk measures of each portfolio (columns of `wealth`, starting at 1).
    monthly = monthly_returns(wealth)
    excess = monthly.sub(cash_monthly.loc[monthly.index], axis=0)
    return pd.DataFrame({
        "End value": INITIAL_INVESTMENT * wealth.iloc[-1],
        "Average return (%/yr)": 100 * MONTHS_PER_YEAR * monthly.mean(),
        "CAGR (%/yr)": 100 * (wealth.iloc[-1] ** (MONTHS_PER_YEAR / len(monthly)) - 1),
        "Volatility (%/yr)": 100 * np.sqrt(MONTHS_PER_YEAR) * monthly.std(),
        "Sharpe ratio": np.sqrt(MONTHS_PER_YEAR) * excess.mean() / excess.std(),
        "Max drawdown (%)": 100 * (wealth / wealth.cummax() - 1).min(),
    })


def relative_measures(wealth, cash_monthly, benchmark):
    # Beta, alpha and information ratio of every other portfolio against the benchmark portfolio.
    monthly = monthly_returns(wealth)
    excess = monthly.sub(cash_monthly.loc[monthly.index], axis=0)
    rows = {}
    for name in monthly.columns.drop(benchmark):
        active = monthly[name] - monthly[benchmark]
        if active.abs().max() < 1e-12:                                                # identical to the benchmark
            rows[name] = {"Beta": 1.0, "Alpha (%/yr)": 0.0, "Alpha t-statistic": np.nan,
                          "Tracking error (%/yr)": 0.0, "Information ratio": np.nan, "R-squared": 1.0}
            continue
        x, y = excess[benchmark], excess[name]
        beta = y.cov(x) / x.var()
        monthly_alpha = y.mean() - beta * x.mean()
        slope, intercept = np.polyfit(x, y, 1)                                        # check: least-squares line gives the same numbers
        assert np.isclose(slope, beta) and np.isclose(intercept, monthly_alpha)
        residuals = y - monthly_alpha - beta * x                                      # standard error of the intercept (alpha)
        residual_variance = (residuals ** 2).sum() / (len(x) - 2)
        alpha_standard_error = np.sqrt(residual_variance * (1 / len(x) + x.mean() ** 2 / ((x - x.mean()) ** 2).sum()))
        rows[name] = {
            "Beta": beta,
            "Alpha (%/yr)": 100 * MONTHS_PER_YEAR * monthly_alpha,
            "Alpha t-statistic": monthly_alpha / alpha_standard_error if alpha_standard_error > 0 else np.nan,
            "Tracking error (%/yr)": 100 * np.sqrt(MONTHS_PER_YEAR) * active.std(),
            "Information ratio": np.sqrt(MONTHS_PER_YEAR) * active.mean() / active.std(),
            "R-squared": y.corr(x) ** 2,
        }
    return pd.DataFrame(rows).T


def drawdown_summary(wealth):
    # Depth and length of the largest drawdown, and the longest period below a previous high.
    rows = {}
    for name in wealth:
        value = wealth[name]
        drawdown = value / value.cummax() - 1
        trough = drawdown.idxmin()
        peak = value.loc[:trough].idxmax()
        recovered = value.loc[trough:][value.loc[trough:] >= value.loc[peak]]
        recovery = recovered.index[0] if len(recovered) else pd.NaT
        last_high = pd.Series(value.index.where(drawdown == 0), index=value.index).ffill()
        days_below = (value.index.to_series() - last_high).dt.days
        rows[name] = {"Max drawdown (%)": 100 * drawdown.min(), "Peak": peak, "Trough": trough, "Recovered": recovery,
                      "Days peak to recovery": (recovery - peak).days if pd.notna(recovery) else np.nan,
                      "Longest time below a high (days)": int(days_below.max())}
    return pd.DataFrame(rows).T


def rolling_alpha_beta(monthly, cash_monthly, benchmark, window=ROLLING_MONTHS):
    # Rolling beta and annualized alpha (in %) of the Gold portfolio against the benchmark.
    excess = monthly.sub(cash_monthly.loc[monthly.index], axis=0)
    p, s = excess["Gold"], excess[benchmark]
    beta = p.rolling(window).cov(s) / s.rolling(window).var()
    alpha = 100 * MONTHS_PER_YEAR * (p.rolling(window).mean() - beta * s.rolling(window).mean())
    return pd.DataFrame({"Beta": beta, "Alpha": alpha}).dropna()


def calendar_year_returns(wealth):
    # Return of each portfolio in each calendar year, in %.
    year_ends = wealth.index.to_series().groupby(wealth.index.year).last()
    returns = 100 * wealth.loc[year_ends].pct_change().iloc[1:]
    returns.index = returns.index.year
    return returns


# ============================================================================ costs and rebalancing
def trading_summary(ledgers, weights, n_years):
    # Turnover, costs and drift of each portfolio from its ledger of rebalancing trades.
    rows = {}
    for name, ledger in ledgers.items():
        turnover = sum(row["Trade"].abs().sum() / row["Before"].sum() for row in ledger.values())
        fees_paid = sum(row["Fee"].sum() for row in ledger.values())
        rows[name] = {"Rebalances": len(ledger),
                      "Turnover (%/yr)": 100 * turnover / n_years,
                      "Total fees": INITIAL_INVESTMENT * fees_paid,
                      "Orders": sum(int((row["Trade"].abs() > 1e-15).sum()) for row in ledger.values())}
    return pd.DataFrame(rows).T


def cost_sensitivity(prices, weights, frequency, grid_bps):
    # Ending value of the opening balance for each cost level in the grid.
    dates = rebalance_dates(prices.index, frequency)
    return pd.DataFrame({name: [INITIAL_INVESTMENT * backtest(prices, weights[name], dates, bps / 10_000)[0].iloc[-1]
                                for bps in grid_bps] for name in weights}, index=pd.Index(grid_bps, name="bps"))


def breakeven_cost(prices, weights, frequency, benchmark=BENCHMARK):
    # Cost per dollar traded at which Gold's lead over the benchmark disappears.
    # Returns (status, rate): "found" with the rate, "behind" if Gold trails at zero cost, "always" if no cost up to 50% removes the lead.
    dates = rebalance_dates(prices.index, frequency)

    def gold_lead(fee_rate):
        fee_rate = float(np.squeeze(fee_rate))
        return (backtest(prices, weights["Gold"], dates, fee_rate)[0].iloc[-1]
                - backtest(prices, weights[benchmark], dates, fee_rate)[0].iloc[-1])

    lead_without_costs, lead_at_extreme_costs = gold_lead(0), gold_lead(0.5)
    if lead_without_costs > 0 > lead_at_extreme_costs:
        rate = fsolve(gold_lead, 0.05)[0]                   # root search: the cost at which the lead is zero
        if abs(gold_lead(rate)) < 1e-8 and 0 < rate < 0.5:
            return "found", float(rate)
        return "always", np.nan
    return ("behind", np.nan) if lead_without_costs <= 0 else ("always", np.nan)


def rule_comparison(prices, gold_weights, cash_monthly, fee_rate):
    # The Gold portfolio under each rebalancing rule.
    rows = {}
    for label, frequency in RULES.items():
        dates = rebalance_dates(prices.index, frequency)
        value, holdings, ledger = backtest(prices, gold_weights, dates, fee_rate)
        measures = performance_measures(value.to_frame("Gold"), cash_monthly).loc["Gold"]
        drift = (holdings.div(value, axis=0) - gold_weights).abs().max().max()
        if ledger:
            drift = max(drift, max((row["Before"] / row["Before"].sum() - gold_weights).abs().max() for row in ledger.values()))
        rows[label] = {"Trading dates": len(dates), "End value": measures["End value"],
                       "Volatility (%/yr)": measures["Volatility (%/yr)"], "Max drawdown (%)": measures["Max drawdown (%)"],
                       "Largest drift (pp)": 100 * drift,
                       "Total fees": INITIAL_INVESTMENT * sum(row["Fee"].sum() for row in ledger.values())}
    return pd.DataFrame(rows).T


# ============================================================================ simulation
def simulate_outcomes(monthly, horizon_years=HORIZON_YEARS, n_paths=N_SIMULATIONS, seed=SEED):
    # Bootstrap: draw whole months with replacement, the same months for every portfolio.
    np.random.seed(seed)
    draws = np.random.choice(len(monthly), size=(n_paths, horizon_years * MONTHS_PER_YEAR))
    return pd.DataFrame(INITIAL_INVESTMENT * (1 + monthly.to_numpy()[draws]).prod(axis=1), columns=monthly.columns)
