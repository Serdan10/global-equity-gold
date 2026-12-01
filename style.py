"""Look of the app: colour tokens, CSS and small HTML builders (cards, tables, the takeaway box)."""
from html import escape

BG, CARD, INK, INK_SOFT, MUTED, LINE = "#F5F4F0", "#FFFFFF", "#1F1F1F", "#5C5C61", "#86868B", "#E6E3DC"
MINUS = "−"

CSS = f"""
<style>
:root {{ --bg: {BG}; --card: {CARD}; --ink: {INK}; --ink-soft: {INK_SOFT}; --muted: {MUTED}; --line: {LINE}; }}
html, body, .stApp, .stApp * {{ font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; }}
.stApp {{ background: var(--bg); color: var(--ink); }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ max-width: 1180px; padding-top: 2.6rem; padding-bottom: 3rem; }}

/* header */
.eyebrow {{ font-size: 0.78rem; letter-spacing: 0.09em; text-transform: uppercase; color: var(--muted); font-weight: 600; margin-bottom: 0.5rem; }}
.title {{ font-size: 2.35rem; line-height: 1.12; font-weight: 700; letter-spacing: -0.01em; color: var(--ink); margin: 0 0 0.7rem 0; }}
.lede {{ font-size: 1.04rem; line-height: 1.5; color: var(--ink-soft); max-width: 46rem; margin: 0; }}
.links {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 1rem; }}
.links a {{ font-size: 0.86rem; color: var(--ink); text-decoration: none; border: 1px solid #CFCBC1; border-radius: 999px; padding: 0.28rem 0.85rem; background: transparent; }}
.links a:hover {{ background: var(--ink); color: #FFFFFF; border-color: var(--ink); }}

/* cards */
div[class*="st-key-card"] {{ background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 1.35rem 1.6rem 1.25rem 1.6rem; }}
.card-title {{ font-size: 1.32rem; font-weight: 700; color: var(--ink); margin: 0 0 0.2rem 0; letter-spacing: -0.005em; }}
.card-sub {{ font-size: 0.93rem; color: var(--ink-soft); margin: 0; line-height: 1.45; }}
.card-note {{ font-size: 0.93rem; color: var(--ink-soft); line-height: 1.5; margin: 0.2rem 0 0 0; }}
.card-note b {{ color: var(--ink); }}

/* controls */
div[class*="st-key-card_controls"] label p {{ font-size: 0.86rem; font-weight: 600; color: var(--ink-soft); }}
.alloc-label {{ font-size: 0.86rem; font-weight: 600; color: var(--ink-soft); margin-bottom: 0.5rem; }}
.alloc-bar {{ display: flex; gap: 2px; height: 14px; border-radius: 4px; overflow: hidden; }}
.alloc-bar span {{ display: block; height: 100%; }}
.alloc-key {{ display: flex; flex-wrap: wrap; gap: 0.2rem 1rem; margin-top: 0.5rem; font-size: 0.84rem; color: var(--ink-soft); }}
.alloc-key i {{ display: inline-block; width: 9px; height: 9px; border-radius: 2px; margin-right: 0.35rem; }}
.stButton button {{ border-radius: 999px; border: 1px solid #CFCBC1; background: transparent; color: var(--ink); font-weight: 600; font-size: 0.88rem; padding: 0.35rem 1.1rem; }}
.stButton button:hover {{ background: var(--ink); color: #FFFFFF; border-color: var(--ink); }}

/* segmented controls: rebalancing rule and section navigation */
button[data-variant="segmented_control"] {{ border-color: #CFCBC1 !important; background: transparent !important; padding-left: 0.8rem; padding-right: 0.8rem; }}
button[data-variant="segmented_control"] p {{ font-size: 0.9rem; color: var(--ink) !important; }}
button[data-variant="segmented_control"][aria-checked="true"] {{ background: var(--ink) !important; border-color: var(--ink) !important; }}
button[data-variant="segmented_control"][aria-checked="true"] p {{ color: #FFFFFF !important; font-weight: 600; }}
.st-key-rule [role="radiogroup"] {{ flex-wrap: wrap; overflow: visible; }}
.stButton button p {{ white-space: nowrap; }}
.st-key-section {{ margin-top: 0.5rem; width: 100%; }}
.st-key-section [role="radiogroup"] {{ gap: 0.45rem; flex-wrap: wrap; counter-reset: section; overflow: visible; }}
.st-key-section button[data-variant="segmented_control"] {{ border-radius: 999px !important; border: 1px solid transparent !important; padding: 0.42rem 1.05rem 0.42rem 0.5rem; min-height: 0; }}
.st-key-section button[data-variant="segmented_control"]:hover {{ border-color: #CFCBC1 !important; }}
.st-key-section button[data-variant="segmented_control"] p {{ font-size: 0.98rem; color: var(--ink-soft) !important; }}
.st-key-section button[data-variant="segmented_control"]::before {{ counter-increment: section; content: counter(section); display: inline-flex; align-items: center;
  justify-content: center; width: 1.45rem; height: 1.45rem; border-radius: 50%; background: var(--ink); color: #FFFFFF; font-size: 0.78rem; font-weight: 700; margin-right: 0.5rem; flex: none; }}
.st-key-section button[data-variant="segmented_control"][aria-checked="true"] {{ background: var(--ink) !important; border-color: var(--ink) !important; }}
.st-key-section button[data-variant="segmented_control"][aria-checked="true"] p {{ color: #FFFFFF !important; }}
.st-key-section button[data-variant="segmented_control"][aria-checked="true"]::before {{ background: #FFFFFF; color: var(--ink); }}

/* sentence that states the current settings */
.settings {{ font-size: 0.98rem; color: var(--ink-soft); margin: 0.35rem 0 0.1rem 0.15rem; line-height: 1.45; }}

/* takeaway box */
.takeaway {{ background: var(--ink); border-radius: 12px; padding: 1.25rem 1.6rem 1.35rem 1.6rem; }}
.takeaway .label {{ font-size: 0.78rem; letter-spacing: 0.1em; text-transform: uppercase; color: #D8D2C4; font-weight: 700; margin-bottom: 0.45rem; }}
.takeaway .text {{ font-size: 1.24rem; line-height: 1.38; font-weight: 700; color: #FFFFFF; margin: 0; max-width: 60rem; }}

/* key figures */
.kpis {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.8rem; }}
.kpi {{ background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 0.95rem 1.1rem 0.9rem 1.1rem; min-width: 0; }}
.kpi .k-label {{ font-size: 0.84rem; font-weight: 600; color: var(--ink-soft); }}
.kpi .k-value {{ font-size: 1.85rem; font-weight: 700; color: var(--ink); line-height: 1.2; margin: 0.15rem 0 0.25rem 0; font-variant-numeric: tabular-nums; letter-spacing: -0.01em; }}
.kpi .k-sub {{ font-size: 0.82rem; color: var(--muted); line-height: 1.45; font-variant-numeric: tabular-nums; }}
.kpis.three {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
.kpis.three .kpi {{ background: #FAF9F6; }}
@media (max-width: 900px) {{ .kpis, .kpis.three {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} .title {{ font-size: 1.9rem; }} }}

/* tables */
.tbl {{ width: 100%; border-collapse: collapse; font-size: 0.95rem; margin: 0.5rem 0 0.4rem 0; }}
.tbl th {{ text-align: right; font-weight: 600; color: var(--ink-soft); font-size: 0.84rem; padding: 0.55rem 0.7rem; border-top: 1px solid var(--line); border-bottom: 1px solid #D5D1C8; white-space: nowrap; }}
.tbl th:first-child, .tbl td:first-child {{ text-align: left; padding-left: 0.2rem; }}
.tbl td {{ text-align: right; padding: 0.62rem 0.7rem; border-bottom: 1px solid var(--line); color: var(--ink); font-variant-numeric: tabular-nums; }}
.tbl td:first-child {{ font-weight: 600; }}
.tbl td.hl, .tbl tr.hl td {{ font-weight: 700; }}
.tbl tr.hl td {{ background: #FAF9F6; }}
.tbl .dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 0.4rem; }}
.tbl-wrap {{ overflow-x: auto; }}

.footer {{ text-align: center; color: var(--muted); font-size: 0.86rem; line-height: 1.55; margin-top: 1.4rem; }}
</style>
"""


