"""Design system + shared building blocks: database, toolbar header, KPI strip, chart surfaces, trust label, chart theme.
Look: zinc neutrals, one indigo accent, 1px hairlines, no shadows, 20px padding / 16px gaps everywhere."""
import os, duckdb, streamlit as st, plotly.io as pio, plotly.graph_objects as go

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(HERE, "data", "app.duckdb")

# ---------------------------------------------------------------- palette (zinc + one accent)
Z50, Z100, Z200, Z300, Z400, Z500, Z600, Z700, Z900, Z950 = ("#FAFAFA", "#F4F4F5", "#E4E4E7", "#D4D4D8", "#A1A1AA",
                                                              "#71717A", "#52525B", "#3F3F46", "#18181B", "#09090B")
ACCENT, ACCENT_SOFT = "#4F46E5", "#C7D2FE"
# names used across pages/charts, remapped onto the new palette
NAVY, INK, BLUE, SKY = Z900, Z900, ACCENT, ACCENT_SOFT
CORAL, TEAL, AMBER = "#F06A55", "#10B981", "#F59E0B"
MUTED, LINE, BG = Z500, Z200, Z50
GREY, GREEN, RED, ORANGE = Z300, TEAL, "#E5484D", AMBER

pio.templates["app"] = go.layout.Template(layout=dict(
    font=dict(family="Inter, -apple-system, Segoe UI, sans-serif", size=12, color=Z700),
    colorway=[ACCENT, Z400, CORAL, TEAL, AMBER, ACCENT_SOFT],
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(gridcolor=Z100, zeroline=False, linecolor=Z200, showline=False, ticks="", tickfont=dict(color=Z400, size=11),
               title=dict(font=dict(color=Z500, size=12))),
    yaxis=dict(gridcolor=Z100, zeroline=False, linecolor=Z200, showline=False, ticks="", tickfont=dict(color=Z500, size=11),
               title=dict(font=dict(color=Z500, size=12))),
    polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(gridcolor=Z100, linecolor=Z200, tickfont=dict(color=Z400, size=10)),
               angularaxis=dict(gridcolor=Z100, linecolor=Z200, tickfont=dict(color=Z700, size=11))),
    legend=dict(font=dict(color=Z500, size=11)),
    hoverlabel=dict(bgcolor="white", bordercolor=Z200, font=dict(color=Z900, family="Inter", size=12)),
    title=dict(font=dict(size=13, color=Z900)),
))
pio.templates.default = "app"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root {{ --pad: 20px; --gap: 16px; --r: 10px; --hair: 1px solid rgba(228,228,231,.8); }}
html, body, [class*="css"], .stApp, button, input, textarea {{ font-family: Inter, -apple-system, 'Segoe UI', sans-serif !important; }}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{ background: {Z50} !important; color: {Z900}; }}
#MainMenu, footer, [data-testid="stMainMenu"], [data-testid="stAppDeployButton"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {{ display:none !important; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ max-width: 1240px; padding-top: 1.6rem; padding-bottom: 3rem; }}
[data-testid="stVerticalBlock"] {{ gap: var(--gap); }}
[data-testid="stHorizontalBlock"] {{ gap: var(--gap); }}
h1, h2, h3, h4 {{ color: {Z900}; letter-spacing: -0.02em; font-weight: 600 !important; }}
h3 {{ font-size: 1.05rem !important; }}
p, li {{ color: {Z700}; }}
[data-testid="stCaptionContainer"], .stCaption {{ color: {Z500} !important; font-size: 12.5px !important; }}

