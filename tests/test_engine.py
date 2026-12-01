"""Checks of the backtest engine. Run with:  python -m pytest tests   (needs internet access to Yahoo Finance)."""
import numpy as np
import pytest

import engine as E


@pytest.fixture(scope="module")
def data():
    prices = E.checked_prices(E.download_closes(E.TICKERS, E.START, E.END), E.START, E.END)
    weights = E.policy_weights(E.GOLD_SHARE, E.EM_SHARE_OF_EQUITY)
    wealth, positions, ledgers = E.run_portfolios(prices, weights, E.REBALANCE, E.FEE_BPS / 10_000)
    return prices, weights, wealth, ledgers


def test_reference_results(data):
    # The default settings reproduce the figures in the prospectus (Yahoo can revise the last cents).
    prices, weights, wealth, _ = data
    cash = E.monthly_returns(prices[E.CASH_PROXY])
    performance, relative = E.performance_measures(wealth, cash), E.relative_measures(wealth, cash, E.BENCHMARK)
    assert len(prices) == 2767 and len(E.monthly_returns(wealth)) == 132
    assert np.allclose(performance["End value"], [31307, 30399, 28028], atol=2)
    assert np.allclose(performance["Volatility (%/yr)"], [13.23, 14.47, 13.03], atol=0.01)
    assert np.allclose(performance["Sharpe ratio"], [0.72, 0.65, 0.65], atol=0.01)
    assert np.allclose(performance["Max drawdown (%)"], [-30.63, -33.86, -30.34], atol=0.01)
    assert np.isclose(relative.loc["Gold", "Beta"], 0.908, atol=0.001)
    assert np.isclose(relative.loc["Gold", "Alpha (%/yr)"], 0.96, atol=0.01)
    assert np.isclose(relative.loc["Gold", "Information ratio"], 0.05, atol=0.01)


def test_buy_and_hold_equals_weighted_price_ratios(data):
    prices, weights, _, _ = data
    for name in weights:
        value, _, _ = E.backtest(prices, weights[name], E.rebalance_dates(prices.index, None), 0.001)
        direct = (prices[list(E.HOLDINGS)] / prices[list(E.HOLDINGS)].iloc[0]).dot(weights[name])
        assert np.allclose(value, direct)


def test_rebalancing_restores_weights_and_is_self_financing(data):
    _, weights, wealth, ledgers = data
    assert np.allclose(wealth.iloc[0], 1)
    for name, ledger in ledgers.items():
        assert len(ledger) == 44
        for date, row in ledger.items():
            assert np.allclose(row["After"] / row["After"].sum(), weights[name])
            assert abs(row["Trade"].sum() + row["Fee"].sum()) < 1e-11
            assert np.isclose(wealth.loc[date, name], row["After"].sum())


def test_costs_only_reduce_the_ending_value(data):
    prices, weights, _, _ = data
    values = E.cost_sensitivity(prices, weights, E.REBALANCE, [0, 10, 20])
    assert (values.diff().dropna() <= 0).all().all()


def test_equity_benchmark_does_not_depend_on_the_gold_share():
    assert np.allclose(E.policy_weights(0.25, 0.10)["Equity"], E.policy_weights(0.10, 0.10)["Equity"])