def header(eyebrow, title, lede, links):
    anchors = "".join(f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(text)}</a>' for text, url in links)
    return (f'<div class="eyebrow">{escape(eyebrow)}</div><h1 class="title">{escape(title)}</h1>'
            f'<p class="lede">{escape(lede)}</p><div class="links">{anchors}</div>')


def card_head(title, sub=None):
    return f'<div class="card-title">{escape(title)}</div>' + (f'<p class="card-sub">{sub}</p>' if sub else "")


def note(html):
    return f'<p class="card-note">{html}</p>'


def takeaway(label, text):
    return f'<div class="takeaway"><div class="label">{escape(label)}</div><p class="text">{escape(text)}</p></div>'


def kpis(items, three=False):
    """items: list of (label, value, [sub lines])."""
    cells = "".join(f'<div class="kpi"><div class="k-label">{escape(label)}</div><div class="k-value">{escape(value)}</div>'
                    f'<div class="k-sub">{"<br>".join(escape(s) for s in subs)}</div></div>' for label, value, subs in items)
    return f'<div class="kpis{" three" if three else ""}">{cells}</div>'


def table(columns, rows, bold_col=None, bold_row=None, dots=None):
    """columns: header labels; rows: lists of cell strings; dots: {column label: colour} for a colour key in the header."""
    dots = dots or {}
    head = "".join(f'<th>{f"<span class=dot style=background:{dots[c]}></span>" if c in dots else ""}{escape(c)}</th>' for c in columns)
    body = ""
    for i, row in enumerate(rows):
        cells = "".join(f'<td{" class=hl" if j == bold_col else ""}>{escape(str(v))}</td>' for j, v in enumerate(row))
        body += f'<tr{" class=hl" if i == bold_row else ""}>{cells}</tr>'
    return f'<div class="tbl-wrap"><table class="tbl"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def allocation(label, parts):
    """parts: list of (name, weight in %, colour)."""
    shown = [(n, w, c) for n, w, c in parts if w > 0]
    bar = "".join(f'<span style="width:{w}%;background:{c}" title="{escape(n)} ${w:g}"></span>' for n, w, c in shown)
    key = "".join(f'<span><i style="background:{c}"></i>{escape(n)} ${w:g}</span>' for n, w, c in shown)
    return f'<div class="alloc-label">{escape(label)}</div><div class="alloc-bar">{bar}</div><div class="alloc-key">{key}</div>'


# ---------------- number formats ----------------
def usd(v, decimals=0):
    return f"{MINUS if v < 0 else ''}${abs(v):,.{decimals}f}"


def pct(v, decimals=2, sign=False):
    if v != v:
        return "–"
    v = round(v, decimals) + 0.0                      # avoids "-0.00"
    s = f"{abs(v):.{decimals}f}%"
    return (MINUS if v < 0 else ("+" if sign else "")) + s


def num(v, decimals=2, sign=False):
    if v != v:
        return "–"
    v = round(v, decimals) + 0.0
    return (MINUS if v < 0 else ("+" if sign else "")) + f"{abs(v):.{decimals}f}"
