"""LangGraph StateGraph for the Talent Market Scout Agent."""

import statistics
import time
from typing import Any
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send, interrupt

from talent_scout.config import get_llm
from talent_scout.models import (
    BatchAnalysis,
    ClarityAssessment,
    HiringRequest,
    MarketBrief,
    SearchPlan,
    brief_to_markdown,
)
from talent_scout.state import AgentState, BatchState
from talent_scout.tools import search_jobs_api

BATCH_SIZE = 50
MIN_POSTINGS_THRESHOLD = 10
MAX_RETRIES = 2


def _structured_call(
    schema: type, system_prompt: str, user_prompt: str, task_name: str = "structured_call"
) -> Any:
    """Invoke LLM with structured output and a single retry on malformed output."""
    llm = get_llm(temperature=0.1)
    structured_llm = llm.with_structured_output(schema)
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
    t0 = time.perf_counter()
    retries = 0
    status = "PASSED"
    try:
        res = structured_llm.invoke(messages)
    except Exception:
        retries = 1
        retry_llm = get_llm(temperature=0.0).with_structured_output(schema)
        res = retry_llm.invoke(messages)
    elapsed_ms = round((time.perf_counter() - t0) * 1000)
    _PROMPT_TELEMETRY.append(
        {
            "prompt": task_name,
            "schema": schema.__name__,
            "validation": status,
            "retries": retries,
            "latency_ms": elapsed_ms,
        }
    )
    return res


_PROMPT_TELEMETRY: list[dict[str, Any]] = []


def intake_node(state: AgentState) -> dict[str, Any]:
    """Step 1: Parse raw hiring request into a typed HiringRequest."""
    _PROMPT_TELEMETRY.clear()
    req = _structured_call(
        HiringRequest,
        "Extract the structured hiring request from the user's input. "
        "If location or role is vague, preserve it as-is so the clarity check can catch it.",
        f"Hiring request: {state['raw_request']}",
        task_name="intake_v1",
    )
    return {
        "hiring_request": req,
        "postings": [],
        "search_retries": 0,
        "api_warnings": [],
        "batch_analyses": [],
        "prompt_logs": [],
    }


def assess_clarity_node(state: AgentState) -> dict[str, Any]:
    """Step 2a: Decide whether the hiring request is clear enough to search."""
    req = state["hiring_request"]
    clarity = _structured_call(
        ClarityAssessment,
        "You are a Customer Success Manager's hiring intake assistant. "
        "Determine if the role AND location are specific enough to run a useful job market search. "
        "Mark is_clear=True whenever BOTH a recognizable job function/title (e.g. 'Data Analyst', "
        "'Full Stack Developer', 'full stack', 'Product Manager', 'Sales Rep') AND a specific city/remote "
        "(e.g. 'Bangalore', 'Mumbai', 'Austin, TX', 'London', 'Remote') are present — do NOT ask "
        "nitpicky questions about tech stack or seniority if the role+city are already searchable. "
        "Mark is_clear=False ONLY when the role is genuinely ambiguous across unrelated fields "
        "(e.g. 'Engineer' could be software/civil/mechanical, 'Manager', 'Analyst' with no domain) "
        "OR the location is too broad (e.g. an entire state like 'Texas' or country like 'US'). "
        "If ambiguous, ask 1-3 short, targeted clarifying questions.",
        f"Role: {req.role}\nLocation: {req.location}\nSeniority: {req.seniority}\nWork mode: {req.work_mode}",
    )
    return {"clarity": clarity}


def route_clarity(state: AgentState) -> str:
    """Conditional edge: pause for clarification if ambiguous, else proceed to planning."""
    clarity = state.get("clarity")
    if clarity and not clarity.is_clear and not state.get("user_clarification"):
        return "clarify"
    return "plan"


def clarify_node(state: AgentState) -> dict[str, Any]:
    """Step 2b: Pause the graph with interrupt() and resume with user's answers."""
    clarity = state["clarity"]
    answer = interrupt(
        {
            "reason": clarity.reason,
            "questions": clarity.questions,
        }
    )
    answer_str = str(answer).strip()

    # Refine the HiringRequest using the user's clarification
    req = state["hiring_request"]
    updated_req = _structured_call(
        HiringRequest,
        "Update the HiringRequest by incorporating the user's clarifying answers.",
        f"Original request: {req.model_dump_json()}\n"
        f"Questions asked: {clarity.questions}\n"
        f"User answers: {answer_str}",
    )
    return {
        "user_clarification": answer_str,
        "hiring_request": updated_req,
    }


def plan_search_node(state: AgentState) -> dict[str, Any]:
    """Step 3a: Draft a search plan (title variants, location, country code, date range)."""
    req = state["hiring_request"]
    plan = _structured_call(
        SearchPlan,
        "Create a focused job search plan. Provide 2-3 relevant job title variants, "
        "a normalized location, a 2-letter country_code (e.g. 'us', 'in', 'gb', 'ca', 'au', 'de'), "
        "date_range_days (default 30), and target_postings (default 30).",
        f"Hiring request: {req.model_dump_json()}",
    )
    return {"search_plan": plan}


