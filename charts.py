"""Altair charts of the app. Every function takes plain DataFrames and returns a chart."""
import altair as alt
import pandas as pd

alt.data_transformers.disable_max_rows()

# Portfolio colours: the same in the app, the notebook and the prospectus.
COLORS = {"Gold": "#C9A227", "Equity": "#2A5A9C", "Treasury": "#2F9E77"}
INK, INK_SOFT, MUTED, GRID, NEUTRAL = "#1F1F1F", "#5C5C61", "#86868B", "#ECEAE4", "#A9A9AE"
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"


def _finish(chart, height):
    return (chart.properties(height=height, width="container")
            .configure(font=FONT, background="transparent")
            .configure_view(stroke=None)
            .configure_axis(labelColor=INK_SOFT, titleColor=INK_SOFT, labelFontSize=12, titleFontSize=12, titleFontWeight="normal",
                            gridColor=GRID, domainColor="#D9D6CE", tickColor="#D9D6CE", labelPadding=6, titlePadding=10)
            .configure_legend(labelColor=INK, labelFontSize=13, title=None, orient="top", direction="horizontal",
                              symbolStrokeWidth=3, symbolSize=260, padding=0, offset=10, columnPadding=18))


def _color(names):
    return alt.Color("Series:N", sort=list(names), scale=alt.Scale(domain=list(names), range=[COLORS[n] for n in names]),
                     legend=alt.Legend(symbolType="stroke") if len(names) > 1 else None)


def lines(wide, y_title, number_format, height=340, reference=None, stroke_width=2.0, zero=False, axis_format=None):
    """Line chart of the columns of `wide` (index: dates) with a crosshair and one tooltip for all series."""
    names = list(wide.columns)
    data = wide.rename_axis("Date").reset_index()
    long = data.melt("Date", var_name="Series", value_name="Value")
    x = alt.X("Date:T", title=None, axis=alt.Axis(format="%Y", grid=False, tickCount={"interval": "year", "step": 1 if len(wide) < 1600 else 2}))
    hover = alt.selection_point(fields=["Date"], nearest=True, on="pointerover", clear="pointerout", empty=False)

    layers = []
    if reference is not None:
        layers.append(alt.Chart(pd.DataFrame({"y": [reference]})).mark_rule(color=MUTED, strokeWidth=1).encode(y="y:Q"))
    line = alt.Chart(long).mark_line(strokeWidth=stroke_width, strokeJoin="round", strokeCap="round").encode(
        x=x, y=alt.Y("Value:Q", title=y_title, scale=alt.Scale(zero=zero), axis=alt.Axis(format=axis_format or number_format, tickCount=6)),
        color=_color(names))
    layers.append(line)
    layers.append(alt.Chart(long).mark_point(size=70, filled=True, opacity=1, stroke="#FFFFFF", strokeWidth=2).encode(
        x="Date:T", y="Value:Q", color=_color(names)).transform_filter(hover))
    layers.append(alt.Chart(data).mark_rule(color=MUTED, strokeWidth=1).encode(
        x="Date:T", opacity=alt.condition(hover, alt.value(0.7), alt.value(0)),
        tooltip=[alt.Tooltip("Date:T", title="Date", format="%d %b %Y")] + [alt.Tooltip(f"{n}:Q", format=number_format) for n in names],
    ).add_params(hover))
    return _finish(alt.layer(*layers), height)


def year_differences(returns, first="Gold", second="Equity", height=300):
    """Bars of the return difference between two portfolios in each calendar year, in percentage points."""
    data = returns.rename_axis("Year").reset_index()
    data["Difference"] = data[first] - data[second]
    data["Lead"] = data["Difference"].map(lambda d: f"{first} ahead" if d >= 0 else f"{second} ahead")
    data["Label"] = data["Difference"].map(lambda d: f"{d:+.1f}".replace("-", "−"))
    base = alt.Chart(data).encode(x=alt.X("Year:O", title=None, axis=alt.Axis(labelAngle=0, grid=False, ticks=False, domain=False)))
    bars = base.mark_bar(size=22, cornerRadiusEnd=4).encode(
        y=alt.Y("Difference:Q", title=f"{first} minus {second} (percentage points)", axis=alt.Axis(format="+.0f", tickCount=6)),
        color=alt.Color("Lead:N", scale=alt.Scale(domain=[f"{first} ahead", f"{second} ahead"], range=[COLORS[first], NEUTRAL]),
                        legend=alt.Legend(symbolType="square", symbolSize=140, symbolStrokeWidth=0)),
        tooltip=[alt.Tooltip("Year:O")] + [alt.Tooltip(f"{n}:Q", format=".2f", title=f"{n} return (%)") for n in returns.columns]
        + [alt.Tooltip("Difference:Q", format="+.2f", title="Difference (pp)")])
    up = base.transform_filter("datum.Difference >= 0").mark_text(dy=-8, color=INK, fontSize=11.5).encode(y="Difference:Q", text="Label:N")
    down = base.transform_filter("datum.Difference < 0").mark_text(dy=10, color=INK, fontSize=11.5).encode(y="Difference:Q", text="Label:N")
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=INK_SOFT, strokeWidth=1).encode(y="y:Q")
    return _finish(alt.layer(bars, zero, up, down), height)