/* sidebar: light, hairline */
section[data-testid="stSidebar"] {{ background: {Z50}; border-right: var(--hair); }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{ border-radius: 6px; margin: 1px 0; padding: 4px 8px; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span {{ color: {Z600}; font-size: 13.5px; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {{ background: {Z100}; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{ background: {Z200}; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span {{ color: {Z900}; font-weight: 600; }}
[data-testid="stNavSectionHeader"] {{ color: {Z400} !important; text-transform: uppercase; letter-spacing: .08em; font-size: 11px !important; font-weight: 600; }}
.src-h {{ color: {Z400}; text-transform: uppercase; letter-spacing: .08em; font-size: 11px; font-weight: 600; margin: 8px 0 4px; }}
.src {{ font-size: 12.5px; color: {Z500}; padding: 5px 0; display:flex; gap:8px; align-items:baseline; }}
.src b {{ color: {Z900}; font-weight: 500; }} .src i {{ width:6px; height:6px; border-radius:50%; background:{TEAL}; display:inline-block; flex: none; }}

/* toolbar header */
.tb-title {{ font-size: 22px; font-weight: 600; color: {Z950}; letter-spacing: -0.025em; line-height: 1.25; }}
.tb-sub {{ font-size: 13px; color: {Z500}; margin-top: 2px; }}
.tb-chip {{ font-size: 12.5px !important; display:inline-flex; align-items:center; gap:6px; height: 32px; padding: 0 10px; border: var(--hair); border-radius: 8px; background: white; font-size: 13px; color: {Z700}; white-space: nowrap; }}
.tb-chip b {{ color: {Z400}; font-weight: 500; }}
.tb-rule {{ height: 1px; background: rgba(228,228,231,.8); margin: 4px 0 4px; }}

[data-testid="stButtonGroup"] {{ justify-content: flex-end; }}
[data-testid="stButtonGroup"] button {{ font-size: 12.5px; padding: 4px 10px; min-height: 32px; white-space: nowrap; }}
/* KPI strip: one surface, hairline dividers */
.kpis {{ display:grid; grid-template-columns: repeat(var(--n), 1fr); background: white; border: var(--hair); border-radius: var(--r); overflow: hidden; }}
.kpi {{ padding: var(--pad); border-left: var(--hair); min-width: 0; }} .kpi:first-child {{ border-left: none; }}
.kpi .l {{ font-size: 12.5px; color: {Z500}; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.kpi .v {{ font-size: 34px; font-weight: 600; color: {Z950}; letter-spacing: -0.035em; line-height: 1.15; margin-top: 6px; font-variant-numeric: tabular-nums; }}
.kpi .d {{ font-size: 12px; color: {Z500}; margin-top: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.kpi .d::before {{ content: ""; display:inline-block; width:6px; height:6px; border-radius:50%; margin-right:6px; background: {Z300}; vertical-align: 1px; }}
.kpi .d.good::before {{ background: {TEAL}; }} .kpi .d.bad::before {{ background: {RED}; }}

/* surfaces */
[data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stVerticalBlock"][class*="border"] {{ border-radius: var(--r) !important; border: var(--hair) !important; background: white; box-shadow: none !important; }}
[data-testid="stVerticalBlockBorderWrapper"] > div {{ padding: calc(var(--pad) - 4px); }}
.ctitle {{ font-weight: 600; color: {Z900}; font-size: 14px; letter-spacing: -0.01em; }}
.cinsight {{ color: {Z500}; font-size: 13px; margin: 2px 0 4px 0; line-height: 1.5; }}
.cinsight b {{ color: {Z900}; font-weight: 600; }}
.insight {{ font-size: 15px; font-weight: 500; color: {Z900}; margin: 0 0 4px 0; }}
.card {{ background:white; border: var(--hair); border-radius: var(--r); padding: var(--pad); height: 100%; }}
.card h4 {{ margin: 0 0 6px 0; font-size: 14px; font-weight: 600; color: {Z900}; }}
.card p {{ margin: 0; color: {Z500}; font-size: 13px; line-height: 1.5; }}
.card .tag {{ font-size: 11px; font-weight: 600; letter-spacing:.06em; text-transform: uppercase; color: {Z400}; margin-bottom: 8px; }}

/* section labels (quiet) */
.section {{ margin: 12px 0 0 0; }}
.section .t {{ font-size: 15px; font-weight: 600; color: {Z900}; letter-spacing: -0.01em; }}
.section .d {{ font-size: 13px; color: {Z500}; margin-top: 2px; }}

/* trust label: quiet inline text + tooltip */
.trust {{ display:flex; align-items:center; margin: 2px 0 0 0; font-size: 12px; color: {Z500}; }}
.pill {{ display:inline-flex; align-items:center; gap:6px; font-size: 12px; color: {Z500}; }}
.pill .dot {{ width:6px; height:6px; border-radius:50%; background: var(--c); }}
.tip {{ position: relative; cursor: help; }}
.tip .tiptext {{ visibility: hidden; opacity: 0; position: absolute; bottom: 140%; left: 0; width: 280px; background: {Z900}; color: {Z100}; font-weight: 400;
  padding: 10px 12px; border-radius: 8px; font-size: 12px; line-height: 1.45; z-index: 50; transition: opacity .12s; }}
.tip:hover .tiptext {{ visibility: visible; opacity: 1; }}
.todo {{ display:flex; gap:12px; padding: 12px 0; border-bottom: var(--hair); }} .todo:last-child {{ border-bottom: none; }}
.todo .n {{ min-width: 22px; height: 22px; border-radius: 6px; background: {Z100}; color: {Z600}; font-weight: 600; display:flex; align-items:center; justify-content:center; font-size: 12px; }}
.todo .t {{ font-weight: 600; color: {Z900}; font-size: 13.5px; }} .todo .d {{ color: {Z500}; font-size: 13px; margin-top: 2px; line-height: 1.45; }}

/* widgets */
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {{ border-radius: 8px; font-weight: 500; font-size: 13.5px; border: var(--hair); box-shadow: none; }}
.stButton button[kind="primary"], [data-testid="stFormSubmitButton"] button[kind="primary"] {{ background: {Z900}; border-color: {Z900}; color: white; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 20px; border-bottom: var(--hair); }}
.stTabs [data-baseweb="tab"] {{ padding: 8px 0; height: auto; font-weight: 500; font-size: 13.5px; color: {Z500}; background: transparent; }}
.stTabs [aria-selected="true"] {{ color: {Z900} !important; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: {Z900}; height: 2px; }} .stTabs [data-baseweb="tab-border"] {{ display:none; }}
[data-testid="stDataFrame"] {{ border: var(--hair); border-radius: 8px; overflow: hidden; }}
[data-testid="stMetric"] {{ background:white; border: var(--hair); border-radius: var(--r); padding: var(--pad); }}
[data-testid="stMetricValue"] {{ letter-spacing: -0.03em; font-weight: 600; }}
[data-testid="stMetricLabel"] p {{ color: {Z500}; font-size: 12.5px; }}
[data-testid="stExpander"] details {{ border-radius: var(--r); border: var(--hair); background: white; }}
[data-testid="stFileUploaderDropzone"] {{ background: {Z50}; border: 1px dashed {Z300}; border-radius: var(--r); }}
[data-baseweb="select"] > div, [data-baseweb="input"] > div {{ border-radius: 8px; border-color: rgba(228,228,231,.9); }}
[data-testid="stAlert"] {{ border-radius: var(--r); }}
/* redesign: step header, takeaway titles, visible trust labels, tiles */
.hd {{ margin-bottom: 8px; }}
.stepno {{ font-size: 13px; font-weight: 600; color: {ACCENT}; margin-bottom: 4px; }}
.tb-title {{ font-size: 28px !important; font-weight: 700 !important; }}
.tb-sub {{ font-size: 15px !important; margin-top: 6px !important; max-width: 760px; }}
.take {{ font-weight: 600; color: {Z900}; font-size: 16px; letter-spacing: -0.01em; line-height: 1.35; }}
.trust {{ flex-wrap: wrap; gap: 4px 10px; padding-top: 8px; border-top: 1px solid {Z100}; font-size: 12.5px; }}
.trust .tl {{ display:inline-flex; align-items:center; gap:6px; font-weight:600; color:{Z900}; }}
.trust .tl i {{ width:8px; height:8px; border-radius:50%; background: var(--c); }}
.tiles {{ display:grid; grid-template-columns: repeat(var(--n), 1fr); gap: 16px; }}
.tile {{ background:white; border: var(--hair); border-radius: var(--r); padding: 18px 20px; }}
.tile .v {{ font-size: 34px; font-weight: 700; letter-spacing: -0.035em; color: {Z950}; }}
.tile .l {{ font-size: 14px; color: {Z500}; margin-top: 2px; }}
.tile.bad .v {{ color: {RED}; }} .tile.good .v {{ color: {ACCENT}; }}
.trap .tag {{ color: {RED} !important; }} .trap .fix {{ color: {ACCENT} !important; font-weight: 500; margin-top: 8px !important; }}
.li {{ display:flex; gap:12px; align-items: baseline; padding: 8px 0; border-top: 1px solid {Z100}; font-size: 14px; color: {Z600}; }}
.li .st {{ font-size: 11.5px; font-weight: 600; width: 64px; flex: none; color: {Z500}; }} .li .st.ok {{ color: {TEAL}; }} .li b {{ color: {Z900}; font-weight: 600; }}
.rank .row {{ display:grid; grid-template-columns: 140px 1fr 46px; gap: 10px; align-items:center; padding: 7px 0; font-size: 14px; color: {Z900}; }}
.rank .bar {{ height: 8px; background: {Z100}; border-radius: 4px; overflow: hidden; }} .rank .bar i {{ display:block; height:100%; background: {ACCENT}; }}
.rank b {{ text-align: right; }}
.badge {{ font-size: 11.5px; font-weight: 600; padding: 2px 9px; border-radius: 99px; background: {Z100}; color: {Z600}; margin-left: 8px; }}
.todo .n {{ background: #EEF2FF !important; color: {ACCENT} !important; }}
</style>
"""


@st.cache_resource
def get_con():
    return duckdb.connect(DB, read_only=True)


@st.cache_data
def q(sql: str):
    return get_con().sql(sql).df()


def kpis() -> dict:
    d = q("select * from kpis").iloc[0].to_dict()
    ints = {"homes_total", "homes_viewing", "homes_no_viewing", "ep1_any", "ep1_real", "exposed", "matched_n"}
    return {k: (int(v) if k in ints else float(v)) for k, v in d.items()}


def setup(title: str = "", icon: str = ""):
    st.markdown(CSS, unsafe_allow_html=True)


STEPS = [("views/1_Understand.py", "What's wrong with the data"), ("views/3_Discover.py", "The honest answer"),
         ("views/7_Web.py", "Where the next fans are"), ("views/2_Add_data.py", "Try your own file")]


def step_header(step: int, title: str, sub: str = ""):
    """Step n of 4, the page's takeaway as its title, one line under it. No toolbar, no chips."""
    eyebrow = f'<div class="stepno">Step {step} of 4</div>' if step else ""
    st.markdown(f'<div class="hd">{eyebrow}<div class="tb-title">{title}</div>' + (f'<div class="tb-sub">{sub}</div>' if sub else "") + "</div>",
                unsafe_allow_html=True)


def dash_header(title: str, sub: str = "", controls: bool = False):
    step_header(0, title, sub)


page_header = lambda eyebrow, title, sub="": step_header(0, title, sub)


def next_step(step: int):
    if step < len(STEPS):
        path, label = STEPS[step]
        st.page_link(path, label=f"Next: {label}", icon=":material/arrow_forward:")
    else:
        st.page_link("views/0_Dashboard.py", label="Back to the overview", icon=":material/arrow_back:")


def stats(items, accent_first=False):
    """items: list of (value, label, caption) -> same look as the KPI strip"""
    kpi_row([(l, v, c, "") for v, l, c in items])


def section(n: str, title: str, desc: str = ""):
    st.markdown(f'<div class="section"><div class="t">{title}</div>' + (f'<div class="d">{desc}</div>' if desc else "") + "</div>",
                unsafe_allow_html=True)


def card(tag: str, title: str, text: str):
    return f'<div class="card"><div class="tag">{tag}</div><h4>{title}</h4><p>{text}</p></div>'


def headline(text: str):
    st.markdown(f'<div class="insight">{text}</div>', unsafe_allow_html=True)


TRUST_WORDS = {"High": ("Reliable", TEAL), "Medium": ("Rough estimate", AMBER), "Low": ("Misleading", RED)}


def trust_label(confidence: str, n_homes: int | None, caveat: str):
    """Visible, in plain words: Reliable / Rough estimate / Misleading, how many homes, and what the data misses."""
    word, color = TRUST_WORDS[confidence]
    n = f"<span>based on {n_homes:,} homes</span>" if n_homes else ""
    st.markdown(f'<div class="trust"><span class="tl" style="--c:{color}"><i></i>{word}</span>{n}<span class="cav">· {caveat}</span></div>',
                unsafe_allow_html=True)


def kpi_row(items):
    """items: (label, value, delta_text, kind) kind in '', 'good', 'bad'"""
    tiles = "".join(f'<div class="kpi"><div class="l">{l}</div><div class="v">{v}</div>' + (f'<div class="d {kd}">{d}</div>' if d else "") + "</div>"
                    for l, v, d, kd in items)
    st.markdown(f'<div class="kpis" style="--n:{len(items)}">{tiles}</div>', unsafe_allow_html=True)


def tiles(items):
    """Big-number tiles: (value, label, kind) kind in '', 'good' (blue), 'bad' (red)."""
    st.markdown('<div class="tiles" style="--n:%d">' % len(items) + "".join(
        f'<div class="tile {k}"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l, k in items) + "</div>", unsafe_allow_html=True)


def chart_card(what: str, built, height=320, key=None):
    """The chart's takeaway is the title; `what` is one grey line saying what the chart shows."""
    fig, takeaway, (conf, n, cav) = built
    with st.container(border=True):
        st.markdown(f'<div class="take">{takeaway}</div>' + (f'<div class="cinsight">{what}</div>' if what else ""), unsafe_allow_html=True)
        st.plotly_chart(style(fig, height), width="stretch", config={"displayModeBar": False}, key=key)
        trust_label(conf, n, cav)


def style(fig, height=420):
    fig.update_layout(height=height, margin=dict(l=4, r=4, t=8, b=4), legend=dict(orientation="h", y=-0.16, x=0))
    return fig
