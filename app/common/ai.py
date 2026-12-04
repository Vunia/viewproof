"""Ask Claude about the campaign data. Two ways to reach Claude, picked automatically:
1. An API key: set ANTHROPIC_API_KEY before starting the app.
2. Otherwise, Claude Code on this laptop (`claude -p`), using whoever is logged in to Claude Code.
Claude only sees a short summary of the numbers below, never the raw household data. Every question is logged."""
import os, json, shutil, subprocess, tempfile, datetime as dt
from common.ui import q, kpis
from common import store

MODEL = "claude-opus-5-5"
LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ai_questions.log")

SYSTEM = """You are the analyst inside Viewproof, a TV data dashboard for marketers who don't read data.
Answer ONLY from the campaign facts given in the message. If the facts don't contain the answer, say so plainly and suggest which data would answer it.
Write for a non-technical marketer: 2-5 short sentences, plain words, real numbers from the facts, no jargon, no markdown headings.
Real viewers = watched 5+ minutes. Say "link" not "cause" unless the facts show a matched comparison.
End with one line starting "Confidence:" (High/Medium/Low) and a few words on what the data misses."""


def facts() -> str:
    k = kpis()
    parts = {
        "headline": {"homes_in_panel": k["homes_total"], "homes_with_viewing": k["homes_viewing"], "saw_harbor_ad": k["exposed"],
                     "harbor_ep1_any_viewing": k["ep1_any"], "harbor_ep1_real_viewers_5min": k["ep1_real"],
                     "pct_ep1_viewers_under_1min": round(k["ep1_under_1min_pct"], 1),
                     "raw_ad_effect_x": round(k["raw_ratio_real"], 1), "matched_ad_effect_x": round(k["matched_ratio_real"], 2),
                     "pct_ep1_real_viewers_back_for_ep2": round(k["returned_pct"], 1),
                     "ad_homes_watched_x_more_tv_before_ads": round(k["ex_pre_hours_ratio"], 1)},
        "episodes": q("select * from episodes").to_dict("records"),
        "funnel": q("select view, label, homes from funnel order by view, step").to_dict("records"),
        "where_harbor_fans_come_from_lift": q("select title, network, round(pct_of_fans,1) pct_of_fans, round(pct_of_all,1) pct_of_all, round(lift,1) lift from spider order by lift desc limit 12").to_dict("records"),
        "tune_in_by_show_where_ad_was_seen_pct": q("select \"show\", hh as homes, tune5 as pct_real_viewers from ad_context").to_dict("records"),
        "tune_in_by_demographic_group_pct": q("select dimension, \"group\", hh as homes, tune5 as pct_real_viewers from demo_tunein").to_dict("records"),
        "prediction_test": q("select model, round(auc,2) score_0_5_is_coin_flip, round(top10_capture,1) pct_fans_found_in_top10pct from race_scores").to_dict("records"),
        "placebo_checks_matched_ratio": q("select outcome, round(ratio,2) ratio from placebos").to_dict("records"),
        "who_ads_missed_by_viewing_style": q("select band, homes, round(saw_ad,1) pct_saw_ad, round(share_of_fans,1) pct_of_real_viewers from missed").to_dict("records"),
        "viewing_taste_pattern": q("select taste, homes, round(rate,2) pct_real_viewers from patterns").to_dict("records"),
        "data_traps": [f"{k['ep1_under_1min_pct']:.0f}% of Night Harbor 'viewers' watched under 1 minute", "episodes 2-3 had no episode number (matched by title+date)",
                       "'Unknown' is the biggest streaming app", f"{k['homes_no_viewing']:,} homes have no viewing",
                       f"{int(q('select size_10_plus from household_flags').iloc[0, 0]):,} homes list 10+ people",
                       "timestamps are UTC", f"data is fully synthetic (invented networks and shows), {k['homes_total']:,} homes, Apr-Jun 2025"],
        "uploaded_files": [{"name": d["name"], "kind": d["kind"], "rows": d["rows"], "columns": d.get("columns")} for d in store.list_datasets()],
    }
    return json.dumps(parts, default=str)


def backend() -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "api"
    if shutil.which("claude"):
        return "claude-code"
    return "none"


def _ask_api(question: str, data: str) -> str:
    import anthropic
    client = anthropic.Anthropic()
    r = client.beta.messages.create(
        model=MODEL, max_tokens=2000, system=SYSTEM,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        messages=[{"role": "user", "content": f"Campaign facts (JSON):\n{data}\n\nQuestion: {question}"}],
    )
    if r.stop_reason == "refusal":
        return "Claude declined to answer this question."
    return "".join(b.text for b in r.content if b.type == "text").strip()


def _ask_claude_code(question: str, data: str) -> str:
    # Run in an empty folder with only project settings, no tools and no MCP servers, so no hooks or files are touched.
    with tempfile.TemporaryDirectory() as tmp:
        out = subprocess.run(
            [shutil.which("claude"), "-p", "--model", "opus", "--tools", "", "--strict-mcp-config", "--setting-sources", "project",
             "--no-session-persistence", "--output-format", "json", "--system-prompt", SYSTEM,
             f"Campaign facts (JSON):\n{data}\n\nQuestion: {question}"],
            cwd=tmp, capture_output=True, text=True, timeout=180)
    if out.returncode != 0:
        raise RuntimeError((out.stderr or out.stdout)[-400:])
    res = json.loads(out.stdout)
    if res.get("is_error"):
        raise RuntimeError(str(res.get("result"))[:400])
    return res.get("result", "").strip()


def ask(question: str) -> tuple[str, str]:
    """Returns (answer, who answered)."""
    data = facts()
    b = backend()
    if b == "api":
        ans, who = _ask_api(question, data), f"Claude API ({MODEL})"
    elif b == "claude-code":
        ans, who = _ask_claude_code(question, data), "Claude Code on this laptop"
    else:
        raise RuntimeError("No Claude connection: set ANTHROPIC_API_KEY or install and log in to Claude Code.")
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"when": dt.datetime.now().isoformat(timespec="seconds"), "who": who, "question": question, "answer": ans}) + "\n")
    return ans, who
