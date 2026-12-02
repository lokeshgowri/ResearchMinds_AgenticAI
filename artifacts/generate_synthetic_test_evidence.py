"""Exercise the real LangGraph with deterministic mock model/tool adapters.

These artifacts are synthetic test traces, not live research runs or model metrics.
"""

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pipeline


OUT = Path(__file__).resolve().parent / "sample_runs"
TOPIC = "How do agentic systems plan and use tools? (synthetic test topic)"
FAKE_RESULTS = (
    "Title: Example agent workflow (MOCK DATA)\n"
    "URL: https://example.test/agentic-workflow\n"
    "Snippet: A fictional page used only to exercise orchestration."
)
FAKE_PAGE = (
    "MOCK PAGE: This is synthetic evidence for a local graph test. "
    "It makes no claims about a real product or publication."
)
FAKE_REPORT = (
    "# Synthetic Research Brief\n\n"
    "This report is mock output for testing the workflow only.\n\n"
    "## Findings\n- The planner selected search, then source reading.\n"
    "- The mocked source was https://example.test/agentic-workflow.\n\n"
    "## Limitations\nThis is not a live research result."
)


class MockTool:
    def __init__(self, name):
        self.name = name
        self.calls = 0

    async def ainvoke(self, args):
        self.calls += 1
        return FAKE_RESULTS if self.name == "web_search" else FAKE_PAGE


class MockAgent:
    def __init__(self, tool, tool_args):
        self.tool = tool
        self.tool_args = tool_args

    async def ainvoke(self, payload):
        output = await self.tool.ainvoke(self.tool_args)
        return {"messages": [SimpleNamespace(content=output)]}


class MockChain:
    async def ainvoke(self, payload):
        return payload


class MockCritic:
    async def ainvoke(self, payload):
        return SimpleNamespace(model_dump=lambda: {
            "score": 9,
            "decision": "approve",
            "strengths": ["Workflow reached review with a report."],
            "areas_to_improve": [],
            "verdict": "Synthetic workflow test passed; factual accuracy not evaluated.",
        })


class MockOrchestrator:
    async def ainvoke(self, payload):
        has_search = payload["search_notes"] not in ("", "None yet.")
        has_scrape = payload["scraped_notes"] not in ("", "None yet.")
        if has_search and has_scrape:
            action = "write_report"
            instruction = "Draft from the synthetic search and page evidence."
        elif has_search:
            action = "scrape_url"
            instruction = "Read https://example.test/agentic-workflow"
        else:
            action = "search_more"
            instruction = "Search the synthetic test topic."
        return SimpleNamespace(next_action=action, instruction=instruction)


class MockWriter:
    async def ainvoke(self, payload):
        return FAKE_REPORT


