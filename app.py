"""Minimal Streamlit UI for the Talent Market Scout Agent."""

import uuid
import streamlit as st
from langgraph.types import Command

from talent_scout.graph import build_graph

st.set_page_config(page_title="Talent Market Scout", page_icon="🔍", layout="centered")
st.title("Talent Market Scout Agent")
st.caption("Evidence-backed hiring market briefs powered by LangGraph + real jobs APIs")

if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "result" not in st.session_state:
    st.session_state.result = None

request_text = st.text_input(
    "Hiring Request",
    placeholder="e.g. Data Analyst, Bangalore  or  Engineer, Texas",
)

if st.button("Run Scout", type="primary") and request_text.strip():
    st.session_state.thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    with st.spinner("Scouting talent market..."):
        st.session_state.result = st.session_state.graph.invoke(
            {"raw_request": request_text.strip()}, config=config
        )

result = st.session_state.result

if result and "__interrupt__" in result and result["__interrupt__"]:
    intr = result["__interrupt__"][0].value
    st.warning(f"**Clarification needed:** {intr.get('reason', '')}")
    for i, q in enumerate(intr.get("questions", []), 1):
        st.markdown(f"{i}. {q}")

    answer = st.text_input("Your answer to resume:", key="clarify_input")
    if st.button("Resume"):
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        with st.spinner("Resuming run..."):
            st.session_state.result = st.session_state.graph.invoke(
                Command(resume=answer), config=config
            )
        st.rerun()

elif result and result.get("markdown_brief"):
    st.markdown(result["markdown_brief"])
    brief = result["market_brief"]
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "Download Markdown",
            data=result["markdown_brief"],
            file_name="market_brief.md",
            mime="text/markdown",
        )
    with col2:
        st.download_button(
            "Download JSON",
            data=brief.model_dump_json(indent=2),
            file_name="market_brief.json",
            mime="application/json",
        )
