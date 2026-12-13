"""Unit tests for Talent Market Scout graph routing, models, and tools."""

from talent_scout.graph import BATCH_SIZE, MAX_RETRIES, build_graph, route_clarity, route_postings
from talent_scout.models import (
    ClarityAssessment,
    HiringRequest,
    Insight,
    MarketBrief,
    Recommendations,
    RunNotes,
    SearchPlan,
    brief_to_markdown,
)


def test_graph_compiles():
    graph = build_graph()
    assert graph is not None


def test_route_clarity_ambiguous_vs_clear():
    ambiguous_state = {
        "clarity": ClarityAssessment(
            is_clear=False,
            questions=["Which engineering discipline?", "Which city in Texas?"],
            reason="Too broad",
        ),
        "user_clarification": None,
    }
    assert route_clarity(ambiguous_state) == "clarify"

    resumed_state = {**ambiguous_state, "user_clarification": "Software Engineer in Austin, TX"}
    assert route_clarity(resumed_state) == "plan"

    clear_state = {
        "clarity": ClarityAssessment(is_clear=True, questions=[], reason="Clear"),
        "user_clarification": None,
    }
    assert route_clarity(clear_state) == "plan"


def test_route_postings_broaden_and_send_batches():
    base_req = HiringRequest(role="Data Analyst", location="Bangalore")
    base_plan = SearchPlan(title_variants=["Data Analyst"], location="Bangalore", country_code="in")

    # Too few postings, retries < MAX_RETRIES -> broaden
    state_few = {
        "postings": [{"id": "1"}],
        "search_retries": 0,
        "hiring_request": base_req,
        "search_plan": base_plan,
    }
    assert route_postings(state_few) == "broaden"

    # Too few postings, retries == MAX_RETRIES -> proceed to analyse_batch
    state_maxed = {**state_few, "search_retries": MAX_RETRIES}
    sends = route_postings(state_maxed)
    assert isinstance(sends, list)
    assert len(sends) == 1

    # >200 postings -> split into ceil(210 / 50) = 5 Send workers
    many_postings = [{"id": str(i)} for i in range(210)]
    state_many = {
        "postings": many_postings,
        "search_retries": 0,
        "hiring_request": base_req,
        "search_plan": base_plan,
    }
    sends_many = route_postings(state_many)
    assert isinstance(sends_many, list)
    assert len(sends_many) == (210 + BATCH_SIZE - 1) // BATCH_SIZE


def test_brief_to_markdown():
    brief = MarketBrief(
        summary="Strong demand for Data Analysts in Bangalore.",
        insights=[
            Insight(
                category="Demand & Volume",
                finding="42 active postings in the last 30 days.",
                confidence="High",
                supporting_postings=42,
            )
        ],
        recommendations=Recommendations(
            suggested_title="Data Analyst",
            salary_band="INR 800,000 - 1,400,000 / year",
            top_skills=["SQL", "Python", "Tableau"],
        ),
        hiring_outlook="Competitive",
        outlook_reason="High volume of openings with multiple employers competing for SQL/Python talent.",
        run_notes=RunNotes(postings_analysed=42, search_retries=0),
    )
    md = brief_to_markdown(brief, role="Data Analyst", location="Bangalore")
    assert "# Talent Market Brief: Data Analyst (Bangalore)" in md
    assert "Competitive" in md
    assert "SQL, Python, Tableau" in md