async def run_case(label: str, inject_timeout: bool):
    search = MockTool("web_search")
    scrape = MockTool("scrape_url")
    saved = {
        "build_search_agent": pipeline.build_search_agent,
        "build_reader_agent": pipeline.build_reader_agent,
        "orchestrator_chain": pipeline.orchestrator_chain,
        "writer_chain": pipeline.writer_chain,
        "critic_chain": pipeline.critic_chain,
        "ainvoke_with_rate_limit_retry": pipeline.ainvoke_with_rate_limit_retry,
    }
    pipeline.build_search_agent = lambda tools: MockAgent(search, {"query": TOPIC})
    pipeline.build_reader_agent = lambda tools: MockAgent(scrape, {"url": "https://example.test/agentic-workflow"})
    pipeline.orchestrator_chain = MockOrchestrator()
    pipeline.writer_chain = MockWriter()
    pipeline.critic_chain = MockCritic()

    async def direct_invoke(runnable, payload):
        return await runnable.ainvoke(payload)

    pipeline.ainvoke_with_rate_limit_retry = direct_invoke
    events = []
    notes = {"search": [], "reader": [], "report": "", "critique": None}
    tools = [search, scrape, MockTool("send_research_email")]
    graph = pipeline.build_research_graph(tools)
    initial = {
        "topic": TOPIC,
        "recipient_email": "",
        "search_notes": [],
        "scraped_notes": [],
        "next_instruction": "",
        "_route": "",
        "report": "",
        "critique": {},
        "delivery_status": "",
        "revision_count": 0,
        "research_steps": 0,
        "simulate_failure": inject_timeout,
        "failure_injected": False,
        "recovery_events": [],
    }
    try:
        async for update in graph.astream(initial, stream_mode="updates"):
            for node, state in update.items():
                if node == "orchestrator":
                    events.append({"type": "plan", "action": state.get("_route"), "instruction": state.get("next_instruction")})
                for message in state.get("recovery_events", []):
                    events.append({"type": "recovery", "message": message, "label": "EXPECTED_RECOVERY"})
                if "search_notes" in state:
                    notes["search"].extend(state["search_notes"])
                    events.append({"type": "tool", "name": "web_search", "mode": "MOCKED", "status": "completed"})
                if "scraped_notes" in state:
                    notes["reader"].extend(state["scraped_notes"])
                    events.append({"type": "tool", "name": "scrape_url", "mode": "MOCKED", "status": "completed"})
                if "report" in state:
                    notes["report"] = state["report"]
                    events.append({"type": "writer", "status": "completed", "label": "SYNTHETIC_OUTPUT"})
                if "critique" in state:
                    notes["critique"] = state["critique"]
                    events.append({"type": "critic", "score": state["critique"]["score"], "decision": state["critique"]["decision"]})
    finally:
        for key, value in saved.items():
            setattr(pipeline, key, value)

    trace = {
        "run_label": label,
        "trace_kind": "SYNTHETIC_MOCKED_GRAPH_TEST",
        "real_external_api_calls": False,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "topic": TOPIC,
        "failure_injection_enabled": inject_timeout,
        "completed": bool(notes["report"]),
        "tool_call_counts": {"web_search_mock": search.calls, "scrape_url_mock": scrape.calls},
        "events": events,
        "mock_search_output": notes["search"],
        "mock_scraped_output": notes["reader"],
        "mock_report": notes["report"],
        "mock_critic": notes["critique"],
        "interpretation": "Tests graph routing and retry wiring only; not live tool quality, precision, recall, or factuality.",
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{label}.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    return trace


def render_dashboard(traces):
    image = Image.new("RGB", (1500, 900), "#f5f7fb")
    draw = ImageDraw.Draw(image)
    title = ImageFont.truetype("arialbd.ttf", 36)
    heading = ImageFont.truetype("arialbd.ttf", 24)
    body = ImageFont.truetype("arial.ttf", 19)
    small = ImageFont.truetype("arial.ttf", 15)
    draw.text((55, 35), "ResearchMind — Synthetic Graph Test Dashboard", font=title, fill="#1c2d43")
    draw.rounded_rectangle((55, 100, 1445, 160), radius=12, fill="#fff0d9", outline="#c47a00", width=2)
    draw.text((80, 115), "TEST FIXTURES ONLY • NO LIVE APIs • NOT PRODUCTION METRICS", font=heading, fill="#7a4b00")
    cards = [(55, "Test cases", str(len(traces))), (410, "Graph completed", str(sum(t["completed"] for t in traces))), (765, "Mock tool calls", str(sum(sum(t["tool_call_counts"].values()) for t in traces))), (1120, "Expected recovery", str(sum(any(e["type"] == "recovery" for e in t["events"]) for t in traces)))]
    for x, label, value in cards:
        draw.rounded_rectangle((x, 195, x + 300, 305), radius=16, fill="white", outline="#bcc8d6", width=2)
        draw.text((x + 20, 212), label, font=body, fill="#506176")
        draw.text((x + 20, 247), value, font=title, fill="#145b75")
    draw.text((55, 350), "Scenario traces", font=heading, fill="#1c2d43")
    y = 400
    for trace in traces:
        is_recovery = trace["failure_injection_enabled"]
        status = "PASS — recovered injected timeout" if is_recovery else "PASS — normal route"
        draw.rounded_rectangle((55, y, 1445, y + 130), radius=14, fill="white", outline="#bcc8d6", width=2)
        draw.text((80, y + 18), trace["run_label"], font=heading, fill="#145b75")
        draw.text((80, y + 57), status, font=body, fill="#235b3b")
        draw.text((80, y + 91), f"events={len(trace['events'])} | mock web_search={trace['tool_call_counts']['web_search_mock']} | mock scrape_url={trace['tool_call_counts']['scrape_url_mock']}", font=small, fill="#506176")
        y += 155
    draw.text((55, 850), "Counts describe two deterministic synthetic graph runs; do not report as precision/recall or live reliability.", font=small, fill="#6b4a34")
    image.save(Path(__file__).resolve().parent / "synthetic_test_dashboard.png", optimize=True)


async def main():
    traces = [await run_case("test_01_normal_mock", False), await run_case("test_02_timeout_recovery_mock", True)]
    render_dashboard(traces)
    print("Generated two labeled synthetic graph traces and a simulation-only dashboard.")
    for trace in traces:
        print(f"{trace['run_label']}: completed={trace['completed']}; events={len(trace['events'])}; recovery={any(e['type'] == 'recovery' for e in trace['events'])}")


if __name__ == "__main__":
    asyncio.run(main())
