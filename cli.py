"""CLI runner for the Talent Market Scout Agent."""

import argparse
import json
import uuid
from pathlib import Path
from langgraph.types import Command

from talent_scout.graph import build_graph


def run_cli(request: str, out_dir: str | None = None) -> None:
    graph = build_graph()
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    print(f"\n[Scout] Starting run (thread={thread_id[:8]})...")
    result = graph.invoke({"raw_request": request}, config=config)

    # Handle human-in-the-loop interrupt if present
    while "__interrupt__" in result and result["__interrupt__"]:
        intr = result["__interrupt__"][0].value
        print(f"\n[Scout] Clarification needed: {intr.get('reason', '')}")
        for i, q in enumerate(intr.get("questions", []), 1):
            print(f"  {i}. {q}")
        answer = input("\nYour answer: ").strip()
        result = graph.invoke(Command(resume=answer), config=config)

    md = result.get("markdown_brief", "")
    brief = result.get("market_brief")

    print("\n" + "=" * 60)
    print(md)
    print("=" * 60)

    if out_dir and brief:
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "brief.md").write_text(md, encoding="utf-8")
        (out_path / "brief.json").write_text(brief.model_dump_json(indent=2), encoding="utf-8")
        (out_path / "postings.json").write_text(
            json.dumps(result.get("postings", []), indent=2), encoding="utf-8"
        )
        print(f"\n[Scout] Saved brief.md, brief.json, and postings.json to {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Talent Market Scout Agent CLI")
    parser.add_argument("request", nargs="?", help="Hiring request, e.g. 'Data Analyst, Bangalore'")
    parser.add_argument("--out", help="Optional directory to save brief.md and brief.json")
    args = parser.parse_args()

    req = args.request or input("Enter hiring request (e.g. 'Data Analyst, Bangalore'): ").strip()
    run_cli(req, out_dir=args.out)
