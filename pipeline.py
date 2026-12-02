import os
import sys
import operator
import re
from typing import TypedDict, Annotated, Any
from langgraph.graph import StateGraph, END
from langchain_mcp_adapters.client import MultiServerMCPClient

from agents import (
    build_delivery_agent,
    orchestrator_chain,
    writer_chain,
    critic_chain,
    ainvoke_with_rate_limit_retry,
)


def extract_text(content: Any) -> str:
    """Convert string or LangChain multimodal content-block list into a plain string."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and "text" in block:
                parts.append(block["text"])
        return "\n".join(parts)
    return str(content)


# ── Shared Graph State ───────────────────────────────────────────────────────

class ResearchState(TypedDict):
    topic: str
    recipient_email: str
    search_notes: Annotated[list[str], operator.add]
    scraped_notes: Annotated[list[str], operator.add]
    next_instruction: str
    _route: str
    report: str
    critique: dict
    delivery_status: str
    revision_count: int
    research_steps: int
    simulate_failure: bool
    failure_injected: bool
    recovery_events: list[str]


# ── Custom MCP Server Configuration ──────────────────────────────────────────

def get_mcp_server_config() -> dict:
    server_script = os.path.abspath("mcp_server.py")
    return {
        "research_suite": {
            "command": sys.executable,
            "args": [server_script],
            "transport": "stdio",
        }
    }


# ── Build Graph with Live MCP Tools ──────────────────────────────────────────

def build_research_graph(all_mcp_tools: list):
    search_tools = [t for t in all_mcp_tools if t.name == "web_search"]
    reader_tools = [t for t in all_mcp_tools if t.name == "scrape_url"]
    email_tools = [t for t in all_mcp_tools if t.name == "send_research_email"]
    search_tool = search_tools[0] if search_tools else None
    reader_tool = reader_tools[0] if reader_tools else None

    def first_url(text: str) -> str | None:
        match = re.search(r"https?://[^\s<>\])}]+", text or "")
        return match.group(0).rstrip(".,;)") if match else None

    async def orchestrator_node(state: ResearchState):
        search_notes = state.get("search_notes", [])
        scraped_notes = state.get("scraped_notes", [])
        steps = state.get("research_steps", 0)

        if steps >= 4:
            return {
                "next_instruction": "Proceed to write a comprehensive report using all gathered research.",
                "_route": "write_report",
            }

        critique = state.get("critique")
        feedback_summary = (
            f"Score: {critique.get('score')}/10 | Decision: {critique.get('decision')} | "
            f"Areas to improve: {', '.join(critique.get('areas_to_improve', []))}"
            if critique
            else "None"
        )

        # Ask the model to decompose the goal once. After that, the graph can
        # deterministically route search -> source read -> draft without paying
        # for a planner call between every pair of agents.
        if not search_notes:
            decision = await ainvoke_with_rate_limit_retry(
                orchestrator_chain,
                {
                    "topic": state["topic"],
                    "search_count": steps,
                    "search_notes": "None yet.",
                    "scraped_notes": "None yet.",
                    "feedback": feedback_summary,
                },
            )
            return {
                "next_instruction": decision.instruction or f"Find reliable sources about: {state['topic']}",
                "_route": "search_more",
            }

        if critique and critique.get("decision") == "need_more_research" and steps < 4:
            decision = await ainvoke_with_rate_limit_retry(
                orchestrator_chain,
                {
                    "topic": state["topic"],
                    "search_count": steps,
                    "search_notes": "\n---\n".join(search_notes),
                    "scraped_notes": "\n---\n".join(scraped_notes) or "None yet.",
                    "feedback": feedback_summary,
                },
            )
            return {
                "next_instruction": decision.instruction or f"Find additional evidence about: {state['topic']}",
                "_route": "search_more",
            }

        if not scraped_notes:
            url = first_url("\n".join(search_notes))
            if not url:
                return {
                    "next_instruction": f"Search for authoritative sources with accessible URLs about: {state['topic']}",
                    "_route": "search_more",
                }
            return {
                "next_instruction": f"Read this source URL: {url}",
                "_route": "scrape_url",
            }

        return {
            "next_instruction": "Write the report from the gathered search results and scraped source.",
            "_route": "write_report",
        }

    async def search_node(state: ResearchState):
        query = state.get("next_instruction") or f"Find recent, reliable information about: {state['topic']}"
        recovery_events = []
        failure_injected = state.get("failure_injected", False)
        inject_now = state.get("simulate_failure") and not failure_injected
        if inject_now:
            # Deterministic fault injection for the take-home demo. The next attempt
            # uses the normal MCP-backed agent path.
            failure_injected = True
            recovery_events.append("DEMO fault: injecting a transient search timeout on attempt 1.")

        try:
            if inject_now:
                raise TimeoutError("deliberate demo timeout")
            if search_tool is None:
                raise RuntimeError("MCP web_search tool is unavailable")
            res = await search_tool.ainvoke({"query": query})
        except Exception as first_error:
            recovery_events.append(f"Search attempt 1 failed ({type(first_error).__name__}); retrying once.")
            try:
                if search_tool is None:
                    raise RuntimeError("MCP web_search tool is unavailable")
                res = await search_tool.ainvoke({"query": query})
            except Exception as retry_error:
                return {
                    "search_notes": [f"Search failed after one retry: {retry_error}"],
                    "research_steps": state.get("research_steps", 0) + 1,
                    "failure_injected": failure_injected,
                    "recovery_events": recovery_events + [
                        f"Search retry failed ({type(retry_error).__name__}); returning a visible tool error to the planner."
                    ],
                }
            recovery_events.append("Search retry succeeded; continuing the research workflow.")
        return {
            "search_notes": [extract_text(res)],
            "research_steps": state.get("research_steps", 0) + 1,
            "failure_injected": failure_injected,
            "recovery_events": recovery_events,
        }

    async def reader_node(state: ResearchState):
        url = first_url(state.get("next_instruction", "")) or first_url(
            "\n".join(state.get("search_notes", []))
        )
        if reader_tool is None:
            content = "Could not read source: MCP scrape_url tool is unavailable."
        elif not url:
            content = "Could not read source: no URL was present in the search results."
        else:
            try:
                content = await reader_tool.ainvoke({"url": url})
            except Exception as error:
                content = f"Could not scrape URL {url}: {type(error).__name__}: {error}"
        return {
            "scraped_notes": [extract_text(content)],
            "research_steps": state.get("research_steps", 0) + 1,
        }

    async def writer_node(state: ResearchState):
        combined_research = (
            "SEARCH RESULTS:\n"
            + ("\n\n".join(state.get("search_notes", [])) or "No search results.")
            + "\n\nDETAILED SCRAPED CONTENT:\n"
            + ("\n\n".join(state.get("scraped_notes", [])) or "No scraped pages.")
        )

        critique = state.get("critique")
        if critique:
            feedback_str = (
                f"Previous Score: {critique.get('score')}/10\n"
                f"Verdict: {critique.get('verdict')}\n"
                f"Areas to Improve:\n- " + "\n- ".join(critique.get("areas_to_improve", []))
            )
        else:
            feedback_str = "None (First Draft)"

        draft = await ainvoke_with_rate_limit_retry(
            writer_chain,
            {
                "topic": state["topic"],
                "research": combined_research,
                "previous_draft": state.get("report") or "None (First Draft)",
                "feedback": feedback_str,
            },
        )

        return {
            "report": extract_text(draft),
            "revision_count": state.get("revision_count", 0) + 1,
        }

    async def critic_node(state: ResearchState):
        evaluation = await ainvoke_with_rate_limit_retry(
            critic_chain,
            {
                "topic": state["topic"],
                "report": state["report"],
            },
        )
        return {"critique": evaluation.model_dump()}

    async def delivery_node(state: ResearchState):
        recipient = state.get("recipient_email", "").strip()
        if not recipient:
            return {"delivery_status": "Skipped (no recipient email provided)."}

        agent = build_delivery_agent(email_tools)
        score = state.get("critique", {}).get("score", "N/A")
        prompt = (
            f"Call the send_research_email tool with:\n"
            f"- to_email: '{recipient}'\n"
            f"- subject: 'ResearchMind Report: {state['topic']} (Score: {score}/10)'\n"
            f"- report_markdown: the exact approved research report below.\n\n"
            f"Report:\n{state['report']}"
        )
        res = await ainvoke_with_rate_limit_retry(agent, {"messages": [("user", prompt)]})
        return {"delivery_status": extract_text(res["messages"][-1].content)}

    def route_from_orchestrator(state: ResearchState) -> str:
        return state.get("_route", "write_report")

    def route_from_critic(state: ResearchState) -> str:
        critique = state.get("critique", {})
        if critique.get("decision") == "approve" or state.get("revision_count", 0) >= 3:
            return "deliver" if state.get("recipient_email", "").strip() else END
        if critique.get("decision") == "need_more_research" and state.get("research_steps", 0) < 4:
            return "orchestrator"
        return "writer"

    workflow = StateGraph(ResearchState)
    workflow.add_node("orchestrator", orchestrator_node)
    workflow.add_node("search", search_node)
    workflow.add_node("reader", reader_node)
    workflow.add_node("writer", writer_node)
    workflow.add_node("critic", critic_node)
    workflow.add_node("deliver", delivery_node)

    workflow.set_entry_point("orchestrator")

    workflow.add_conditional_edges(
        "orchestrator",
        route_from_orchestrator,
        {
            "search_more": "search",
            "scrape_url": "reader",
            "write_report": "writer",
        },
    )

    workflow.add_edge("search", "orchestrator")
    workflow.add_edge("reader", "orchestrator")
    workflow.add_edge("writer", "critic")

    workflow.add_conditional_edges(
        "critic",
        route_from_critic,
        {
            END: END,
            "deliver": "deliver",
            "writer": "writer",
            "orchestrator": "orchestrator",
        },
    )

    workflow.add_edge("deliver", END)

    return workflow.compile()


async def stream_research_with_mcp(
    topic: str, recipient_email: str = "", simulate_failure: bool = False
):
    """Async generator yielding live LangGraph updates while connected to mcp_server.py."""
    client = MultiServerMCPClient(get_mcp_server_config())
    tools = await client.get_tools()
    graph = build_research_graph(tools)

    initial_state: ResearchState = {
        "topic": topic,
        "recipient_email": recipient_email,
        "search_notes": [],
        "scraped_notes": [],
        "next_instruction": "",
        "_route": "",
        "report": "",
        "critique": {},
        "delivery_status": "",
        "revision_count": 0,
        "research_steps": 0,
        "simulate_failure": simulate_failure,
        "failure_injected": False,
        "recovery_events": [],
    }

    async for event in graph.astream(initial_state, stream_mode="updates"):
        yield event
