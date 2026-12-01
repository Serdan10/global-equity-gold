"""Global Equity and Gold Portfolio: interactive version of the group's backtest (Streamlit).

Run with:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import streamlit as st

import charts
import engine as E
import style as S

COLAB_URL = "https://colab.research.google.com/drive/16jrjdrVBGYc85qjZy7x7ZJZciRE-HeXs?usp=sharing"
GITHUB_URL = "https://github.com/Serdan10/global-equity-gold"

DEFAULTS = {"gold": int(100 * E.GOLD_SHARE), "em": int(100 * E.EM_SHARE_OF_EQUITY), "fee": E.FEE_BPS, "rule": "Quarterly",
            "period": (pd.Timestamp(E.START).year + 1, pd.Timestamp(E.END).year)}
SECTIONS = ["Performance", "Losses", "Relative to Equity", "Costs and rebalancing", "Ten-year range"]
PORTFOLIOS = ["Gold", "Equity", "Treasury"]
HOLDING_COLORS = {"URTH": "#3A3A3F", "IEMG": "#8E8E93", "GLD": charts.COLORS["Gold"]}

st.set_page_config(page_title="Global Equity and Gold Portfolio", layout="wide")
st.html(S.CSS)


# ============================================================================ data and calculations (cached)
@st.cache_data(ttl=24 * 3600, show_spinner="Downloading prices from Yahoo Finance ...")
def load_prices():
    closes = E.download_closes(E.TICKERS, E.START, E.END)
    return E.checked_prices(closes, E.START, E.END)


def sample(prices, first_year, last_year):
    # The sample starts at the last close before `first_year` and ends at the last close of `last_year`.
    year_ends = E.year_end_closes(prices.index)
    return prices.loc[year_ends[first_year - 1]:year_ends[last_year]]


@st.cache_data(show_spinner=False)
def core(gold, em, rule, fee_bps, first_year, last_year):
    prices = sample(load_prices(), first_year, last_year)
    weights = E.policy_weights(gold / 100, em / 100)
    wealth, positions, ledgers = E.run_portfolios(prices, weights, E.RULES[rule], fee_bps / 10_000)
    monthly, cash = E.monthly_returns(wealth), E.monthly_returns(prices[E.CASH_PROXY])
    return {"weights": weights, "wealth": wealth, "monthly": monthly, "cash": cash,
            "performance": E.performance_measures(wealth, cash),
            "relative": E.relative_measures(wealth, cash, E.BENCHMARK),
            "drawdowns": E.drawdown_summary(wealth),
            "trading": E.trading_summary(ledgers, weights, len(monthly) / E.MONTHS_PER_YEAR)}


@st.cache_data(show_spinner="Calculating cost levels and rebalancing rules ...")
def costs(gold, em, rule, fee_bps, first_year, last_year):
    prices = sample(load_prices(), first_year, last_year)
    weights = E.policy_weights(gold / 100, em / 100)
    grid = sorted(set(E.FEE_GRID_BPS) | {fee_bps})
    cash = E.monthly_returns(prices[E.CASH_PROXY])
    return {"sensitivity": E.cost_sensitivity(prices, weights, E.RULES[rule], grid),
            "breakeven": E.breakeven_cost(prices, weights, E.RULES[rule]),
            "rules": E.rule_comparison(prices, weights["Gold"], cash, fee_bps / 10_000)}


@st.cache_data(show_spinner=False)
def simulation(gold, em, rule, fee_bps, first_year, last_year):
    return E.simulate_outcomes(core(gold, em, rule, fee_bps, first_year, last_year)["monthly"])


def reset():
    for key, value in DEFAULTS.items():
        st.session_state[key] = value


def long_date(day):
    return f"{day.day} {day:%B %Y}"


def ahead(difference, other="Equity"):
    return f"{S.usd(abs(difference))} {'ahead of' if difference >= 0 else 'behind'} {other}"


for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)
st.session_state.setdefault("section", SECTIONS[0])

try:
    all_prices = load_prices()
except Exception as error:                                   # Yahoo Finance did not answer or the history is incomplete
    st.error(f"The price download failed: {error}")
    if st.button("Try again"):
        load_prices.clear()
        st.rerun()
    st.stop()

# ============================================================================ header
st.html(S.header(
    "2270 Financial Modeling · Nova SBE · Group DE",
    "Global Equity and Gold Portfolio",
    "A long-term investor holds global shares and a small, fixed amount of gold, and restores the weights on a fixed schedule. "
    "Change an assumption and see how the result and the comparison with the two benchmarks respond.",
    [("Notebook (Google Colab)", COLAB_URL), ("Source code (GitHub)", GITHUB_URL)]))

# ============================================================================ controls
with st.container(key="card_controls"):
    c1, c2, c3, c4 = st.columns(4, gap="large")
    c1.slider("Gold share", 0, 30, step=1, format="%d%%", key="gold")
    c2.slider("Emerging markets in equities", 0, 30, step=1, format="%d%%", key="em")
    c3.slider("Trading cost (basis points)", 0, 100, step=5, key="fee")
    c4.slider("Sample period", DEFAULTS["period"][0], DEFAULTS["period"][1], key="period")
    d1, d2, d3 = st.columns([1.9, 1.65, 0.95], gap="medium", vertical_alignment="bottom")
    d1.segmented_control("Rebalancing", list(E.RULES), key="rule", required=True)
    gold, em, fee, rule = st.session_state.gold, st.session_state.em, st.session_state.fee, st.session_state.rule
    first_year, last_year = st.session_state.period
    target = 100 * E.policy_weights(gold / 100, em / 100)["Gold"]
    d2.html(S.allocation("How each $100 of the portfolio is invested",
                         [(t, round(float(target[t]), 2), HOLDING_COLORS[t]) for t in HOLDING_COLORS]))
    d3.button("Reset to prospectus", on_click=reset)

args = (gold, em, rule, fee, first_year, last_year)
r = core(*args)
wealth, monthly, cash, perf, rel, dd = r["wealth"], r["monthly"], r["cash"], r["performance"], r["relative"], r["drawdowns"]
n_months = len(monthly)
first_day, last_day = wealth.index[0], wealth.index[-1]
rule_text = {"Never": "never rebalanced", "Annual": "rebalanced annually", "Quarterly": "rebalanced quarterly", "Monthly": "rebalanced monthly"}[rule]
mix = " / ".join(f"{target[t]:g}% {t}" for t in HOLDING_COLORS if target[t] > 0)
st.html(f'<p class="settings">{mix}, {rule_text}, {monthly.index[0]:%b %Y} to {monthly.index[-1]:%b %Y} ({n_months} months), '
        f'net of {fee} bp per dollar traded. Benchmarks: Equity (shares only) and Treasury (short-term Treasuries in place of gold).</p>')

# ============================================================================ takeaway
end = perf["End value"]
vol_gap = 1 - perf.loc["Gold", "Volatility (%/yr)"] / perf.loc["Equity", "Volatility (%/yr)"]
if gold == 0:
    message = "Without gold the portfolio is the Equity benchmark. Raise the gold share to see what a gold holding changes."
else:
    volatility = "about as volatile as Equity" if abs(vol_gap) < 0.005 else f"{abs(vol_gap):.0%} {'less' if vol_gap > 0 else 'more'} volatile than Equity"
    message = (f"With {gold}% in gold the portfolio was {volatility}, and $10,000 ended {ahead(end['Gold'] - end['Equity'])}.")
    if last_year > first_year:
        earlier = E.INITIAL_INVESTMENT * wealth.loc[E.year_end_closes(wealth.index)[last_year - 1]]
        gap = earlier["Gold"] - earlier["Equity"]
        message += f" One year earlier, at the end of {last_year - 1}, it was {S.usd(abs(gap))} {'ahead' if gap >= 0 else 'behind'}."
st.html(S.takeaway("Takeaway at these settings", message))

# ============================================================================ key figures
others = ["Equity", "Treasury"]


def versus(column, fmt):
    return [f"{name} {fmt(perf.loc[name, column])}" for name in others]


g = rel.loc["Gold"]
t_stat = "" if np.isnan(g["Alpha t-statistic"]) else f" · t-stat {S.num(g['Alpha t-statistic'])}"
st.html(S.kpis([
    ("Value of $10,000", S.usd(end["Gold"]), versus("End value", S.usd)),
    ("Average return", S.pct(perf.loc["Gold", "Average return (%/yr)"]), ["per year"] + versus("Average return (%/yr)", S.pct)),
    ("Volatility", S.pct(perf.loc["Gold", "Volatility (%/yr)"]), ["per year"] + versus("Volatility (%/yr)", S.pct)),
    ("Sharpe ratio", S.num(perf.loc["Gold", "Sharpe ratio"]), versus("Sharpe ratio", S.num)),
    ("Largest drawdown", S.pct(perf.loc["Gold", "Max drawdown (%)"]), versus("Max drawdown (%)", S.pct)),
    ("Alpha", S.pct(g["Alpha (%/yr)"], sign=True), [f"per year vs Equity{t_stat}", f"Treasury {S.pct(rel.loc['Treasury', 'Alpha (%/yr)'], sign=True)}"]),
    ("Beta", S.num(g["Beta"], 3), ["vs Equity", f"Treasury {S.num(rel.loc['Treasury', 'Beta'], 3)}"]),
    ("Information ratio", S.num(g["Information ratio"]), ["vs Equity", f"Treasury {S.num(rel.loc['Treasury', 'Information ratio'])}"]),
]))

# ============================================================================ sections
section = st.segmented_control("Section", SECTIONS, key="section", required=True, label_visibility="collapsed")
dots = charts.COLORS

if section == SECTIONS[0]:
    with st.container(key="card_growth"):
        st.html(S.card_head("Growth of $1", "Value of $1 invested at the opening close, after trading costs, with distributions reinvested."))
        st.altair_chart(charts.lines(wealth, "Value of $1 invested", "$.2f"), theme=None)
        st.html(S.note(f"$1 invested at the close of {long_date(first_day)} grew to <b>${wealth['Gold'].iloc[-1]:.2f}</b> in Gold, "
                       f"${wealth['Equity'].iloc[-1]:.2f} in Equity and ${wealth['Treasury'].iloc[-1]:.2f} in Treasury."))
    with st.container(key="card_relative"):
        st.html(S.card_head("Value relative to Equity", "Each portfolio divided by the Equity benchmark. A rising line means the portfolio is gaining on Equity."))
        st.altair_chart(charts.lines(wealth[["Gold", "Treasury"]].div(wealth["Equity"], axis=0), "Equity = 1", ".2f", height=260, reference=1.0), theme=None)
        years = E.calendar_year_returns(wealth)
        st.html(S.note(f"Gold was ahead of Equity in <b>{int((years['Gold'] > years['Equity']).sum())} of {len(years)}</b> calendar years "
                       f"and ahead of Treasury in {int((years['Gold'] > years['Treasury']).sum())} of {len(years)}."))
    with st.container(key="card_measures"):
        st.html(S.card_head("All measures"))
        rows = [["Ending value of $10,000"] + [S.usd(perf.loc[n, "End value"]) for n in PORTFOLIOS],
                ["Average return (% per year)"] + [S.num(perf.loc[n, "Average return (%/yr)"]) for n in PORTFOLIOS],
                ["Compound annual growth rate (%)"] + [S.num(perf.loc[n, "CAGR (%/yr)"]) for n in PORTFOLIOS],
                ["Volatility (% per year)"] + [S.num(perf.loc[n, "Volatility (%/yr)"]) for n in PORTFOLIOS],
                ["Sharpe ratio"] + [S.num(perf.loc[n, "Sharpe ratio"]) for n in PORTFOLIOS],
                ["Largest drawdown (%)"] + [S.num(perf.loc[n, "Max drawdown (%)"]) for n in PORTFOLIOS]]
        for label, column, decimals in [("Beta", "Beta", 3), ("Alpha (% per year)", "Alpha (%/yr)", 2), ("Alpha t-statistic", "Alpha t-statistic", 2),
                                        ("Tracking error (% per year)", "Tracking error (%/yr)", 2), ("Information ratio", "Information ratio", 2)]:
            rows.append([label, S.num(rel.loc["Gold", column], decimals), "–", S.num(rel.loc["Treasury", column], decimals)])
        st.html(S.table([""] + PORTFOLIOS, rows, bold_col=1, dots=dots))
        st.html(S.note(f"Based on {n_months} monthly returns. Averages are monthly means × 12, volatility is the monthly standard deviation × √12, "
                       "and the Sharpe ratio uses the return above cash (BIL, 1–3 month Treasury bills). Beta, alpha, tracking error and information ratio "
                       "are measured against Equity. Beta is not annualized. Drawdowns use daily values."))

elif section == SECTIONS[1]:
    with st.container(key="card_drawdown"):
        st.html(S.card_head("Loss from the previous high", "Daily drawdown: how far each portfolio stood below its highest value so far."))
        st.altair_chart(charts.lines(100 * (wealth / wealth.cummax() - 1), "Drawdown (%)", ".2f", height=320, stroke_width=1.5, zero=True, axis_format=".0f"), theme=None)

        def day(value):
            return "not yet" if pd.isna(value) else f"{value.day} {value:%b %Y}"

        rows = [["Largest drawdown"] + [S.pct(dd.loc[n, "Max drawdown (%)"]) for n in PORTFOLIOS],
                ["Previous high"] + [day(dd.loc[n, "Peak"]) for n in PORTFOLIOS],
                ["Date of the low"] + [day(dd.loc[n, "Trough"]) for n in PORTFOLIOS],
                ["Back at the previous high"] + [day(dd.loc[n, "Recovered"]) for n in PORTFOLIOS],
                ["Days from the high until recovered"] + ["–" if pd.isna(dd.loc[n, "Days peak to recovery"]) else f"{int(dd.loc[n, 'Days peak to recovery'])}" for n in PORTFOLIOS],
                ["Longest period below a previous high (days)"] + [f"{int(dd.loc[n, 'Longest time below a high (days)'])}" for n in PORTFOLIOS]]
        st.html(S.table([""] + PORTFOLIOS, rows, bold_col=1, dots=dots))
    with st.container(key="card_worst"):
        count = min(E.WORST_MONTHS, n_months)
        worst = 100 * monthly.nsmallest(count, "Equity")
        st.html(S.card_head(f"The {count} worst months of Equity", "Return of each portfolio in the months in which the Equity benchmark lost the most."))
        st.altair_chart(charts.worst_months(worst, height=30 * count + 70), theme=None)
        less_than_equity, less_than_treasury = int((worst["Gold"] > worst["Equity"]).sum()), int((worst["Gold"] > worst["Treasury"]).sum())
        st.html(S.note(f"Gold lost less than Equity in <b>{less_than_equity} of {count}</b> months and less than Treasury in {less_than_treasury} of {count}. "
                       f"Average return in these months: Gold {S.pct(worst['Gold'].mean())}, Equity {S.pct(worst['Equity'].mean())}, "
                       f"Treasury {S.pct(worst['Treasury'].mean())}. A cushion that Treasury provides as well comes from holding fewer shares, not from gold."))

elif section == SECTIONS[2] and gold == 0:
    with st.container(key="card_relative_none"):
        st.html(S.card_head("Beta, alpha and information ratio") + S.note(
            "Without gold the portfolio and both benchmarks hold the same shares, so beta is 1 and alpha is 0. Raise the gold share to compare."))

elif section == SECTIONS[2]:
    with st.container(key="card_relative_table"):
        st.html(S.card_head("Beta, alpha and information ratio", f"Measured against the Equity benchmark from {n_months} monthly returns above cash."))
        columns = [("Beta (not annualized)", "Beta", 3, False), ("Alpha (% per year)", "Alpha (%/yr)", 2, True), ("Alpha t-statistic", "Alpha t-statistic", 2, False),
                   ("Tracking error (% per year)", "Tracking error (%/yr)", 2, False), ("Information ratio", "Information ratio", 2, False)]
        rows = [[label, S.num(rel.loc["Gold", c], d, sign), S.num(rel.loc["Treasury", c], d, sign)] for label, c, d, sign in columns]
        st.html(S.table(["", "Gold", "Treasury"], rows, bold_col=1, dots=dots))
        implied = 1 - gold / 100
        st.html(S.note(f"With {100 * implied:g}% in the equity benchmark, the weights alone imply a beta of about {implied:.2f}. "
                       "A t-statistic below 2 in absolute value means the alpha cannot be told apart from zero."))
    if n_months > E.ROLLING_MONTHS + 6 and gold > 0:
        rolling = E.rolling_alpha_beta(monthly, cash, E.BENCHMARK)
        with st.container(key="card_rolling_beta"):
            st.html(S.card_head(f"Rolling {E.ROLLING_MONTHS}-month beta of Gold", f"Each point uses the {E.ROLLING_MONTHS} months that end on that date."))
            st.altair_chart(charts.lines(rolling[["Beta"]].rename(columns={"Beta": "Gold"}), "Beta", ".3f", height=220, reference=implied, axis_format=".2f"), theme=None)
            st.html(S.note(f"The estimate stayed between <b>{rolling['Beta'].min():.2f} and {rolling['Beta'].max():.2f}</b>. The grey line marks the equity weight of {implied:.2f}."))
        with st.container(key="card_rolling_alpha"):
            st.html(S.card_head(f"Rolling {E.ROLLING_MONTHS}-month alpha of Gold", "In % per year. The grey line marks zero."))
            st.altair_chart(charts.lines(rolling[["Alpha"]].rename(columns={"Alpha": "Gold"}), "Alpha (% per year)", "+.2f", height=220, reference=0.0, axis_format=".1f"), theme=None)
            positive = int((rolling["Alpha"] > 0).sum())
            st.html(S.note(f"Alpha was positive in <b>{positive} of {len(rolling)}</b> windows and ranged from "
                           f"{S.pct(rolling['Alpha'].min(), sign=True)} to {S.pct(rolling['Alpha'].max(), sign=True)}. An alpha that moves this much is not a stable source of return."))
    elif gold > 0:
        with st.container(key="card_rolling_none"):
            st.html(S.card_head("Rolling alpha and beta") + S.note(f"The rolling estimates need more than {E.ROLLING_MONTHS + 6} months. Choose a longer sample period."))
    with st.container(key="card_years"):
        years = E.calendar_year_returns(wealth)
        st.html(S.card_head("Gold minus Equity in each calendar year", "Difference between the two returns in percentage points."))
        st.altair_chart(charts.year_differences(years), theme=None)
        wins = int((years["Gold"] > years["Equity"]).sum())
        best = (years["Gold"] - years["Equity"]).idxmax()
        st.html(S.note(f"Gold was ahead of Equity in <b>{wins} of {len(years)}</b> calendar years. The largest lead was "
                       f"{S.num((years['Gold'] - years['Equity']).max(), 1, sign=True)} percentage points in {best}."))

elif section == SECTIONS[3]:
    c = costs(*args)
    trading, sensitivity, rules = r["trading"], c["sensitivity"], c["rules"]
    status, rate = c["breakeven"]
    breakeven = {"found": (f"{10_000 * rate:,.0f} bp" if status == "found" else "", ["per dollar traded: Gold's lead over", "Equity disappears at this cost"]),
                 "behind": ("none", ["Gold does not lead Equity", "even at zero cost"]),
                 "always": ("above 5,000 bp", ["no realistic cost level", "removes Gold's lead"])}[status]
    if rule == "Never":
        breakeven = ("not applicable", ["without rebalancing there are", "no trades and no trading costs"])
    with st.container(key="card_costs"):
        st.html(S.card_head("Net of trading costs", "Every dollar bought or sold is charged the cost set above. Sales pay for the purchases and for the costs."))
        st.html(S.kpis([
            ("Turnover of Gold", S.pct(trading.loc["Gold", "Turnover (%/yr)"]), ["purchases plus sales per year,", "in % of the portfolio value"]),
            ("Trading costs on $10,000", S.usd(trading.loc["Gold", "Total fees"], 2), [f"Gold, whole period, at {fee} bp", f"Equity {S.usd(trading.loc['Equity', 'Total fees'], 2)} · Treasury {S.usd(trading.loc['Treasury', 'Total fees'], 2)}"]),
            ("Break-even cost", breakeven[0], breakeven[1])], three=True))
        rows = [[f"{bps} bp" + (" (set above)" if bps == fee else "")] + [S.usd(sensitivity.loc[bps, n]) for n in PORTFOLIOS]
                + [S.usd(sensitivity.loc[bps, "Gold"] - sensitivity.loc[bps, "Equity"])] for bps in sensitivity.index]
        st.html(S.table(["Ending value of $10,000 at a cost of"] + PORTFOLIOS + ["Gold minus Equity"], rows, bold_row=list(sensitivity.index).index(fee), dots=dots))
        st.html(S.note("The cost is proportional to the amount traded. A broker that charges a minimum per order would cost a small account more: "
                       f"the Gold portfolio placed {int(trading.loc['Gold', 'Orders'])} orders in this period."))
    with st.container(key="card_rules"):
        st.html(S.card_head("Does the rebalancing rule matter?", f"The Gold portfolio under four rules, at {fee} bp per dollar traded."))
        rows = [[label, f"{int(row['Trading dates'])}", S.usd(row["End value"]), S.pct(row["Volatility (%/yr)"]), S.pct(row["Max drawdown (%)"]),
                 f"{row['Largest drift (pp)']:.2f} points", S.usd(row["Total fees"], 2)] for label, row in rules.iterrows()]
        st.html(S.table(["Rule", "Trading dates", "Ending value of $10,000", "Volatility", "Largest drawdown", "Largest drift from target", "Trading costs"],
                        rows, bold_row=list(rules.index).index(rule)))
        spread = rules["End value"].max() / rules["End value"].min() - 1
        st.html(S.note(f"The highest ending value is <b>{spread:.1%}</b> above the lowest. Rebalancing keeps the risk at the agreed level: "
                       "the largest drift is the widest gap between a holding's weight and its target on any day."))

else:
    simulated = simulation(*args)
    with st.container(key="card_range"):
        short = " With so few months the range says little: choose a longer sample period." if n_months < 36 else ""
        st.html(S.card_head("Range of ten-year outcomes",
                            f"{E.N_SIMULATIONS:,} random ten-year sequences drawn from the {n_months} months of the sample, the same months for all three portfolios.{short}"))
        st.altair_chart(charts.outcome_ranges(simulated, E.INITIAL_INVESTMENT), theme=None)
        q = simulated.quantile([0.05, 0.25, 0.50, 0.75, 0.95])
        rows = [[label] + [S.usd(q.loc[level, n]) for n in PORTFOLIOS] for label, level in
                [("Weak outcome (5th percentile)", 0.05), ("25th percentile", 0.25), ("Median outcome", 0.50), ("75th percentile", 0.75), ("Strong outcome (95th percentile)", 0.95)]]
        rows.append(["Share of sequences ending below $10,000"] + [f"{(simulated[n] < E.INITIAL_INVESTMENT).mean():.1%}" for n in PORTFOLIOS])
        st.html(S.table(["Value of $10,000 after ten years"] + PORTFOLIOS, rows, bold_col=1, dots=dots))
        st.html(S.note("Thin bar: 5th to 95th percentile. Thick bar: 25th to 75th percentile. Dot: median. The vertical line marks the opening balance of $10,000. "
                       f"Gold ends above Equity in <b>{(simulated['Gold'] > simulated['Equity']).mean():.0%}</b> of the sequences. "
                       "The simulation only reshuffles the months of the chosen sample. It shows how wide the range is, and it is not a forecast."))

# ============================================================================ footer
st.html(f'<div class="footer">Data: Yahoo Finance (daily closes in USD, adjusted for splits and distributions), retrieved with yfinance. '
        f'Full sample {long_date(all_prices.index[0])} to {long_date(all_prices.index[-1])}, {len(all_prices):,} trading days. '
        'The calculations are the same as in the notebook.<br>Past performance does not predict future returns. Educational project, not investment advice.</div>')
