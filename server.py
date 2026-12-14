"""FastAPI backend serving the Talent Market Scout SPA, Auth, and LangGraph API."""

import base64
import hashlib
import json
import os
import secrets
import uuid
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from langgraph.types import Command
from pydantic import BaseModel

from talent_scout.graph import build_graph

load_dotenv()

app = FastAPI(title="Talent Market Scout API")
GRAPH = build_graph()

STATIC_DIR = Path(__file__).parent / "static"
SAMPLES_DIR = Path(__file__).parent / "samples"
USERS_DB: dict[str, dict[str, str]] = {}
USER_HISTORY: dict[str, list[dict[str, Any]]] = {}

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class ScoutRequest(BaseModel):
    request: str


class ResumeRequest(BaseModel):
    thread_id: str
    answer: str


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    role: str = "CSM"


class LoginRequest(BaseModel):
    email: str
    password: str


class GoogleAuthRequest(BaseModel):
    credential: str


class SaveRunRequest(BaseModel):
    email: str
    run_data: dict[str, Any]


def _hash_password(password: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()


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

    # Deterministically count employers directly from deduplicated postings
    for p in postings:
        comp = (p.get("company") or "").strip()
        if comp and comp.lower() != "unknown":
            emp_totals[comp] = emp_totals.get(comp, 0) + 1
    if not emp_totals:
        for a in analyses:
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


@app.get("/api/health")
def health():
    llm_ok = bool(os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("ANTHROPIC_API_KEY"))
    adzuna_ok = bool(os.getenv("ADZUNA_APP_ID") and os.getenv("ADZUNA_APP_KEY"))
    return {
        "status": "ok",
        "llm_configured": llm_ok,
        "gemini_model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        "adzuna_configured": adzuna_ok,
    }


@app.get("/api/auth/config")
def auth_config():
    cid = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    configured = bool(cid and not cid.startswith("your-google-oauth"))
    return {"google_client_id": cid if configured else ""}


@app.post("/api/auth/register")
def register(body: RegisterRequest):
    email = body.email.strip().lower()
    if not email or not body.password or not body.name.strip():
        raise HTTPException(status_code=400, detail="Name, email, and password are required.")
    if email in USERS_DB:
        raise HTTPException(status_code=409, detail="Account already exists. Please sign in.")
    salt = secrets.token_hex(8)
    USERS_DB[email] = {
        "name": body.name.strip(),
        "email": email,
        "role": body.role.strip() or "CSM",
        "salt": salt,
        "pw_hash": _hash_password(body.password, salt),
    }
    return {"name": USERS_DB[email]["name"], "email": email, "role": USERS_DB[email]["role"], "provider": "local"}


@app.post("/api/auth/login")
def login(body: LoginRequest):
    email = body.email.strip().lower()
    user = USERS_DB.get(email)
    if not user or _hash_password(body.password, user["salt"]) != user["pw_hash"]:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return {"name": user["name"], "email": email, "role": user["role"], "provider": "local"}


@app.post("/api/auth/google")
def google_login(body: GoogleAuthRequest):
    """Verify Google Identity Services JWT credential."""
    cid = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    if not cid or cid.startswith("your-google-oauth"):
        raise HTTPException(status_code=400, detail="GOOGLE_CLIENT_ID is not configured in .env")
    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests as grequests

        info = id_token.verify_oauth2_token(body.credential, grequests.Request(), cid)
        return {
            "name": info.get("name", "Google User"),
            "email": info.get("email", ""),
            "role": "Google SSO",
            "picture": info.get("picture", ""),
            "provider": "google",
        }
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"Google token verification failed: {exc}")


@app.get("/api/history")
def get_user_history(email: str):
    return {"runs": USER_HISTORY.get(email.strip().lower(), [])}


@app.post("/api/history")
def save_user_history(body: SaveRunRequest):
    em = body.email.strip().lower()
    if not em:
        raise HTTPException(status_code=400, detail="Email required")
    runs = USER_HISTORY.setdefault(em, [])
    runs.insert(0, body.run_data)
    USER_HISTORY[em] = runs[:20]
    return {"saved": len(USER_HISTORY[em])}


@app.get("/api/samples")
def get_samples():
    """Return both pre-generated sample runs from samples/ including raw postings."""
    out = {}
    for key in ["clear_run", "ambiguous_run"]:
        p = SAMPLES_DIR / key / "brief.json"
        md_p = SAMPLES_DIR / key / "brief.md"
        post_p = SAMPLES_DIR / key / "postings.json"
        if p.exists():
            postings = json.loads(post_p.read_text(encoding="utf-8")) if post_p.exists() else []
            out[key] = {
                "brief": json.loads(p.read_text(encoding="utf-8")),
                "markdown": md_p.read_text(encoding="utf-8") if md_p.exists() else "",
                "postings": postings,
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


NODE_LABELS = {
    "intake": "01 · Parsing Hiring Request into Typed State",
    "assess_clarity": "02 · Checking Request Clarity (Conditional Route)",
    "clarify": "02b · Human-in-the-Loop Clarification Applied",
    "plan_search": "03 · Generating Adaptive Search Plan",
    "fetch_postings": "04 · Calling Adzuna Jobs API (@tool) & Deduplicating",
    "broaden_search": "04b · Broadening Search Strategy (Retry Loop)",
    "analyse_batch": "05 · Parallel Batch Analysis (LangGraph Send API)",
    "write_brief": "06 · Synthesizing Pydantic Market Brief & Markdown",
}


def _sse_stream(input_obj: Any, thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    yield f"data: {json.dumps({'type': 'start', 'thread_id': thread_id})}\n\n"
    try:
        for chunk in GRAPH.stream(input_obj, config=config, stream_mode="updates"):
            for node_name in chunk.keys():
                if node_name == "__interrupt__":
                    continue
                payload = {
                    "type": "node",
                    "node": node_name,
                    "label": NODE_LABELS.get(node_name, node_name),
                }
                yield f"data: {json.dumps(payload)}\n\n"

        # Inspect final checkpointed state
        state_snap = GRAPH.get_state(config)
        vals = dict(state_snap.values)
        if state_snap.tasks and any(t.interrupts for t in state_snap.tasks):
            intr = [t.interrupts[0] for t in state_snap.tasks if t.interrupts][0]
            vals["__interrupt__"] = [intr]
        final_payload = _serialize_run(vals, thread_id)
        final_payload["type"] = "final"
        yield f"data: {json.dumps(final_payload)}\n\n"
    except Exception as exc:
        yield f"data: {json.dumps({'type': 'error', 'detail': str(exc)})}\n\n"


@app.post("/api/scout/stream")
def start_scout_stream(body: ScoutRequest):
    if not body.request.strip():
        raise HTTPException(status_code=400, detail="Hiring request cannot be empty.")
    thread_id = str(uuid.uuid4())
    return StreamingResponse(
        _sse_stream({"raw_request": body.request.strip()}, thread_id),
        media_type="text/event-stream",
    )


@app.post("/api/resume/stream")
def resume_scout_stream(body: ResumeRequest):
    return StreamingResponse(
        _sse_stream(Command(resume=body.answer.strip()), body.thread_id),
        media_type="text/event-stream",
    )
