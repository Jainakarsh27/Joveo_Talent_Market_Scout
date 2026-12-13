"""Enterprise SaaS UI (TalentSignal) for the Talent Market Scout Agent."""

import uuid
import pandas as pd
import streamlit as st
from langgraph.types import Command

from talent_scout.graph import build_graph

st.set_page_config(
    page_title="TalentSignal · Talent Market Scout",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Midnight / Violet / Teal CSS
st.markdown(
    """
    <style>
    .hero-banner {
        background: linear-gradient(135deg, #2B1B54 0%, #5B3CC4 55%, #15C9B8 100%);
        padding: 1.6rem 2rem;
        border-radius: 14px;
        color: #FFFFFF;
        margin-bottom: 1.4rem;
        box-shadow: 0 8px 24px rgba(16, 24, 44, 0.35);
    }
    .hero-banner h1 { margin: 0; font-size: 1.9rem; font-weight: 700; }
    .hero-banner p { margin: 0.35rem 0 0 0; font-size: 0.98rem; color: #E8E4F8; }
    .kpi-card {
        background: #1B2238;
        border: 1px solid #2D3249;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.75rem;
    }
    .kpi-label {
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #9AA4B8;
        margin-bottom: 0.25rem;
    }
    .kpi-value { font-size: 1.4rem; font-weight: 700; color: #F8FAFC; }
    .outlook-banner {
        padding: 1rem 1.25rem;
        border-radius: 12px;
        margin: 1rem 0 1.25rem 0;
        border-left: 5px solid;
    }
    .outlook-Favourable { background: rgba(21, 201, 184, 0.12); border-color: #15C9B8; }
    .outlook-Competitive { background: rgba(244, 184, 106, 0.12); border-color: #F4B86A; }
    .outlook-Hard { background: rgba(239, 68, 68, 0.12); border-color: #EF4444; }
    .insight-card {
        background: #1B2238;
        border: 1px solid #2D3249;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.75rem;
    }
    .badge {
        display: inline-block;
        padding: 0.18rem 0.55rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-right: 0.45rem;
    }
    .badge-High { background: rgba(21, 201, 184, 0.2); color: #15C9B8; }
    .badge-Medium { background: rgba(244, 184, 106, 0.2); color: #F4B86A; }
    .badge-Low { background: rgba(148, 163, 184, 0.2); color: #CBD5E1; }
    .skill-pill {
        display: inline-block;
        background: rgba(112, 87, 232, 0.22);
        border: 1px solid rgba(112, 87, 232, 0.5);
        color: #DDD6FE;
        padding: 0.28rem 0.7rem;
        border-radius: 999px;
        font-size: 0.85rem;
        margin: 0.2rem 0.35rem 0.2rem 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Session state initialization
if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "result" not in st.session_state:
    st.session_state.result = None
if "history" not in st.session_state:
    st.session_state.history = []

# Sidebar Navigation
with st.sidebar:
    st.markdown("## 🎯 TalentSignal")
    st.caption("Joveo · Talent Market Scout Agent")
    page = st.radio(
        "Navigation",
        [
            "🔍 Research Workspace",
            "📊 Intelligence Dashboard",
            "🕸️ LangGraph Architecture",
            "🔎 Evidence Explorer",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("**Agent Status:** 🟢 Online")
    st.markdown(f"**Session Runs:** {len(st.session_state.history)}")

# ---------------------------------------------------------
# PAGE 1: Research Workspace (Main Agent Runner)
# ---------------------------------------------------------
if page == "🔍 Research Workspace":
    st.markdown(
        """
        <div class="hero-banner">
            <h1>🔍 AI Market Research Workspace</h1>
            <p>Enter a hiring request. Ambiguous requests trigger a LangGraph human-in-the-loop pause.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_in, col_btn = st.columns([4, 1])
    with col_in:
        request_text = st.text_input(
            "Hiring Request",
            placeholder="e.g. Data Analyst, Bangalore  or  Engineer, Texas",
            label_visibility="collapsed",
        )
    with col_btn:
        run_clicked = st.button("Run Scout", type="primary", use_container_width=True)

    if run_clicked and request_text.strip():
        st.session_state.thread_id = str(uuid.uuid4())
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        with st.spinner("Running LangGraph agent & fetching live postings..."):
            res = st.session_state.graph.invoke(
                {"raw_request": request_text.strip()}, config=config
            )
            st.session_state.result = res
            if res.get("market_brief"):
                st.session_state.history.append(
                    {
                        "request": request_text.strip(),
                        "postings": res["market_brief"].run_notes.postings_analysed,
                        "outlook": res["market_brief"].hiring_outlook,
                    }
                )

    result = st.session_state.result

    # Human-in-the-loop pause
    if result and "__interrupt__" in result and result["__interrupt__"]:
        intr = result["__interrupt__"][0].value
        st.warning(f"**Clarification Needed (LangGraph `interrupt()`):** {intr.get('reason', '')}")
        for i, q in enumerate(intr.get("questions", []), 1):
            st.markdown(f"**{i}.** {q}")

        answer = st.text_input(
            "Your answer to resume:",
            key="clarify_input",
            placeholder="e.g. Software Engineer in Austin, Texas",
        )
        if st.button("Resume Run", type="primary"):
            config = {"configurable": {"thread_id": st.session_state.thread_id}}
            with st.spinner("Resuming LangGraph run on same thread..."):
                res = st.session_state.graph.invoke(Command(resume=answer), config=config)
                st.session_state.result = res
                if res.get("market_brief"):
                    st.session_state.history.append(
                        {
                            "request": answer,
                            "postings": res["market_brief"].run_notes.postings_analysed,
                            "outlook": res["market_brief"].hiring_outlook,
                        }
                    )
            st.rerun()

    # Final Market Brief + Charts
    elif result and result.get("market_brief"):
        brief = result["market_brief"]
        req = result.get("hiring_request")
        st.subheader(f"Market Brief: {req.role if req else ''} ({req.location if req else ''})")
        st.write(brief.summary)

        k1, k2, k3 = st.columns(3)
        with k1:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-label">Postings Analysed</div>'
                f'<div class="kpi-value">{brief.run_notes.postings_analysed}</div></div>',
                unsafe_allow_html=True,
            )
        with k2:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-label">Recommended Salary Band</div>'
                f'<div class="kpi-value" style="font-size:1.1rem;">{brief.recommendations.salary_band}</div></div>',
                unsafe_allow_html=True,
            )
        with k3:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-label">Search Retries Used</div>'
                f'<div class="kpi-value">{brief.run_notes.search_retries} / 2</div></div>',
                unsafe_allow_html=True,
            )

        outlook_cls = "Hard" if brief.hiring_outlook == "Hard to fill" else brief.hiring_outlook
        st.markdown(
            f'<div class="outlook-banner outlook-{outlook_cls}">'
            f'<strong>Hiring Outlook: {brief.hiring_outlook}</strong><br/>'
            f'<span>{brief.outlook_reason}</span></div>',
            unsafe_allow_html=True,
        )

        # Charts from batch_analyses
        analyses = result.get("batch_analyses", [])
        skill_totals = {}
        emp_totals = {}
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
                    st.bar_chart(pd.DataFrame(top_s, columns=["Skill", "Postings"]).set_index("Skill"), color="#7057E8")
            with c2:
                if emp_totals:
                    st.markdown("#### 🏢 Top Hiring Employers")
                    top_e = sorted(emp_totals.items(), key=lambda x: x[1], reverse=True)[:10]
                    st.bar_chart(pd.DataFrame(top_e, columns=["Employer", "Postings"]).set_index("Employer"), color="#15C9B8")

        left, right = st.columns([3, 2])
        with left:
            st.markdown("#### Key Market Insights")
            for ins in brief.insights:
                st.markdown(
                    f'<div class="insight-card">'
                    f'<span class="badge badge-{ins.confidence}">{ins.confidence} Confidence</span>'
                    f'<span class="badge" style="background:#2D3249;color:#E2E8F0;">{ins.supporting_postings} postings</span>'
                    f'<strong>{ins.category}</strong><br/>'
                    f'<div style="margin-top:0.45rem;color:#CBD5E1;">{ins.finding}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        with right:
            st.markdown("#### Recommendations")
            st.markdown(f"**Suggested Title:** {brief.recommendations.suggested_title}")
            st.markdown("**Top Skills to Lead With:**")
            skills_html = "".join(f'<span class="skill-pill">{s}</span>' for s in brief.recommendations.top_skills)
            st.markdown(skills_html, unsafe_allow_html=True)

        st.divider()
        d1, d2 = st.columns(2)
        with d1:
            st.download_button(
                "⬇️ Download Markdown Brief",
                data=result["markdown_brief"],
                file_name="market_brief.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with d2:
            st.download_button(
                "⬇️ Download JSON Brief",
                data=brief.model_dump_json(indent=2),
                file_name="market_brief.json",
                mime="application/json",
                use_container_width=True,
            )

# ---------------------------------------------------------
# PAGE 2: Intelligence Dashboard
# ---------------------------------------------------------
elif page == "📊 Intelligence Dashboard":
    st.markdown(
        """
        <div class="hero-banner">
            <h1>📊 Intelligence Dashboard</h1>
            <p>Overview of session runs, analysed postings, and market outlooks</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not st.session_state.history:
        st.info("No runs in this session yet. Go to **🔍 Research Workspace** to run your first market scout!")
    else:
        total_p = sum(h["postings"] for h in st.session_state.history)
        c1, c2 = st.columns(2)
        c1.metric("Total Runs", len(st.session_state.history))
        c2.metric("Total Postings Analysed", total_p)
        st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)

# ---------------------------------------------------------
# PAGE 3: LangGraph Architecture
# ---------------------------------------------------------
elif page == "🕸️ LangGraph Architecture":
    st.markdown(
        """
        <div class="hero-banner">
            <h1>🕸️ LangGraph StateGraph Architecture</h1>
            <p>Live compiled graph structure, nodes, conditional edges, and HITL interrupt flow</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    mermaid_src = st.session_state.graph.get_graph().draw_mermaid()
    st.markdown("#### Compiled Graph (Mermaid)")
    st.code(mermaid_src, language="mermaid")
    st.markdown(
        """
        **Key Design Decisions:**
        - **`intake` → `assess_clarity`**: Parses raw text into `HiringRequest` and checks if role & location are specific.
        - **`route_clarity` (Conditional Edge)**: Routes to `clarify` (`interrupt()`) if ambiguous, or directly to `plan_search`.
        - **`fetch_postings` (`@tool` `search_jobs_api`)**: Binds Adzuna + public fallback APIs to the LLM and deduplicates results.
        - **`route_postings` (Conditional Edge)**: Broadens search up to **2 retries** if `<10` postings, otherwise fans out parallel `Send("analyse_batch", ...)` workers (batch size 50).
        - **`write_brief`**: Aggregates batch stats and produces a Pydantic `MarketBrief` + Markdown.
        """
    )

# ---------------------------------------------------------
# PAGE 4: Evidence Explorer
# ---------------------------------------------------------
elif page == "🔎 Evidence Explorer":
    st.markdown(
        """
        <div class="hero-banner">
            <h1>🔎 Evidence Explorer</h1>
            <p>Inspect every raw job posting backing the current Market Brief</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    postings = (st.session_state.result or {}).get("postings", [])
    if not postings:
        st.info("Run a search in **🔍 Research Workspace** first to inspect raw postings here.")
    else:
        df = pd.DataFrame(
            [
                {
                    "Title": p.get("title", ""),
                    "Company": p.get("company", ""),
                    "Location": p.get("location", ""),
                    "Salary Min": p.get("salary_min"),
                    "Salary Max": p.get("salary_max"),
                    "Source": p.get("source", ""),
                    "URL": p.get("url", ""),
                }
                for p in postings
            ]
        )
        st.dataframe(
            df,
            use_container_width=True,
            column_config={"URL": st.column_config.LinkColumn("Posting Link")},
        )
