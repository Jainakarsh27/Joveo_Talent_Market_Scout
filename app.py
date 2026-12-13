"""Polished Streamlit UI for the Talent Market Scout Agent."""

import uuid
import streamlit as st
from langgraph.types import Command

from talent_scout.graph import build_graph

st.set_page_config(
    page_title="Talent Market Scout · Joveo",
    page_icon="🎯",
    layout="wide",
)

# Custom Joveo-inspired CSS
st.markdown(
    """
    <style>
    .hero-banner {
        background: linear-gradient(135deg, #2B1B54 0%, #5B3CC4 55%, #00A8E8 100%);
        padding: 2rem 2.2rem;
        border-radius: 14px;
        color: #FFFFFF;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 24px rgba(43, 27, 84, 0.25);
    }
    .hero-banner h1 {
        margin: 0;
        font-size: 2.1rem;
        font-weight: 700;
        letter-spacing: -0.02em;
    }
    .hero-banner p {
        margin: 0.45rem 0 0 0;
        font-size: 1.02rem;
        color: #E8E4F8;
    }
    .kpi-card {
        background: #161B26;
        border: 1px solid #2A3244;
        border-radius: 12px;
        padding: 1.1rem 1.25rem;
        margin-bottom: 0.75rem;
    }
    .kpi-label {
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #9AA4B8;
        margin-bottom: 0.25rem;
    }
    .kpi-value {
        font-size: 1.45rem;
        font-weight: 700;
        color: #F8FAFC;
    }
    .outlook-banner {
        padding: 1rem 1.25rem;
        border-radius: 12px;
        margin: 1rem 0 1.25rem 0;
        border-left: 5px solid;
    }
    .outlook-Favourable { background: rgba(16, 185, 129, 0.12); border-color: #10B981; }
    .outlook-Competitive { background: rgba(245, 158, 11, 0.12); border-color: #F59E0B; }
    .outlook-Hard { background: rgba(239, 68, 68, 0.12); border-color: #EF4444; }
    .insight-card {
        background: #161B26;
        border: 1px solid #2A3244;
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
    .badge-High { background: rgba(16, 185, 129, 0.2); color: #34D399; }
    .badge-Medium { background: rgba(245, 158, 11, 0.2); color: #FBBF24; }
    .badge-Low { background: rgba(148, 163, 184, 0.2); color: #CBD5E1; }
    .skill-pill {
        display: inline-block;
        background: rgba(91, 60, 196, 0.22);
        border: 1px solid rgba(139, 92, 246, 0.45);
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

st.markdown(
    """
    <div class="hero-banner">
        <h1>🎯 Talent Market Scout Agent</h1>
        <p>Human-in-the-loop LangGraph agent turning hiring requests into evidence-backed market briefs</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "result" not in st.session_state:
    st.session_state.result = None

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
    with st.spinner("Scouting live talent market..."):
        st.session_state.result = st.session_state.graph.invoke(
            {"raw_request": request_text.strip()}, config=config
        )

result = st.session_state.result

# Human-in-the-loop pause UI
if result and "__interrupt__" in result and result["__interrupt__"]:
    intr = result["__interrupt__"][0].value
    st.warning(f"**Clarification Needed:** {intr.get('reason', '')}")
    for i, q in enumerate(intr.get("questions", []), 1):
        st.markdown(f"**{i}.** {q}")

    answer = st.text_input("Your answer to resume:", key="clarify_input", placeholder="e.g. Software Engineer in Austin, Texas")
    if st.button("Resume Run", type="primary"):
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        with st.spinner("Resuming run with your answer..."):
            st.session_state.result = st.session_state.graph.invoke(
                Command(resume=answer), config=config
            )
        st.rerun()

# Final Market Brief UI
elif result and result.get("market_brief"):
    brief = result["market_brief"]
    req = result.get("hiring_request")
    role_title = req.role if req else ""
    loc_title = req.location if req else ""

    st.subheader(f"Market Brief: {role_title} ({loc_title})")
    st.write(brief.summary)

    # Top KPI row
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
            f'<div class="kpi-value" style="font-size:1.15rem;">{brief.recommendations.salary_band}</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Search Retries Used</div>'
            f'<div class="kpi-value">{brief.run_notes.search_retries} / 2</div></div>',
            unsafe_allow_html=True,
        )

    # Hiring Outlook Banner
    outlook_cls = "Hard" if brief.hiring_outlook == "Hard to fill" else brief.hiring_outlook
    st.markdown(
        f'<div class="outlook-banner outlook-{outlook_cls}">'
        f'<strong>Hiring Outlook: {brief.hiring_outlook}</strong><br/>'
        f'<span>{brief.outlook_reason}</span></div>',
        unsafe_allow_html=True,
    )

    # Insights & Recommendations
    left, right = st.columns([3, 2])
    with left:
        st.markdown("#### Key Market Insights")
        for ins in brief.insights:
            st.markdown(
                f'<div class="insight-card">'
                f'<span class="badge badge-{ins.confidence}">{ins.confidence} Confidence</span>'
                f'<span class="badge" style="background:#2A3244;color:#E2E8F0;">{ins.supporting_postings} postings</span>'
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

        with st.expander("Run Notes & Audit Trail"):
            if brief.run_notes.questions_asked:
                st.markdown(f"**Questions Asked:** {'; '.join(brief.run_notes.questions_asked)}")
                st.markdown(f"**User Answers:** {brief.run_notes.user_answers}")
            if brief.run_notes.assumptions:
                for a in brief.run_notes.assumptions:
                    st.markdown(f"- {a}")

    # Module 6: Evidence Explorer (raw postings table)
    postings = result.get("postings", [])
    if postings:
        with st.expander(f"🔎 Evidence Explorer ({len(postings)} raw postings)", expanded=False):
            import pandas as pd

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
