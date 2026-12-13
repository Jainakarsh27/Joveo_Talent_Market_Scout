# Talent Market Scout Agent — Technical Write-Up

## 1. Architecture
The agent is implemented as an explicit LangGraph `StateGraph` (`talent_scout/graph.py`) backed by a typed `AgentState` (`TypedDict` in `talent_scout/state.py`):
- **`intake` → `assess_clarity`**: Parses the raw hiring request into a `HiringRequest` Pydantic model and evaluates whether both role and location are specific enough to search.
- **Conditional edge `route_clarity`**: Routes to `clarify` if ambiguous (and not yet answered), otherwise directly to `plan_search`.
- **`plan_search` → `fetch_postings`**: Drafts a `SearchPlan` (title variants, normalized location, country code, date range) and invokes an LLM bound with the `@tool` `search_jobs_api`. Postings are deduplicated by `(title, company, location)` and `id`.
- **Conditional edge `route_postings`**: If fewer than 10 unique postings are found and `search_retries < 2`, routes to `broaden_search` and loops back to `fetch_postings`. Otherwise, fans out via LangGraph's `Send` API to parallel `analyse_batch` workers (batch size 50), allowing >200 postings to be processed without overflowing the context window.
- **`write_brief`**: Merges `BatchAnalysis` results, computes median/IQR salary statistics, and generates a `MarketBrief` via `with_structured_output`, rendered to both JSON and Markdown.

## 2. Human-in-the-Loop
When `assess_clarity` flags an ambiguous request (e.g., `"Engineer, Texas"`), `clarify_node` calls LangGraph's `interrupt({"reason": ..., "questions": ...})`. The `MemorySaver` checkpointer persists the graph state under `thread_id`. Both the CLI (`cli.py`) and Streamlit UI (`app.py`) detect `__interrupt__`, display the 1–3 targeted questions, and resume execution on the same thread with `Command(resume=user_answer)`. The answer is then used to refine `HiringRequest` before planning the search.

## 3. Failure Modes
- **Sparse or missing salary data**: Many job boards omit pay. The agent tracks `disclosed_pay_count` explicitly and assigns `Low` confidence when <8 postings disclose pay, rather than fabricating bands.
- **Vague user answers on resume**: If a user answers `"any"` to a clarifying question, `clarify_node` still updates `user_clarification` so the graph does not loop infinitely, and `plan_search` proceeds with broader defaults.
- **API rate limits / malformed LLM output**: `search_jobs_api` retries once on HTTP 429/timeout and falls back to public no-key APIs (Arbeitnow/Remotive) if Adzuna is unavailable. `_structured_call` retries once at `temperature=0.0` if structured output parsing fails.

## 4. What's Next
- Swap `MemorySaver` for a persistent SQLite/Postgres checkpointer so paused runs survive server restarts.
- Add a LangGraph `Store` for long-term user preferences (e.g., default currency, preferred publishers).
- Add a second optional `interrupt()` to let the CSM approve or edit the `SearchPlan` before fetching.
