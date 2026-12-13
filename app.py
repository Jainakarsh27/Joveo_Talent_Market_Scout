"""TalentSignal — Enterprise Talent Market Intelligence UI for Joveo."""

import json
import uuid
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from langgraph.types import Command

from talent_scout.graph import build_graph
from talent_scout.models import MarketBrief, brief_to_markdown

st.set_page_config(
    page_title="TalentSignal · AI Talent Market Intelligence",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Design System: Midnight #10182C | Slate #202D49 | Violet #7667E8 | Teal #35C9BB | Amber #F4B86A
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    #MainMenu, footer, header[data-testid="stHeader"] {
        visibility: hidden;
        height: 0;
    }
    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 3rem !important;
        max-width: 1240px;
    }
    section[data-testid="stSidebar"] {
        background-color: #0B1120 !important;
        border-right: 1px solid #1E2942;
    }
    /* Primary & Secondary Buttons */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #7667E8 0%, #5B4AD1 100%) !important;
        border: 1px solid #8B7FF0 !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button[kind="primary"]:hover {
        box-shadow: 0 4px 18px rgba(118, 103, 232, 0.45) !important;
        transform: translateY(-1px);
    }
    .stButton > button[kind="secondary"] {
        background-color: #161F38 !important;
        border: 1px solid #2A385C !important;
        border-radius: 10px !important;
        color: #E2E8F0 !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button[kind="secondary"]:hover {
        border-color: #7667E8 !important;
        color: #FFFFFF !important;
    }
    /* Hero Banner */
    .ts-hero {
        background: radial-gradient(circle at top right, rgba(118, 103, 232, 0.22), transparent 45%),
                    linear-gradient(135deg, #131C33 0%, #1C2744 65%, #222352 100%);
        border: 1px solid #2C3B63;
        border-radius: 16px;
        padding: 1.75rem 2rem;
        margin-bottom: 1.5rem;
    }
    .ts-hero-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.7rem;
    }
    .ts-eyebrow {
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: #94A3B8;
    }
    .ts-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        background: rgba(53, 201, 187, 0.12);
        border: 1px solid rgba(53, 201, 187, 0.35);
        color: #35C9BB;
        font-size: 0.75rem;
        font-weight: 600;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
    }
    .ts-pulse {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #35C9BB;
        box-shadow: 0 0 8px #35C9BB;
    }
    .ts-hero h1 {
        margin: 0;
        font-size: 2rem;
        font-weight: 700;
        color: #F8FAFC;
        letter-spacing: -0.025em;
    }
    .ts-hero p {
        margin: 0.4rem 0 0 0;
        font-size: 0.96rem;
        color: #CBD5E1;
    }
    /* KPI Cards */
    .ts-kpi {
        background: #161F38;
        border: 1px solid #263354;
        border-radius: 12px;
        padding: 1.1rem 1.25rem;
        min-height: 112px;
        transition: border-color 0.2s ease, transform 0.2s ease;
    }
    .ts-kpi:hover {
        border-color: #7667E8;
        transform: translateY(-2px);
    }
    .ts-kpi-label {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94A3B8;
        margin-bottom: 0.35rem;
    }
    .ts-kpi-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #F8FAFC;
        line-height: 1.2;
    }
    .ts-kpi-sub {
        font-size: 0.78rem;
        color: #35C9BB;
        margin-top: 0.3rem;
    }
    /* Run Summary Card */
    .ts-run-card {
        background: #161F38;
        border: 1px solid #263354;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.65rem;
        transition: border-color 0.2s ease;
    }
    .ts-run-card:hover { border-color: #7667E8; }
    .ts-run-title {
        font-size: 1rem;
        font-weight: 600;
        color: #F8FAFC;
    }
    .ts-run-meta {
        font-size: 0.83rem;
        color: #94A3B8;
        margin-top: 0.25rem;
    }
    /* Execution Stepper */
    .ts-step {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #161F38;
        border: 1px solid #263354;
        border-radius: 10px;
        padding: 0.72rem 1rem;
        margin-bottom: 0.5rem;
    }
    .ts-step-num {
        color: #7667E8;
        font-weight: 700;
        margin-right: 0.75rem;
        font-size: 0.88rem;
    }
    .ts-step-title { color: #E2E8F0; font-size: 0.9rem; font-weight: 500; }
    .ts-step-done { color: #35C9BB; font-size: 0.78rem; font-weight: 600; }
    /* Outlook Banner */
    .ts-outlook {
        padding: 1.05rem 1.3rem;
        border-radius: 12px;
        margin: 1rem 0 1.25rem 0;
        border-left: 4px solid;
    }
    .ts-outlook-Favourable { background: rgba(53, 201, 187, 0.12); border-color: #35C9BB; }
    .ts-outlook-Competitive { background: rgba(244, 184, 106, 0.12); border-color: #F4B86A; }
    .ts-outlook-Hard { background: rgba(239, 68, 68, 0.12); border-color: #EF4444; }
    /* Insight Card */
    .ts-insight {
        background: #161F38;
        border: 1px solid #263354;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.75rem;
    }
    .ts-badge {
        display: inline-block;
        padding: 0.18rem 0.6rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        margin-right: 0.45rem;
    }
    .ts-badge-High { background: rgba(53, 201, 187, 0.18); color: #35C9BB; }
    .ts-badge-Medium { background: rgba(244, 184, 106, 0.18); color: #F4B86A; }
    .ts-badge-Low { background: rgba(148, 163, 184, 0.18); color: #CBD5E1; }
    .ts-pill {
        display: inline-block;
        background: rgba(118, 103, 232, 0.18);
        border: 1px solid rgba(118, 103, 232, 0.45);
        color: #DDD6FE;
        padding: 0.28rem 0.75rem;
        border-radius: 999px;
        font-size: 0.84rem;
        font-weight: 500;
        margin: 0.2rem 0.35rem 0.2rem 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _load_sample_briefs() -> list[dict]:
    """Load pre-generated sample briefs from samples/ for the Dashboard."""
    samples_dir = Path("samples")
    loaded = []
    for folder in ["clear_run", "ambiguous_run"]:
        json_path = samples_dir / folder / "brief.json"
        if json_path.exists():
            data = json.loads(json_path.read_text(encoding="utf-8"))
            brief = MarketBrief(**data)
            loaded.append(
                {
                    "Run": folder.replace("_", " ").title(),
                    "Role": brief.recommendations.suggested_title,
                    "Postings": brief.run_notes.postings_analysed,
                    "Salary Band": brief.recommendations.salary_band,
                    "Outlook": brief.hiring_outlook,
                    "brief": brief,
                    "markdown": brief_to_markdown(brief, role=brief.recommendations.suggested_title),
                }
            )
    return loaded


def _execute_scout(raw_query: str, run_label: str = "Live Run"):
    st.session_state.thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    res = st.session_state.graph.invoke({"raw_request": raw_query}, config=config)
    st.session_state.result = res
    if res.get("market_brief"):
        b = res["market_brief"]
        st.session_state.history.append(
            {
                "Run": run_label,
                "Role": b.recommendations.suggested_title,
                "Postings": b.run_notes.postings_analysed,
                "Salary Band": b.recommendations.salary_band,
                "Outlook": b.hiring_outlook,
                "brief": b,
                "markdown": res.get("markdown_brief", ""),
            }
        )
    return res


PAGES = [
    "📊 Intelligence Dashboard",
    "🔍 Research Workspace",
    "📈 Market Report",
    "🔎 Evidence Explorer",
    "🕸️ LangGraph Architecture",
    "🧪 Prompt Evaluation Lab",
    "ℹ️ About & Methodology",
]

# Session state
if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "result" not in st.session_state:
    st.session_state.result = None
if "history" not in st.session_state:
    st.session_state.history = _load_sample_briefs()
if "nav_page" not in st.session_state:
    st.session_state.nav_page = PAGES[0]
if "selected_report_idx" not in st.session_state:
    st.session_state.selected_report_idx = 0

# Sidebar Navigation
with st.sidebar:
    st.markdown("### 🎯 TALENTSIGNAL")
    st.caption("AI Talent Market Intelligence · Joveo")
    st.divider()
    page = st.radio(
        "Workspace",
        PAGES,
        index=PAGES.index(st.session_state.nav_page),
        label_visibility="collapsed",
    )
    st.session_state.nav_page = page
    st.divider()
    st.markdown("**Engine:** `LangGraph StateGraph`")
    st.markdown("**Jobs API:** `Adzuna + Fallback`")
    st.markdown(f"**Tracked Runs:** `{len(st.session_state.history)}`")


def _render_hero(eyebrow: str, title: str, subtitle: str, status: str = "Agent online"):
    st.markdown(
        f"""
        <div class="ts-hero">
            <div class="ts-hero-top">
                <span class="ts-eyebrow">{eyebrow}</span>
                <span class="ts-status-pill"><span class="ts-pulse"></span> {status}</span>
            </div>
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ===========================================================================
# PAGE 1: Intelligence Dashboard (Home Page)
# ===========================================================================
if page == "📊 Intelligence Dashboard":
    _render_hero(
        "TALENTSIGNAL · INTELLIGENCE PLATFORM",
        "Know the market. Hire smarter.",
        "Autonomous, evidence-backed talent intelligence powered by LangGraph and live Adzuna job data.",
    )

    # Quick-Start Bar on Home Page
    st.markdown("#### Quick-Start Market Scout")
    q_col, b_col = st.columns([4, 1])
    with q_col:
        home_query = st.text_input(
            "Quick-start query",
            placeholder="Try 'Data Analyst, Bangalore' or 'Engineer, Texas' (triggers HITL pause)...",
            label_visibility="collapsed",
        )
    with b_col:
        if st.button("🚀 Launch Scout", type="primary", use_container_width=True) and home_query.strip():
            with st.spinner("Running LangGraph agent..."):
                _execute_scout(home_query.strip())
            st.session_state.nav_page = "🔍 Research Workspace"
            st.rerun()

    p1, p2, p3, _ = st.columns([1.4, 1.5, 1.7, 2])
    if p1.button("Preset: Data Analyst, Bangalore", use_container_width=True):
        with st.spinner("Running clear preset..."):
            _execute_scout("Data Analyst, Bangalore", run_label="Preset (Clear)")
        st.session_state.nav_page = "📈 Market Report"
        st.rerun()
    if p2.button("Preset: Engineer, Texas (HITL)", use_container_width=True):
        with st.spinner("Running ambiguous preset..."):
            _execute_scout("Engineer, Texas", run_label="Preset (HITL)")
        st.session_state.nav_page = "🔍 Research Workspace"
        st.rerun()
    if p3.button("Preset: Python Developer, London", use_container_width=True):
        with st.spinner("Running London preset..."):
            _execute_scout("Python Developer, London", run_label="Preset (London)")
        st.session_state.nav_page = "📈 Market Report"
        st.rerun()

    st.markdown("<br/>", unsafe_allow_html=True)

    total_runs = len(st.session_state.history)
    total_postings = sum(h["Postings"] for h in st.session_state.history)
    latest = st.session_state.history[-1] if st.session_state.history else None

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f'<div class="ts-kpi"><div class="ts-kpi-label">Market Research Runs</div>'
            f'<div class="ts-kpi-value">{total_runs}</div>'
            f'<div class="ts-kpi-sub">Sample + live runs</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="ts-kpi"><div class="ts-kpi-label">Job Postings Analysed</div>'
            f'<div class="ts-kpi-value">{total_postings}</div>'
            f'<div class="ts-kpi-sub">Deduplicated real listings</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="ts-kpi"><div class="ts-kpi-label">Latest Salary Band</div>'
            f'<div class="ts-kpi-value" style="font-size:1.05rem;">{latest["Salary Band"] if latest else "—"}</div>'
            f'<div class="ts-kpi-sub">{latest["Role"] if latest else "No run yet"}</div></div>',
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f'<div class="ts-kpi"><div class="ts-kpi-label">Latest Outlook</div>'
            f'<div class="ts-kpi-value" style="font-size:1.25rem;">{latest["Outlook"] if latest else "—"}</div>'
            f'<div class="ts-kpi-sub">Evidence-backed rating</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("<br/>", unsafe_allow_html=True)
    left, right = st.columns([3, 2])
    with left:
        st.markdown("#### Recent Market Intelligence Reports")
        if st.session_state.history:
            for idx, h in enumerate(reversed(st.session_state.history)):
                real_idx = len(st.session_state.history) - 1 - idx
                c_card, c_btn = st.columns([4, 1])
                with c_card:
                    st.markdown(
                        f'<div class="ts-run-card">'
                        f'<div class="ts-run-title">{h["Role"]} · <span style="color:#7667E8;">{h["Run"]}</span></div>'
                        f'<div class="ts-run-meta">{h["Postings"]} postings · {h["Salary Band"]} · Outlook: <strong>{h["Outlook"]}</strong></div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
                    if st.button("Open →", key=f"open_rep_{real_idx}", use_container_width=True):
                        st.session_state.selected_report_idx = real_idx
                        st.session_state.result = None
                        st.session_state.nav_page = "📈 Market Report"
                        st.rerun()

            df_hist = pd.DataFrame(
                [{"Role": h["Role"], "Postings": h["Postings"]} for h in st.session_state.history]
            )
            st.markdown("#### Postings Analysed by Role")
            st.bar_chart(df_hist.set_index("Role")["Postings"], color="#7667E8")
        else:
            st.info("No runs yet. Launch a search above!")

    with right:
        st.markdown("#### ✨ Top Market Insights")
        if st.session_state.history:
            for h in reversed(st.session_state.history[-2:]):
                for ins in h["brief"].insights[:2]:
                    st.markdown(
                        f'<div class="ts-insight" style="padding:0.8rem 1rem;margin-bottom:0.55rem;">'
                        f'<span class="ts-badge ts-badge-{ins.confidence}">{ins.confidence}</span>'
                        f'<strong style="font-size:0.86rem;color:#F8FAFC;">{h["Role"]} · {ins.category}</strong>'
                        f'<div style="margin-top:0.3rem;font-size:0.83rem;color:#CBD5E1;">{ins.finding}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

        st.markdown("#### Agent Execution Pipeline")
        steps = [
            ("01", "Understand hiring request", "Intake + Typed State"),
            ("02", "Clarify ambiguity (HITL)", "LangGraph interrupt()"),
            ("03", "Plan & fetch real postings", "@tool search_jobs_api"),
            ("04", "Parallel batch analysis", "LangGraph Send API"),
            ("05", "Generate structured brief", "Pydantic + Markdown"),
        ]
        for num, title, tag in steps:
            st.markdown(
                f'<div class="ts-step">'
                f'<div><span class="ts-step-num">{num}</span><span class="ts-step-title">{title}</span></div>'
                f'<span class="ts-step-done">{tag}</span></div>',
                unsafe_allow_html=True,
            )


# ===========================================================================
# PAGE 2: Research Workspace (Live Agent + HITL Pause)
# ===========================================================================
elif page == "🔍 Research Workspace":
    _render_hero(
        "MODULE 2 & 3 · AI MARKET RESEARCH WORKSPACE",
        "Launch a Talent Market Scout Run",
        "Enter a clear request (e.g. 'Data Analyst, Bangalore') or an ambiguous one (e.g. 'Engineer, Texas') to test the LangGraph human-in-the-loop pause.",
    )

    tab_quick, tab_struct = st.tabs(["Quick Prompt", "Structured Hiring Form"])
    raw_query = ""

    with tab_quick:
        q_input = st.text_input(
            "Hiring Request",
            placeholder="e.g. Data Analyst, Bangalore  or  Engineer, Texas",
        )
        if st.button("🚀 Run Scout", type="primary", key="btn_quick"):
            raw_query = q_input.strip()

    with tab_struct:
        c1, c2 = st.columns(2)
        role_in = c1.text_input("Job Title / Role", placeholder="e.g. Python Backend Developer")
        loc_in = c2.text_input("Location", placeholder="e.g. Bangalore, India")
        c3, c4, c5 = st.columns(3)
        sen_in = c3.selectbox("Seniority", ["Any", "Junior", "Mid-level (2-5 yrs)", "Senior", "Lead"])
        mode_in = c4.selectbox("Work Mode", ["Any", "Remote", "Hybrid", "On-site"])
        curr_in = c5.selectbox("Currency", ["Auto", "INR", "USD", "GBP", "EUR"])
        if st.button("🚀 Run Structured Scout", type="primary", key="btn_struct"):
            parts = [f"Role: {role_in}", f"Location: {loc_in}"]
            if sen_in != "Any":
                parts.append(f"Seniority: {sen_in}")
            if mode_in != "Any":
                parts.append(f"Work Mode: {mode_in}")
            if curr_in != "Auto":
                parts.append(f"Currency: {curr_in}")
            raw_query = ", ".join(parts)

    if raw_query:
        with st.spinner("Executing LangGraph workflow & querying live jobs API..."):
            _execute_scout(raw_query)

    result = st.session_state.result

    if result and "__interrupt__" in result and result["__interrupt__"]:
        intr = result["__interrupt__"][0].value
        st.warning(f"**⏸️ Human-in-the-Loop Pause (`interrupt()`):** {intr.get('reason', '')}")
        for i, q in enumerate(intr.get("questions", []), 1):
            st.markdown(f"**{i}.** {q}")

        answer = st.text_input(
            "Your Clarification Answer",
            key="clarify_input",
            placeholder="e.g. Software Engineer in Austin, Texas",
        )
        if st.button("▶️ Resume LangGraph Thread", type="primary"):
            config = {"configurable": {"thread_id": st.session_state.thread_id}}
            with st.spinner("Resuming via Command(resume=...) on same thread..."):
                res = st.session_state.graph.invoke(Command(resume=answer), config=config)
                st.session_state.result = res
                if res.get("market_brief"):
                    b = res["market_brief"]
                    st.session_state.history.append(
                        {
                            "Run": "Live Run (Resumed)",
                            "Role": b.recommendations.suggested_title,
                            "Postings": b.run_notes.postings_analysed,
                            "Salary Band": b.recommendations.salary_band,
                            "Outlook": b.hiring_outlook,
                            "brief": b,
                            "markdown": res.get("markdown_brief", ""),
                        }
                    )
            st.rerun()

    elif result and result.get("market_brief"):
        b = result["market_brief"]
        st.success(
            f"✅ Completed! Analysed **{b.run_notes.postings_analysed} postings**. "
            f"View full charts in **📈 Market Report** or raw listings in **🔎 Evidence Explorer**."
        )
        if st.button("📈 Open Market Report →", type="primary"):
            st.session_state.nav_page = "📈 Market Report"
            st.rerun()


# ===========================================================================
# PAGE 3: Market Report (Charts, Insights, Downloads)
# ===========================================================================
elif page == "📈 Market Report":
    _render_hero(
        "MODULE 5 · TALENT MARKET INTELLIGENCE REPORT",
        "Structured Market Brief & Analytics",
        "Client-ready insights, compensation benchmarks, skill demand charts, and JSON/Markdown exports.",
    )

    result = st.session_state.result
    if not result or not result.get("market_brief"):
        if st.session_state.history:
            default_idx = min(st.session_state.selected_report_idx, len(st.session_state.history) - 1)
            sel = st.selectbox(
                "Select a saved report to inspect:",
                range(len(st.session_state.history)),
                index=default_idx,
                format_func=lambda i: f"{st.session_state.history[i]['Run']} — {st.session_state.history[i]['Role']}",
            )
            brief = st.session_state.history[sel]["brief"]
            md_text = st.session_state.history[sel]["markdown"]
            analyses = []
        else:
            st.info("No report available yet. Run a query in **Research Workspace**.")
            st.stop()
    else:
        brief = result["market_brief"]
        md_text = result["markdown_brief"]
        analyses = result.get("batch_analyses", [])

    st.subheader(f"{brief.recommendations.suggested_title}")
    st.write(brief.summary)

    k1, k2, k3 = st.columns(3)
    with k1:
        st.markdown(
            f'<div class="ts-kpi"><div class="ts-kpi-label">Postings Analysed</div>'
            f'<div class="ts-kpi-value">{brief.run_notes.postings_analysed}</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="ts-kpi"><div class="ts-kpi-label">Recommended Salary Band</div>'
            f'<div class="ts-kpi-value" style="font-size:1.1rem;">{brief.recommendations.salary_band}</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="ts-kpi"><div class="ts-kpi-label">Search Retries Used</div>'
            f'<div class="ts-kpi-value">{brief.run_notes.search_retries} / 2</div></div>',
            unsafe_allow_html=True,
        )

    outlook_cls = "Hard" if brief.hiring_outlook == "Hard to fill" else brief.hiring_outlook
    st.markdown(
        f'<div class="ts-outlook ts-outlook-{outlook_cls}">'
        f'<strong>Hiring Outlook: {brief.hiring_outlook}</strong><br/>'
        f'<span>{brief.outlook_reason}</span></div>',
        unsafe_allow_html=True,
    )

    skill_totals, emp_totals = {}, {}
    for a in analyses:
        for s in a.skills_counts:
            skill_totals[s.skill] = skill_totals.get(s.skill, 0) + s.count
        for e in a.top_employers:
            emp_totals[e.company] = emp_totals.get(e.company, 0) + e.count

    if skill_totals or emp_totals:
        c1, c2 = st.columns(2)
        with c1:
            if skill_totals:
                st.markdown("#### 📊 Top Requested Skills")
                top_s = sorted(skill_totals.items(), key=lambda x: x[1], reverse=True)[:10]
                st.bar_chart(pd.DataFrame(top_s, columns=["Skill", "Postings"]).set_index("Skill"), color="#7667E8")
        with c2:
            if emp_totals:
                st.markdown("#### 🏢 Top Hiring Employers")
                top_e = sorted(emp_totals.items(), key=lambda x: x[1], reverse=True)[:10]
                st.bar_chart(pd.DataFrame(top_e, columns=["Employer", "Postings"]).set_index("Employer"), color="#35C9BB")

    left, right = st.columns([3, 2])
    with left:
        st.markdown("#### Key Market Insights")
        for ins in brief.insights:
            st.markdown(
                f'<div class="ts-insight">'
                f'<span class="ts-badge ts-badge-{ins.confidence}">{ins.confidence} Confidence</span>'
                f'<span class="ts-badge" style="background:#202D49;color:#E2E8F0;">{ins.supporting_postings} postings</span>'
                f'<strong>{ins.category}</strong>'
                f'<div style="margin-top:0.45rem;color:#CBD5E1;">{ins.finding}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
    with right:
        st.markdown("#### Recommendations")
        st.markdown(f"**Suggested Title:** {brief.recommendations.suggested_title}")
        st.markdown("**Top Skills to Lead With:**")
        st.markdown(
            "".join(f'<span class="ts-pill">{s}</span>' for s in brief.recommendations.top_skills),
            unsafe_allow_html=True,
        )
        with st.expander("Run Notes & Audit Trail"):
            if brief.run_notes.questions_asked:
                st.markdown(f"**Clarifying Questions:** {'; '.join(brief.run_notes.questions_asked)}")
                st.markdown(f"**User Answer:** {brief.run_notes.user_answers}")
            for a in brief.run_notes.assumptions:
                st.markdown(f"- {a}")

    st.divider()
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download Markdown", data=md_text, file_name="market_brief.md", mime="text/markdown", use_container_width=True)
    d2.download_button("⬇️ Download JSON", data=brief.model_dump_json(indent=2), file_name="market_brief.json", mime="application/json", use_container_width=True)


# ===========================================================================
# PAGE 4: Evidence Explorer
# ===========================================================================
elif page == "🔎 Evidence Explorer":
    _render_hero(
        "MODULE 6 · EVIDENCE EXPLORER",
        "Verifiable Job Posting Provenance",
        "Inspect every raw job listing retrieved from Adzuna / public APIs that backs the Market Brief.",
    )
    postings = (st.session_state.result or {}).get("postings", [])
    if not postings:
        st.info("Run a live search in **🔍 Research Workspace** (or use a Quick-Start Preset on the Home Page) to populate the Evidence Explorer.")
    else:
        search_filter = st.text_input("Filter postings by title, company, or location", "")
        rows = []
        for p in postings:
            row = {
                "Title": p.get("title", ""),
                "Company": p.get("company", ""),
                "Location": p.get("location", ""),
                "Salary Min": p.get("salary_min"),
                "Salary Max": p.get("salary_max"),
                "Currency": p.get("salary_currency") or "",
                "Source": p.get("source", ""),
                "URL": p.get("url", ""),
            }
            if search_filter.strip():
                q = search_filter.lower()
                if q not in f"{row['Title']} {row['Company']} {row['Location']}".lower():
                    continue
            rows.append(row)
        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True,
            column_config={"URL": st.column_config.LinkColumn("Posting Link")},
        )


# ===========================================================================
# PAGE 5: LangGraph Architecture (Visual Mermaid Flowchart)
# ===========================================================================
elif page == "🕸️ LangGraph Architecture":
    _render_hero(
        "AGENT ENGINEERING · LANGGRAPH STATEGRAPH",
        "Compiled Graph & Routing Architecture",
        "Live Mermaid diagram rendered directly from the compiled LangGraph StateGraph.",
    )
    mermaid_src = st.session_state.graph.get_graph().draw_mermaid()
    components.html(
        f"""
        <div style="background:#161F38;border:1px solid #263354;border-radius:12px;padding:16px;text-align:center;">
          <pre class="mermaid">{mermaid_src}</pre>
        </div>
        <script type="module">
          import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
          mermaid.initialize({{ startOnLoad: true, theme: 'dark' }});
        </script>
        """,
        height=540,
        scrolling=True,
    )


# ===========================================================================
# PAGE 6: Prompt Evaluation Lab
# ===========================================================================
elif page == "🧪 Prompt Evaluation Lab":
    _render_hero(
        "ENGINEERING OBSERVABILITY · PROMPT EVALUATION LAB",
        "Structured Output & Prompt Telemetry",
        "Tracks every LLM structured-output call, Pydantic schema validation, retry count, and latency.",
    )
    logs = (st.session_state.result or {}).get("prompt_logs", [])
    if not logs:
        st.info("Run a live search in **🔍 Research Workspace** (or use a Quick-Start Preset) to inspect prompt execution telemetry.")
    else:
        df_logs = pd.DataFrame(logs)
        c1, c2, c3 = st.columns(3)
        c1.metric("Total LLM Calls", len(df_logs))
        c2.metric("Validation Pass Rate", f"{(df_logs['validation'] == 'PASSED').mean() * 100:.0f}%")
        c3.metric("Avg Latency (ms)", f"{df_logs['latency_ms'].mean():.0f} ms")
        st.dataframe(df_logs, use_container_width=True, hide_index=True)


# ===========================================================================
# PAGE 7: About & Methodology
# ===========================================================================
elif page == "ℹ️ About & Methodology":
    _render_hero(
        "DOCUMENTATION · METHODOLOGY & ARCHITECTURE",
        "About TalentSignal",
        "How the Talent Market Scout Agent turns ambiguous hiring requests into verifiable market briefs.",
    )
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Why TalentSignal?")
        st.markdown(
            """
            Customer Success Managers at **Joveo** spend hours manually researching role competitiveness,
            salary bands, and in-demand skills before launching a job ad campaign. **TalentSignal**
            automates this workflow with a deterministic-first **LangGraph** agent:
            - **Python calculates** all medians, 25th–75th percentiles, and posting counts.
            - **The LLM plans, clarifies, extracts skills, and writes** executive-ready recommendations.
            """
        )
        st.markdown("#### Confidence Tag Thresholds")
        st.markdown(
            """
            - **High Confidence:** `>= 20` supporting postings with consistent evidence.
            - **Medium Confidence:** `8–19` supporting postings or partial/mixed evidence.
            - **Low Confidence:** `< 8` supporting postings (directional only).
            """
        )
    with c2:
        st.markdown("#### Core Engineering Stack")
        st.markdown(
            """
            - **Orchestration:** LangGraph `StateGraph` + `MemorySaver` + `Send` API
            - **Human-in-the-Loop:** Native `interrupt()` and `Command(resume=...)`
            - **Tool Calling:** `@tool search_jobs_api` (Adzuna API + Arbeitnow/Remotive fallback)
            - **Structured Output:** Pydantic v2 (`with_structured_output`) with retry handling
            - **UI & Visualization:** Streamlit with custom Midnight/Violet/Teal design system & Mermaid.js
            """
        )
