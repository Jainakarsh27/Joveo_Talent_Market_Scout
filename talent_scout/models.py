"""Pydantic schemas for the Talent Market Scout Agent."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class HiringRequest(BaseModel):
    """Normalized hiring request."""

    role: str = Field(..., description="Target job title or role, e.g. 'Data Analyst'")
    location: str = Field(..., description="Target city, state, country, or 'Remote'")
    seniority: Optional[str] = Field(None, description="e.g. Junior, Mid, Senior, Lead")
    work_mode: Optional[str] = Field(None, description="Remote, Hybrid, or On-site")
    currency: Optional[str] = Field(None, description="Preferred currency code, e.g. USD, INR, GBP")


class ClarityAssessment(BaseModel):
    """LLM assessment of whether the hiring request is clear enough to search."""

    is_clear: bool = Field(..., description="True if role and location are specific enough to search.")
    questions: list[str] = Field(
        default_factory=list,
        description="1 to 3 targeted clarifying questions if is_clear is False.",
        max_length=3,
    )
    reason: str = Field(..., description="Brief explanation of why the request is clear or ambiguous.")


class SearchPlan(BaseModel):
    """Structured search plan for gathering job postings."""

    title_variants: list[str] = Field(
        ..., description="2 to 4 job title variants to search, e.g. ['Data Analyst', 'BI Analyst']"
    )
    location: str = Field(..., description="Normalized location string for the search")
    country_code: str = Field(
        default="us",
        description="2-letter ISO country code for Adzuna (e.g., us, in, gb, ca, au, de)",
    )
    date_range_days: int = Field(default=30, description="Lookback window in days")
    target_postings: int = Field(default=30, description="Target number of postings to gather")
    rationale: str = Field(default="", description="Brief rationale for this search plan")


class JobPosting(BaseModel):
    """Normalized job posting from a jobs API."""

    id: str
    title: str
    company: str = "Unknown"
    location: str = "Unknown"
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    salary_period: Optional[str] = None  # annual, hourly, monthly
    description: str = ""
    created: Optional[str] = None
    url: Optional[str] = None
    source: str = "unknown"


class EmployerCount(BaseModel):
    company: str
    count: int


class SkillCount(BaseModel):
    skill: str
    count: int


class BatchAnalysis(BaseModel):
    """Analysis of a single batch of job postings."""

    posting_count: int = Field(..., description="Number of relevant postings in this batch")
    recent_postings_count: int = Field(
        ..., description="Number of postings created within the last 14 days (if dates available)"
    )
    top_employers: list[EmployerCount] = Field(default_factory=list)
    annualized_salaries: list[float] = Field(
        default_factory=list,
        description="Midpoint annual salaries normalized to the target currency",
    )
    disclosed_pay_count: int = Field(
        default=0, description="Number of postings in this batch that disclosed pay"
    )
    skills_counts: list[SkillCount] = Field(
        default_factory=list,
        description="Normalized skills counted at most once per posting in this batch",
    )
    notes: str = Field(default="", description="Any data quality or currency conversion notes")


class Insight(BaseModel):
    """A single evidence-backed market insight."""

    category: Literal["Demand & Volume", "Compensation", "Skills"]
    finding: str = Field(..., description="Specific, data-backed finding")
    confidence: Literal["High", "Medium", "Low"] = Field(
        ...,
        description="High (>=20 postings, consistent), Medium (8-19 postings or mixed), Low (<8 postings)",
    )
    supporting_postings: int = Field(..., description="Number of postings backing this insight")


class Recommendations(BaseModel):
    """Actionable recommendations for the client."""

    suggested_title: str = Field(..., description="Recommended job title to use")
    salary_band: str = Field(..., description="Recommended salary band with currency and period")
    top_skills: list[str] = Field(..., description="Top 5-8 skills to lead the job description with")


class RunNotes(BaseModel):
    """Audit trail of the agent run."""

    questions_asked: list[str] = Field(default_factory=list)
    user_answers: str = Field(default="")
    postings_analysed: int = Field(..., description="Total unique relevant postings analysed")
    search_retries: int = Field(default=0, description="Number of search broadening retries used")
    assumptions: list[str] = Field(default_factory=list)


class MarketBrief(BaseModel):
    """Final structured talent market brief."""

    summary: str = Field(..., description="2-3 sentences on the market for this role and location")
    insights: list[Insight] = Field(..., description="Evidence-backed insights across demand, pay, and skills")
    recommendations: Recommendations
    hiring_outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    outlook_reason: str = Field(..., description="One-line reason for the hiring outlook")
    run_notes: RunNotes


def brief_to_markdown(brief: MarketBrief, role: str = "", location: str = "") -> str:
    """Render a MarketBrief Pydantic model as clean, client-ready Markdown."""
    header = f"# Talent Market Brief: {role} ({location})" if role else "# Talent Market Brief"
    lines = [
        header,
        "",
        "## Summary",
        brief.summary,
        "",
        f"## Hiring Outlook: **{brief.hiring_outlook}**",
        f"> {brief.outlook_reason}",
        "",
        "## Key Market Insights",
    ]
    for ins in brief.insights:
        lines.append(
            f"- **[{ins.category}]** ({ins.confidence} confidence · {ins.supporting_postings} postings): {ins.finding}"
        )

    lines.extend(
        [
            "",
            "## Recommendations",
            f"- **Suggested Job Title:** {brief.recommendations.suggested_title}",
            f"- **Recommended Salary Band:** {brief.recommendations.salary_band}",
            f"- **Top Skills to Lead With:** {', '.join(brief.recommendations.top_skills)}",
            "",
            "## Run Notes",
            f"- **Postings Analysed:** {brief.run_notes.postings_analysed}",
            f"- **Search Broadening Retries:** {brief.run_notes.search_retries}",
        ]
    )
    if brief.run_notes.questions_asked:
        lines.append(f"- **Clarifying Questions Asked:** {'; '.join(brief.run_notes.questions_asked)}")
        lines.append(f"- **User Answers:** {brief.run_notes.user_answers}")
    if brief.run_notes.assumptions:
        lines.append("- **Assumptions & Caveats:**")
        for a in brief.run_notes.assumptions:
            lines.append(f"  - {a}")

    return "\n".join(lines) + "\n"