def fetch_postings_node(state: AgentState) -> dict[str, Any]:
    """Step 3b: Use tool calling (bound search_jobs_api) to fetch & deduplicate postings."""
    plan = state["search_plan"]
    llm = get_llm(temperature=0.0).bind_tools([search_jobs_api])

    prompt = (
        f"Use the search_jobs_api tool to gather job postings for this search plan:\n"
        f"- Title variants: {plan.title_variants}\n"
        f"- Location: {plan.location}\n"
        f"- Country code: {plan.country_code}\n"
        f"- Max days old: {plan.date_range_days}\n"
        f"- Limit per call: {min(plan.target_postings, 50)}\n"
        "Call search_jobs_api for the primary title variant and up to 1-2 additional variants."
    )
    ai_msg = llm.invoke([SystemMessage(content="You are a job market data gatherer."), HumanMessage(content=prompt)])

    existing = {p["id"]: p for p in state.get("postings", [])}
    seen_keys = {
        (p.get("title", "").lower(), p.get("company", "").lower(), p.get("location", "").lower())
        for p in existing.values()
    }
    warnings: list[str] = []

    if ai_msg.tool_calls:
        for tc in ai_msg.tool_calls:
            try:
                results = search_jobs_api.invoke(tc["args"])
                for p in results:
                    key = (
                        p.get("title", "").lower(),
                        p.get("company", "").lower(),
                        p.get("location", "").lower(),
                    )
                    if p["id"] not in existing and key not in seen_keys:
                        existing[p["id"]] = p
                        seen_keys.add(key)
            except Exception as exc:
                warnings.append(f"Tool call failed: {exc}")
    else:
        # Fallback if model didn't emit tool calls
        try:
            results = search_jobs_api.invoke(
                {
                    "query": plan.title_variants[0],
                    "location": plan.location,
                    "country_code": plan.country_code,
                    "max_days_old": plan.date_range_days,
                    "limit": min(plan.target_postings, 50),
                }
            )
            for p in results:
                existing[p["id"]] = p
        except Exception as exc:
            warnings.append(f"Fallback tool call failed: {exc}")

    return {"postings": list(existing.values()), "api_warnings": warnings}


def route_postings(state: AgentState) -> str | list[Send]:
    """Conditional edge: broaden search (at most twice) if too few postings, else fan out batches."""
    postings = state.get("postings", [])
    retries = state.get("search_retries", 0)

    if len(postings) < MIN_POSTINGS_THRESHOLD and retries < MAX_RETRIES:
        return "broaden"

    req = state["hiring_request"]
    currency = req.currency or ("INR" if state["search_plan"].country_code == "in" else "USD")

    if not postings:
        return [
            Send(
                "analyse_batch",
                {
                    "batch_postings": [],
                    "target_currency": currency,
                    "role": req.role,
                    "location": req.location,
                },
            )
        ]

    batches = [postings[i : i + BATCH_SIZE] for i in range(0, len(postings), BATCH_SIZE)]
    return [
        Send(
            "analyse_batch",
            {
                "batch_postings": batch,
                "target_currency": currency,
                "role": req.role,
                "location": req.location,
            },
        )
        for batch in batches
    ]


def broaden_search_node(state: AgentState) -> dict[str, Any]:
    """Step 3c: Broaden the search plan when too few postings were found."""
    plan = state["search_plan"]
    retries = state.get("search_retries", 0) + 1

    broadened = _structured_call(
        SearchPlan,
        "The previous search returned too few postings. Broaden the search plan by "
        "widening title_variants to more common/general titles, expanding date_range_days (e.g. 60 or 90), "
        "or broadening location (e.g. to metro area, state, or 'Remote').",
        f"Previous plan: {plan.model_dump_json()}\n"
        f"Postings found so far: {len(state.get('postings', []))}\n"
        f"Retry attempt: {retries} of {MAX_RETRIES}",
    )
    return {"search_plan": broadened, "search_retries": retries}


def analyse_batch_node(state: BatchState) -> dict[str, Any]:
    """Step 4: Analyse a batch of postings across Demand, Compensation, and Skills."""
    batch = state["batch_postings"]
    if not batch:
        return {
            "batch_analyses": [
                BatchAnalysis(
                    posting_count=0,
                    recent_postings_count=0,
                    notes="No postings found after search retries.",
                )
            ]
        }

    # Compact representation to fit comfortably in context
    compact = [
        {
            "title": p.get("title"),
            "company": p.get("company"),
            "location": p.get("location"),
            "salary_min": p.get("salary_min"),
            "salary_max": p.get("salary_max"),
            "salary_currency": p.get("salary_currency"),
            "salary_period": p.get("salary_period"),
            "created": p.get("created"),
            "description": (p.get("description") or "")[:500],
        }
        for p in batch
    ]

    analysis = _structured_call(
        BatchAnalysis,
        f"Analyse this batch of {len(compact)} job postings for '{state['role']}' in '{state['location']}'.\n"
        f"1. Demand: count relevant postings, recent postings (last 14 days), and top employers.\n"
        f"2. Compensation: normalize any disclosed salaries to annual {state['target_currency']} midpoints "
        f"(e.g. hourly * 2080, monthly * 12). Count how many postings disclosed pay.\n"
        f"3. Skills: extract most-requested skills, counted AT MOST ONCE per posting, merging spelling variants "
        f"(e.g. 'Postgres' and 'PostgreSQL' -> 'PostgreSQL').",
        f"Postings batch:\n{compact}",
    )
    return {"batch_analyses": [analysis]}


