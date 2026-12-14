# Talent Market Scout Agent

A human-in-the-loop AI agent built with **LangGraph** and **LangChain** that turns a hiring request into an evidence-backed talent market brief (JSON + Markdown) for Customer Success Managers.

## Features
- **Explicit LangGraph `StateGraph`** with typed `AgentState` and `MemorySaver` checkpointer.
- **Human-in-the-Loop Clarification (`interrupt()` / `Command(resume=...)`)**: Automatically detects ambiguous requests (e.g., `"Engineer, Texas"`) and pauses to ask 1–3 targeted questions before resuming on the same thread.
- **Tool Calling (`@tool`)**: Binds `search_jobs_api` to the LLM, supporting **Adzuna** (recommended) with automatic fallback to public no-key APIs (**Arbeitnow** and **Remotive**).
- **Bounded Search Broadening**: Automatically broadens title variants, date range, or location up to **2 retries** when fewer than 10 postings are found.
- **Parallel Batch Analysis (`Send` API)**: Splits large result sets (>200 postings) into batches of 50, analyzes them in parallel across Demand, Compensation, and Skills, and merges them into a Pydantic-structured `MarketBrief`.
- **CLI & Minimal Web UI**: Run via `cli.py` or `streamlit run app.py`.

## Setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and add at least one LLM API key (`OPENAI_API_KEY`, `GEMINI_API_KEY`, or `ANTHROPIC_API_KEY`). Optionally add `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` (free at [developer.adzuna.com](https://developer.adzuna.com/)).

## Usage

### CLI
```bash
python cli.py "Data Analyst, Bangalore" --out samples/clear_run
python cli.py "Engineer, Texas" --out samples/ambiguous_run
```

### Web UI (FastAPI + Tailwind SPA — Recommended)
```bash
uvicorn server:app --host 0.0.0.0 --port 8501
```
Then open `http://localhost:8501`.

### Alternative Streamlit UI
```bash
streamlit run app.py
```

### Tests
```bash
pytest
```

## Sample Runs & Visual Previews

| Sample Run | Flow Type | Postings Analysed | Median / Salary Band | Hiring Outlook |
| :--- | :--- | :---: | :--- | :--- |
| `samples/clear_run` | Clear (`Data Analyst, Bangalore`) | 29 | 1,450,000–1,600,000 INR/yr | Competitive |
| `samples/ambiguous_run` | Ambiguous HITL (`Engineer, Texas` → `Software Engineer, Austin, TX`) | 30 | $126,806–$200,000 USD/yr | Competitive |

### Clear Run Preview (`Data Analyst, Bangalore`)
![Clear Run Brief](docs/images/bangalore_brief.png)

### Human-in-the-Loop Pause & Resume (`Engineer, Texas`)
![Texas HITL Resume](docs/images/texas_hitl.png)

### Side-by-Side Market Comparison
![Compare Markets](docs/images/compare_markets.png)

## Known Limitations
- **Salary normalization**: Without Adzuna keys, fallback APIs (Arbeitnow/Remotive) rarely include structured salary fields, resulting in lower compensation confidence.
- **In-memory checkpointing**: Uses `MemorySaver`, so paused threads do not persist across process restarts.
- **Rate limits**: Free-tier Adzuna/LLM keys may hit rate limits on very broad queries; the agent retries once on transient errors and degrades gracefully.
