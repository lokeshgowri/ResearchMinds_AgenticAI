"""Run two live ResearchMind scenarios and save redacted submission evidence."""

import asyncio
import json
import os
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import stream_research_with_mcp


OUTPUT = Path("artifacts/sample_runs")
TOPIC = (
    "Recent public developments in agentic AI frameworks and tool-use orchestration; "
    "summarize dated findings and cite primary sources where available."
)


async def run_case(label: str, inject_failure: bool) -> dict:
    events = []
    results = {"search": [], "reader": [], "report": "", "critique": None}
    recovery = []
    error = None
    try:
        async for update in stream_research_with_mcp(TOPIC, "", inject_failure):
            for node, state in update.items():
                if node == "orchestrator":
                    events.append({
                        "type": "plan",
                        "action": state.get("_route", ""),
                        "instruction": state.get("next_instruction", ""),
                    })
                for event in state.get("recovery_events", []):
                    recovery.append(event)
                    events.append({"type": "recovery", "message": event})
                if "search_notes" in state:
                    notes = state["search_notes"]
                    results["search"].extend(notes)
                    failed = any(note.startswith("Search failed after one retry:") for note in notes)
                    events.append({"type": "tool", "tool": "web_search", "status": "failed" if failed else "completed"})
                if "scraped_notes" in state:
                    results["reader"].extend(state["scraped_notes"])
                    events.append({"type": "tool", "tool": "scrape_url", "status": "completed"})
                if "report" in state:
                    results["report"] = state["report"]
                    events.append({"type": "writer", "status": "drafted_or_revised"})
                if "critique" in state:
                    results["critique"] = state["critique"]
                    events.append({
                        "type": "critic",
                        "score": state["critique"].get("score"),
                        "decision": state["critique"].get("decision"),
                        "verdict": state["critique"].get("verdict"),
                    })
    except Exception as exc:  # Persist a visible failure record without leaking credentials.
        details = traceback.format_exc()
        for secret_name in ("GEMINI_API_KEY", "TAVILY_API_KEY", "SMTP_APP_PASSWORD"):
            secret = os.getenv(secret_name)
            if secret:
                details = details.replace(secret, "<redacted>")
        error = {"type": type(exc).__name__, "message": details[-5000:]}

    log = {
        "run_label": label,
        "run_type": "live_api_run_with_injected_timeout" if inject_failure else "live_api_run",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "topic": TOPIC,
        "completed": error is None and bool(results["report"]),
        "failure_injection_enabled": inject_failure,
        "events": events,
        "recovery_events": recovery,
        "search_results": results["search"],
        "scraped_sources": results["reader"],
        "critic": results["critique"],
        "error": error,
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / f"{label}.json").write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
    if results["report"]:
        (OUTPUT / f"{label}_report.md").write_text(results["report"], encoding="utf-8")
    return log


async def main():
    normal = await run_case("run_01_normal", False)
    runs = [normal]
    if normal["completed"]:
        runs.append(await run_case("run_02_recovery", True))
    for run in runs:
        print(f"{run['run_label']}: completed={run['completed']}; events={len(run['events'])}; recovery_events={len(run['recovery_events'])}")
        if run["error"]:
            print(f"  error={run['error']['type']}:\n{run['error']['message']}")


if __name__ == "__main__":
    asyncio.run(main())