def write_brief_node(state: AgentState) -> dict[str, Any]:
    """Step 5: Merge batch analyses and generate the structured MarketBrief + Markdown."""
    analyses = state.get("batch_analyses", [])
    req = state["hiring_request"]
    clarity = state.get("clarity")

    total_postings = sum(a.posting_count for a in analyses)
    total_recent = sum(a.recent_postings_count for a in analyses)
    total_disclosed = sum(a.disclosed_pay_count for a in analyses)

    all_salaries = sorted(s for a in analyses for s in a.annualized_salaries if s > 0)
    salary_stats = {}
    if all_salaries:
        median_sal = statistics.median(all_salaries)
        q1 = all_salaries[len(all_salaries) // 4]
        q3 = all_salaries[(3 * len(all_salaries)) // 4]
        salary_stats = {
            "median": round(median_sal, 2),
            "p25": round(q1, 2),
            "p75": round(q3, 2),
            "disclosed_count": total_disclosed,
            "disclosed_pct": round((total_disclosed / max(total_postings, 1)) * 100, 1),
        }

    employer_totals: dict[str, int] = {}
    skill_totals: dict[str, int] = {}
    for a in analyses:
        for e in a.top_employers:
            employer_totals[e.company] = employer_totals.get(e.company, 0) + e.count
        for s in a.skills_counts:
            skill_totals[s.skill] = skill_totals.get(s.skill, 0) + s.count

    top_employers = sorted(employer_totals.items(), key=lambda x: x[1], reverse=True)[:10]
    top_skills = sorted(skill_totals.items(), key=lambda x: x[1], reverse=True)[:15]

    brief = _structured_call(
        MarketBrief,
        "Generate a concise, evidence-backed Talent Market Brief for a Customer Success Manager to hand to a client.\n"
        "Confidence tag thresholds:\n"
        "- High: >= 20 supporting postings with consistent evidence\n"
        "- Medium: 8-19 supporting postings or mixed evidence\n"
        "- Low: < 8 supporting postings (directional only)\n"
        "Hiring outlook must be exactly one of: 'Favourable', 'Competitive', or 'Hard to fill' with a one-line reason.\n"
        "Every number must trace back to the aggregated data provided.",
        f"Hiring Request: {req.model_dump_json()}\n"
        f"Total relevant postings: {total_postings} (recent 14d: {total_recent})\n"
        f"Search retries used: {state.get('search_retries', 0)}\n"
        f"Questions asked: {clarity.questions if clarity and not clarity.is_clear else []}\n"
        f"User answers: {state.get('user_clarification') or 'N/A'}\n"
        f"Salary stats: {salary_stats}\n"
        f"Top employers: {top_employers}\n"
        f"Top skills: {top_skills}\n"
        f"API warnings: {state.get('api_warnings', [])}",
    )

    md = brief_to_markdown(brief, role=req.role, location=req.location)
    logs = list(_PROMPT_TELEMETRY)
    _PROMPT_TELEMETRY.clear()
    return {"market_brief": brief, "markdown_brief": md, "prompt_logs": logs}


def build_graph():
    """Compile and return the LangGraph StateGraph with MemorySaver checkpointer."""
    builder = StateGraph(AgentState)

    builder.add_node("intake", intake_node)
    builder.add_node("assess_clarity", assess_clarity_node)
    builder.add_node("clarify", clarify_node)
    builder.add_node("plan_search", plan_search_node)
    builder.add_node("fetch_postings", fetch_postings_node)
    builder.add_node("broaden_search", broaden_search_node)
    builder.add_node("analyse_batch", analyse_batch_node)
    builder.add_node("write_brief", write_brief_node)

    builder.add_edge(START, "intake")
    builder.add_edge("intake", "assess_clarity")
    builder.add_conditional_edges(
        "assess_clarity",
        route_clarity,
        {"clarify": "clarify", "plan": "plan_search"},
    )
    builder.add_edge("clarify", "plan_search")
    builder.add_edge("plan_search", "fetch_postings")
    builder.add_conditional_edges(
        "fetch_postings",
        route_postings,
        {"broaden": "broaden_search", "analyse_batch": "analyse_batch"},
    )
    builder.add_edge("broaden_search", "fetch_postings")
    builder.add_edge("analyse_batch", "write_brief")
    builder.add_edge("write_brief", END)

    return builder.compile(checkpointer=MemorySaver())
