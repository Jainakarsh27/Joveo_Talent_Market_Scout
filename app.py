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
        padding-bottom: 2.5rem !important;
        max-width: 1220px;
    }
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #0B1120 !important;
        border-right: 1px solid #202D49;
    }
    /* Hero / Header Card */
    .ts-hero {
        background: linear-gradient(135deg, #161F38 0%, #202D49 65%, #272559 100%);
        border: 1px solid #2F3E66;
        border-radius: 16px;
        padding: 1.75rem 2rem;
        margin-bottom: 1.5rem;
        position: relative;
        overflow: hidden;
    }
    .ts-hero-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.75rem;
    }
    .ts-eyebrow {
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: #94A3B8;
    }
    .ts-status-pill {
        background: rgba(53, 201, 187, 0.14);
        border: 1px solid rgba(53, 201, 187, 0.4);
        color: #35C9BB;
        font-size: 0.75rem;
        font-weight: 600;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
    }
    .ts-hero h1 {
        margin: 0;
        font-size: 1.95rem;
        font-weight: 700;
        color: #F8FAFC;
        letter-spacing: -0.02em;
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
        transition: border-color 0.2s ease, transform 0.2s ease;
    }
    .ts-kpi:hover {
        border-color: #7667E8;
        transform: translateY(-2px);
    }
    .ts-kpi-label {
        font-size: 0.74rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94A3B8;
        margin-bottom: 0.35rem;
    }
    .ts-kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #F8FAFC;
    }
    .ts-kpi-sub {
        font-size: 0.78rem;
        color: #35C9BB;
        margin-top: 0.2rem;
    }
    /* Execution Stepper */
    .ts-step {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #161F38;
        border: 1px solid #263354;
        border-radius: 10px;
        padding: 0.7rem 1rem;
        margin-bottom: 0.5rem;
    }
    .ts-step-num {
        color: #7667E8;
        font-weight: 700;
        margin-right: 0.75rem;
        font-size: 0.88rem;
    }
    .ts-step-title {
        color: #E2E8F0;
        font-size: 0.9rem;
        font-weight: 500;
    }
    .ts-step-done {
        color: #35C9BB;
        font-size: 0.8rem;
        font-weight: 600;
    }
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
    st.session_state.nav_page = "📊 Intelligence Dashboard"

# Sidebar Navigation
with st.sidebar:
    st.markdown("### 🎯 TALENTSIGNAL")
    st.caption("AI Talent Market Intelligence")
    st.divider()
    page = st.radio(
        "Workspace",
        [
            "📊 Intelligence Dashboard",
            "🔍 Research Workspace",
            "📈 Market Report",
            "🔎 Evidence Explorer",
            "🕸️ LangGraph Architecture",
            "🧪 Prompt Evaluation Lab",
        ],
        index=[
            "📊 Intelligence Dashboard",
            "🔍 Research Workspace",
            "📈 Market Report",
            "🔎 Evidence Explorer",
            "🕸️ LangGraph Architecture",
            "🧪 Prompt Evaluation Lab",
        ].index(st.session_state.nav_page),
        label_visibility="collapsed",
    )
    st.session_state.nav_page = page
    st.divider()
    st.markdown("**Agent Engine:** `LangGraph StateGraph`")
    st.markdown("**Status:** 🟢 Online")
    st.markdown(f"**Tracked Runs:** {len(st.session_state.history)}")


def _render_hero(eyebrow: str, title: str, subtitle: str, status: str = "Agent online"):
    st.markdown(
        f"""
        <div class="ts-hero">
            <div class="ts-hero-top">
                <span class="ts-eyebrow">{eyebrow}</span>
                <span class="ts-status-pill">● {status}</span>
            </div>
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ===========================================================================
# PAGE 1: Intelligence Dashboard
# ===========================================================================
if page == "📊 Intelligence Dashboard":
    _render_hero(
        "TALENTSIGNAL · INTELLIGENCE PLATFORM",
        "Know the market. Hire smarter.",
        "Autonomous, evidence-backed talent intelligence powered by LangGraph and live Adzuna job data.",
    )

    total_runs = len(st.session_state.history)
    total_postings = sum(h["Postings"] for h in st.session_state.history)
    latest = st.session_state.history[-1] if st.session_state.history else None

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f'<div class="ts-kpi"><div class="ts-kpi-label">Market Research Runs</div>'
            f'<div class="ts-kpi-value">{total_runs}</div>'
            f'<div class="ts-kpi-sub">Verified sample + live runs</div></div>',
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
            df_hist = pd.DataFrame(
                [
                    {
                        "Run": h["Run"],
                        "Role": h["Role"],
                        "Postings": h["Postings"],
                        "Salary Band": h["Salary Band"],
                        "Outlook": h["Outlook"],
                    }
                    for h in st.session_state.history
                ]
            )
            st.dataframe(df_hist, use_container_width=True, hide_index=True)

            # Bar chart comparing postings analysed across runs
            st.markdown("#### Postings Analysed by Run")
            st.bar_chart(df_hist.set_index("Role")["Postings"], color="#7667E8")
        else:
            st.info("No runs yet. Launch a search in **Research Workspace**.")

    with right:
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
        st.session_state.thread_id = str(uuid.uuid4())
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        with st.spinner("Executing LangGraph workflow & querying live jobs API..."):
            res = st.session_state.graph.invoke({"raw_request": raw_query}, config=config)
            st.session_state.result = res
            if res.get("market_brief"):
                b = res["market_brief"]
                st.session_state.history.append(
                    {
                        "Run": "Live Run",
                        "Role": b.recommendations.suggested_title,
                        "Postings": b.run_notes.postings_analysed,
                        "Salary Band": b.recommendations.salary_band,
                        "Outlook": b.hiring_outlook,
                        "brief": b,
                        "markdown": res.get("markdown_brief", ""),
                    }
                )

    result = st.session_state.result

    # Genuine LangGraph HITL Interrupt Card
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
            f"Switch to **📈 Market Report** or **🔎 Evidence Explorer** in the sidebar to inspect full charts & evidence."
        )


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
        # Allow viewing one of the preloaded sample reports
        if st.session_state.history:
            sel = st.selectbox(
                "Select a saved sample report to preview (or run a live query in Research Workspace):",
                range(len(st.session_state.history)),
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

    # Bar charts when batch_analyses are present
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
        st.info("Run a live search in **🔍 Research Workspace** to populate the Evidence Explorer.")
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
        height=520,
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
        st.info("Run a live search in **🔍 Research Workspace** to inspect prompt execution telemetry.")
    else:
        df_logs = pd.DataFrame(logs)
        c1, c2, c3 = st.columns(3)
        c1.metric("Total LLM Calls", len(df_logs))
        c2.metric("Validation Pass Rate", f"{(df_logs['validation'] == 'PASSED').mean() * 100:.0f}%")
        c3.metric("Avg Latency (ms)", f"{df_logs['latency_ms'].mean():.0f} ms")
        st.dataframe(df_logs, use_container_width=True, hide_index=True)