def worst_months(worst, height=360):
    """Dot plot: return of each portfolio in the worst months of the benchmark."""
    names = list(worst.columns)
    data = worst.copy()
    data["Month"] = data.index.strftime("%b %Y")
    order = list(data["Month"])
    long = data.melt("Month", var_name="Series", value_name="Return")
    span = alt.Chart(long).mark_rule(color=GRID, strokeWidth=2).encode(
        y=alt.Y("Month:N", sort=order, title=None, axis=alt.Axis(grid=False, ticks=False, domain=False)),
        x=alt.X("min(Return):Q", title="Return in the month (%)", scale=alt.Scale(zero=True), axis=alt.Axis(format=".0f", tickMinStep=1)),
        x2="max(Return):Q")
    dots = alt.Chart(long).mark_point(size=110, filled=True, opacity=1, stroke="#FFFFFF", strokeWidth=2).encode(
        y=alt.Y("Month:N", sort=order), x="Return:Q",
        color=alt.Color("Series:N", sort=names, scale=alt.Scale(domain=names, range=[COLORS[n] for n in names]),
                        legend=alt.Legend(symbolType="circle", symbolSize=130, symbolStrokeWidth=0)),
        tooltip=[alt.Tooltip("Month:N"), alt.Tooltip("Series:N", title="Portfolio"), alt.Tooltip("Return:Q", format=".2f", title="Return (%)")])
    return _finish(alt.layer(span, dots), height)


def outcome_ranges(simulated, opening, height=230):
    """For each portfolio: the 5th to 95th percentile (thin), the 25th to 75th (thick) and the median (dot)."""
    names = list(simulated.columns)
    q = simulated.quantile([0.05, 0.25, 0.50, 0.75, 0.95]).T
    q.columns = ["p5", "p25", "p50", "p75", "p95"]
    data = q.rename_axis("Series").reset_index()
    data["Label"] = data["p50"].map(lambda v: f"${v:,.0f}")
    y = alt.Y("Series:N", sort=names, title=None, axis=alt.Axis(grid=False, ticks=False, domain=False, labelFontSize=13, labelColor=INK))
    color = alt.Color("Series:N", sort=names, scale=alt.Scale(domain=names, range=[COLORS[n] for n in names]), legend=None)
    tips = [alt.Tooltip("Series:N", title="Portfolio"), alt.Tooltip("p5:Q", format="$,.0f", title="5th percentile"),
            alt.Tooltip("p25:Q", format="$,.0f", title="25th percentile"), alt.Tooltip("p50:Q", format="$,.0f", title="Median"),
            alt.Tooltip("p75:Q", format="$,.0f", title="75th percentile"), alt.Tooltip("p95:Q", format="$,.0f", title="95th percentile")]
    base = alt.Chart(data)
    wide = base.mark_bar(size=6, opacity=0.35, cornerRadius=3).encode(
        y=y, x=alt.X("p5:Q", title="Value of $10,000 after ten years", scale=alt.Scale(zero=True), axis=alt.Axis(format="$,.0f", tickCount=6)),
        x2="p95:Q", color=color, tooltip=tips)
    box = base.mark_bar(size=18, cornerRadius=4).encode(y=y, x="p25:Q", x2="p75:Q", color=color, tooltip=tips)
    median = base.mark_point(size=120, filled=True, color=INK, opacity=1, stroke="#FFFFFF", strokeWidth=2).encode(y=y, x="p50:Q", tooltip=tips)
    label = base.mark_text(dy=-20, color=INK, fontSize=12).encode(y=y, x="p50:Q", text="Label:N")
    start = alt.Chart(pd.DataFrame({"x": [opening]})).mark_rule(color=INK_SOFT, strokeWidth=1).encode(x="x:Q")
    return _finish(alt.layer(start, wide, box, median, label), height)
