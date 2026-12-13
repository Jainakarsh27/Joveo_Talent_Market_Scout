"""Typed LangGraph state schemas for Talent Market Scout."""

import operator
from typing import Annotated, Any, Optional, TypedDict

from talent_scout.models import BatchAnalysis, ClarityAssessment, HiringRequest, MarketBrief, SearchPlan


class AgentState(TypedDict):
    """Main graph state, explainable field by field."""

    # Raw user input & normalized request
    raw_request: str
    hiring_request: Optional[HiringRequest]

    # Step 2: Human-in-the-loop clarification
    clarity: Optional[ClarityAssessment]
    user_clarification: Optional[str]

    # Step 3: Search planning & gathering
    search_plan: Optional[SearchPlan]
    postings: list[dict[str, Any]]
    search_retries: int
    api_warnings: Annotated[list[str], operator.add]

    # Step 4: Parallel batch analysis (accumulated via Send API)
    batch_analyses: Annotated[list[BatchAnalysis], operator.add]

    # Step 5: Final structured output
    market_brief: Optional[MarketBrief]
    markdown_brief: Optional[str]

    # Prompt Evaluation Lab telemetry
    prompt_logs: Annotated[list[dict[str, Any]], operator.add]


class BatchState(TypedDict):
    """State passed to each parallel batch analysis worker via Send()."""

    batch_postings: list[dict[str, Any]]
    target_currency: str
    role: str
    location: str
