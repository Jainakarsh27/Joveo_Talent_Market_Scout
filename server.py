"""FastAPI backend serving the Talent Market Scout SPA and LangGraph API."""

import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from langgraph.types import Command
from pydantic import BaseModel

from talent_scout.graph import build_graph

app = FastAPI(title="Talent Market Scout API")
GRAPH = build_graph()

STATIC_DIR = Path(__file__).parent / "static"
SAMPLES_DIR = Path(__file__).parent / "samples"

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class ScoutRequest(BaseModel):
    request: str


class ResumeRequest(BaseModel):
    thread_id: str
    answer: str


def _serialize_run(res: dict[str, Any], thread_id: str) -> dict[str, Any]:
    """Convert LangGraph state output into JSON-safe payload for the frontend."""
    if "__interrupt__" in res and res["__interrupt__"]:
        intr = res["__interrupt__"][0].value
        return {
            "status": "interrupted",
            "thread_id": thread_id,
            "reason": intr.get("reason", ""),
            "questions": intr.get("questions", []),
            "flight_path": ["intake", "assess_clarity", "clarify ⏸"],
        }

    brief = res.get("market_brief")
    req = res.get("hiring_request")
    analyses = res.get("batch_analyses", [])
    postings = res.get("postings", [])
    prompt_logs = res.get("prompt_logs", [])

    skill_totals: dict[str, int] = {}
    emp_totals: dict[str, int] = {}
    for a in analyses:
        for s in a.skills_counts:
            skill_totals[s.skill] = skill_totals.get(s.skill, 0) + s.count
        for e in a.top_employers:
            emp_totals[e.company] = emp_totals.get(e.company, 0) + e.count

    flight_path = ["intake", "assess_clarity"]
    if brief and brief.run_notes.questions_asked:
        flight_path.append("clarify ⏸")
    flight_path.extend(["plan_search", "fetch_postings", "tools (Adzuna)"])
    if brief and brief.run_notes.search_retries > 0:
        flight_path.append(f"broaden ↺ ({brief.run_notes.search_retries}x)")
    flight_path.extend(["analyse_batch (Send)", "write_brief"])

    return {
        "status": "completed",
        "thread_id": thread_id,
        "role": req.role if req else "",
        "location": req.location if req else "",
        "brief": brief.model_dump() if brief else None,
        "markdown": res.get("markdown_brief", ""),
        "skills": sorted(skill_totals.items(), key=lambda x: x[1], reverse=True),
        "employers": sorted(emp_totals.items(), key=lambda x: x[1], reverse=True),
        "postings": postings,
        "prompt_logs": prompt_logs,
        "flight_path": flight_path,
    }


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/samples")
def get_samples():
    """Return both pre-generated sample runs from samples/."""
    out = {}
    for key in ["clear_run", "ambiguous_run"]:
        p = SAMPLES_DIR / key / "brief.json"
        md_p = SAMPLES_DIR / key / "brief.md"
        if p.exists():
            out[key] = {
                "brief": json.loads(p.read_text(encoding="utf-8")),
                "markdown": md_p.read_text(encoding="utf-8") if md_p.exists() else "",
            }
    return out


@app.post("/api/scout")
def start_scout(body: ScoutRequest):
    if not body.request.strip():
        raise HTTPException(status_code=400, detail="Hiring request cannot be empty.")
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    res = GRAPH.invoke({"raw_request": body.request.strip()}, config=config)
    return _serialize_run(res, thread_id)


@app.post("/api/resume")
def resume_scout(body: ResumeRequest):
    config = {"configurable": {"thread_id": body.thread_id}}
    res = GRAPH.invoke(Command(resume=body.answer.strip()), config=config)
    return _serialize_run(res, body.thread_id)
