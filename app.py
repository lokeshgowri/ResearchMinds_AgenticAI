import time
import asyncio
import json
import html
import streamlit as st
from pipeline import stream_research_with_mcp

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ResearchMind — Autonomous Research Intelligence",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Design tokens & global styles ────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --bg: #0C1119;
    --surface: #131A26;
    --surface-raised: #171F2E;
    --border: rgba(255,255,255,0.08);
    --border-strong: rgba(255,255,255,0.14);
    --ink: #EDEFF3;
    --ink-dim: #9AA3B5;
    --ink-faint: #5B6478;
    --accent: #49C5B8;
    --accent-soft: rgba(73,197,184,0.12);
    --gold: #D9A94E;
    --gold-soft: rgba(217,169,78,0.12);
    --danger: #D9756A;
}

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    color: var(--ink);
}

.stApp {
    background: var(--bg);
    background-image:
        radial-gradient(circle at 12% 8%, rgba(73,197,184,0.06) 0%, transparent 42%),
        radial-gradient(circle at 88% 92%, rgba(217,169,78,0.05) 0%, transparent 45%);
}

#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2.2rem 3rem 4rem; max-width: 1180px; }

/* ── Top bar ── */
.topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 1.6rem;
    border-bottom: 1px solid var(--border);
    margin-bottom: 2.4rem;
}
.brand {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    letter-spacing: 0.06em;
    color: var(--ink);
}
.brand-mark {
    color: var(--accent);
    font-size: 1rem;
}
.brand-tag {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.12em;
    color: var(--ink-faint);
    text-transform: uppercase;
    border: 1px solid var(--border-strong);
    padding: 0.25rem 0.6rem;
    border-radius: 4px;
}

/* ── Hero ── */
.hero {
    padding: 1.4rem 0 2.8rem;
    max-width: 720px;
}
.hero-eyebrow {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 500;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--accent);
    margin-bottom: 1.1rem;
}
.hero h1 {
    font-family: 'Fraunces', serif;
    font-optical-sizing: auto;
    font-size: clamp(2.4rem, 4.2vw, 3.4rem);
    font-weight: 500;
    line-height: 1.08;
    letter-spacing: -0.01em;
    color: var(--ink);
    margin: 0 0 1rem;
}
.hero h1 em {
    font-style: italic;
    color: var(--accent);
}
.hero-sub {
    font-size: 1rem;
    font-weight: 400;
    color: var(--ink-dim);
    line-height: 1.7;
    max-width: 580px;
}

/* ── Section labels ── */
.section-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 500;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--ink-faint);
    margin: 0 0 1.1rem;
    display: flex;
    align-items: center;
    gap: 0.6rem;
}
.section-label::after {
    content: '';
    flex: 1;
    height: 1px;
    background: var(--border);
}

/* ── Native Streamlit bordered containers ── */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: 12px !important;
    padding: 1.4rem 1.6rem !important;
}

.stTextInput > div > div > input {
    background: var(--surface-raised) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: 6px !important;
    color: var(--ink) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.92rem !important;
    padding: 0.8rem 1rem !important;
    transition: border-color 0.15s !important;
}
.stTextInput > div > div > input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(73,197,184,0.14) !important;
}
.stTextInput > label {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.68rem !important;
    letter-spacing: 0.14em !important;
    text-transform: uppercase !important;
    color: var(--ink-faint) !important;
    font-weight: 500 !important;
}

.stButton > button {
    background: var(--accent) !important;
    color: #0C1119 !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    letter-spacing: 0.01em !important;
    border: none !important;
    border-radius: 6px !important;
    padding: 0.7rem 1.4rem !important;
    cursor: pointer !important;
    transition: background 0.15s, transform 0.1s !important;
    width: 100%;
    margin-top: 0.4rem !important;
}
.stButton > button:hover {
    background: #5DD6C9 !important;
}

/* ── Example chips ── */
.chip-row {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    flex-wrap: wrap;
    margin: 0.8rem 0 2.2rem;
}
.chip-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.66rem;
    letter-spacing: 0.12em;
    color: var(--ink-faint);
    text-transform: uppercase;
}
.chip {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 5px;
    padding: 0.32rem 0.75rem;
    font-size: 0.78rem;
    color: var(--ink-dim);
    font-family: 'Inter', sans-serif;
}

/* ── Pipeline rail ── */
.rail {
    position: relative;
    padding-left: 2.4rem;
}
.rail-node {
    position: relative;
    padding-bottom: 1.5rem;
}
.rail-node:last-child { padding-bottom: 0; }
.rail-dot {
    position: absolute;
    left: -2.4rem;
    top: 0.25rem;
    width: 13px;
    height: 13px;
    border-radius: 50%;
    background: var(--bg);
    border: 2px solid var(--ink-faint);
    box-sizing: border-box;
    z-index: 2;
}
.rail-line {
    position: absolute;
    left: calc(-2.4rem + 5.5px);
    top: 18px;
    bottom: -1.5rem;
    width: 2px;
    background: var(--border);
}
.rail-node:last-child .rail-line { display: none; }

.rail-node.is-running .rail-dot {
    border-color: var(--accent);
    background: var(--accent);
    box-shadow: 0 0 0 4px var(--accent-soft);
    animation: rail-pulse 1.5s ease-in-out infinite;
}
.rail-node.is-done .rail-dot {
    border-color: var(--gold);
    background: var(--gold);
}
.rail-node.is-done .rail-line {
    background: var(--gold-soft);
}
.rail-node.is-error .rail-dot {
    border-color: var(--danger);
    background: var(--danger);
}
.rail-node.is-error .rail-status {
    color: var(--danger);
}
@keyframes rail-pulse {
    0%, 100% { box-shadow: 0 0 0 3px var(--accent-soft); }
    50% { box-shadow: 0 0 0 7px rgba(73,197,184,0.04); }
}

.rail-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    color: var(--ink-faint);
    letter-spacing: 0.1em;
    margin-right: 0.5rem;
}
.rail-title {
    font-family: 'Inter', sans-serif;
    font-size: 0.95rem;
    font-weight: 600;
    color: var(--ink);
}
.rail-head {
    display: flex;
    align-items: baseline;
    gap: 0.3rem;
    margin-bottom: 0.25rem;
}
.rail-status {
    margin-left: auto;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.66rem;
    letter-spacing: 0.08em;
}
.rail-node.is-waiting .rail-status { color: var(--ink-faint); }
.rail-node.is-running .rail-status { color: var(--accent); }
.rail-node.is-done .rail-status { color: var(--gold); }
.rail-desc {
    font-size: 0.82rem;
    color: var(--ink-faint);
    line-height: 1.5;
    max-width: 340px;
}

/* ── Result panels ── */
.result-panel {
    background: var(--surface-raised);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1.2rem 1.4rem;
}
.result-panel-title {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--ink-faint);
    margin-bottom: 0.8rem;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid var(--border);
}
.result-content {
    font-size: 0.88rem;
    line-height: 1.75;
    color: var(--ink-dim);
    white-space: pre-wrap;
    font-family: 'Inter', sans-serif;
}

.doc-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    margin-bottom: 1.2rem;
    padding-bottom: 0.75rem;
    border-bottom: 1px solid var(--border);
}
.doc-label.teal { color: var(--accent); }
.doc-label.gold { color: var(--gold); }

details summary {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.74rem !important;
    color: var(--ink-dim) !important;
    letter-spacing: 0.06em !important;
    cursor: pointer;
}
[data-testid="stExpander"] {
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    background: var(--surface) !important;
}

.stDownloadButton > button {
    background: transparent !important;
    color: var(--ink) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: 6px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.78rem !important;
    letter-spacing: 0.04em !important;
    padding: 0.55rem 1.1rem !important;
    margin-top: 0.6rem !important;
}
.stDownloadButton > button:hover {
    border-color: var(--accent) !important;
    color: var(--accent) !important;
}

.hairline {
    height: 1px;
    background: var(--border);
    margin: 2.6rem 0 2rem;
}

.notice {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: var(--ink-faint);
    text-align: center;
    margin-top: 3.5rem;
    letter-spacing: 0.06em;
}
</style>
""", unsafe_allow_html=True)


def rail_node(num: str, title: str, state: str, desc: str = "", extra_status: str = ""):
    status_map = {
        "waiting": "PENDING",
        "running": extra_status or "RUNNING",
        "done": extra_status or "COMPLETE",
        "error": "ERROR",
    }
    st.markdown(f"""
    <div class="rail-node is-{state}">
        <div class="rail-line"></div>
        <div class="rail-dot"></div>
        <div class="rail-head">
            <span class="rail-num">{num}</span>
            <span class="rail-title">{title}</span>
            <span class="rail-status">{status_map.get(state, "")}</span>
        </div>
        <div class="rail-desc">{desc}</div>
    </div>
    """, unsafe_allow_html=True)


# ── Session state init ────────────────────────────────────────────────────────
state_defaults = {
    "results": {},
    "running": False,
    "done": False,
    "active_stage": None,
    "failed_stage": None,
    "revision_count": 0,
    "research_steps": 0,
    "trace_log": [],
    "failure_injection_enabled": False,
}
for key, default_value in state_defaults.items():
    if key not in st.session_state:
        st.session_state[key] = default_value


# ── Top bar ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="topbar">
    <div class="brand"><span class="brand-mark">◆</span> ResearchMind</div>
    <div class="brand-tag">LangGraph + Custom MCP Server</div>
</div>
""", unsafe_allow_html=True)

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <div class="hero-eyebrow">Autonomous Research & SMTP Delivery</div>
    <h1>Six agents.<br>One <em>MCP-powered</em> pipeline.</h1>
    <p class="hero-sub">
        Submit a topic and an autonomous LangGraph director coordinates web search
        and scraping via a custom FastMCP server, refines drafts through critic
        loops, and emails the approved report via SMTP.
    </p>
</div>
""", unsafe_allow_html=True)


# ── Layout: input left, pipeline right ───────────────────────────────────────
col_input, col_spacer, col_pipeline = st.columns([5, 0.5, 4])

with col_input:
    st.markdown('<div class="section-label">Query</div>', unsafe_allow_html=True)
    with st.container(border=True):
        topic = st.text_input(
            "Research topic",
            placeholder="e.g. EU AI Act enforcement deadlines in 2026",
            key="topic_input",
        )
        recipient_email = st.text_input(
            "Deliver report via Email MCP (optional)",
            placeholder="e.g. colleague@example.com",
            key="email_input",
        )
        simulate_failure = st.checkbox(
            "Demonstrate recovery from a one-time search timeout",
            value=False,
            help="Injects one controlled timeout before search. The workflow retries and continues; leave off for normal runs.",
        )
        run_btn = st.button("Run autonomous agent →", use_container_width=True)

    examples = ["LLM agents 2026", "CRISPR gene editing", "Fusion energy progress"]
    chips_html = '<div class="chip-row"><span class="chip-label">Examples</span>'
    for ex in examples:
        chips_html += f'<span class="chip">{ex}</span>'
    chips_html += '</div>'
    st.markdown(chips_html, unsafe_allow_html=True)

with col_pipeline:
    pipeline_placeholder = st.empty()


def render_pipeline(active_stage=None):
    results_now = st.session_state.results
    failed_stage = st.session_state.failed_stage
    rev_count = st.session_state.revision_count
    step_count = st.session_state.research_steps

    stages = [
        ("01", "Orchestrator", "orchestrator", "Plans research steps and routes MCP agents"),
        ("02", "Search Agent (MCP)", "search", "Queries live web via Custom MCP Server"),
        ("03", "Reader Agent (MCP)", "reader", "Scrapes primary sources via Custom MCP Server"),
        ("04", "Writer Chain", "writer", "Drafts and revises the research report"),
        ("05", "Critic Chain", "critic", "Scores quality and triggers revisions if < 8/10"),
        ("06", "Email Delivery (MCP)", "deliver", "Dispatches approved report via SMTP MCP tool"),
    ]

    with pipeline_placeholder.container():
        st.markdown('<div class="section-label">Agentic MCP Graph</div>', unsafe_allow_html=True)
        st.markdown('<div class="rail">', unsafe_allow_html=True)

        for number, title, key, description in stages:
            extra = ""
            if key == "writer" and rev_count > 0:
                extra = f"DRAFT {rev_count}"
            elif key in ("search", "reader") and step_count > 0 and key in results_now:
                extra = f"DONE ({step_count} STEPS)"

            if key == failed_stage:
                state = "error"
            elif key == active_stage:
                state = "running"
            elif key in results_now or (key == "orchestrator" and st.session_state.done):
                state = "done"
            else:
                state = "waiting"

            rail_node(number, title, state, description, extra_status=extra)

        st.markdown('</div>', unsafe_allow_html=True)


render_pipeline(st.session_state.active_stage)


# ── Async Runner Wrapper for Streamlit ───────────────────────────────────────
async def execute_mcp_graph(topic_val: str, email_val: str, simulate_failure: bool = False):
    all_search_notes = []
    all_scraped_notes = []

    async for event in stream_research_with_mcp(topic_val, email_val, simulate_failure):
        for node_name, state_update in event.items():
            st.session_state.active_stage = node_name

            if "revision_count" in state_update:
                st.session_state.revision_count = state_update["revision_count"]
            if "research_steps" in state_update:
                st.session_state.research_steps = state_update["research_steps"]
            for recovery_event in state_update.get("recovery_events", []):
                st.session_state.trace_log.append(recovery_event)

            if node_name == "orchestrator":
                route_choice = state_update.get("_route", "write_report")
                instr = state_update.get("next_instruction", "")
                st.session_state.trace_log.append(f"Orchestrator → `{route_choice}`: {instr}")

            if "search_notes" in state_update:
                all_search_notes.extend(state_update["search_notes"])
                st.session_state.results["search"] = "\n\n---\n\n".join(all_search_notes)
                if any(note.startswith("Search failed after one retry:") for note in state_update["search_notes"]):
                    st.session_state.trace_log.append("Tool call failed after retry: MCP web_search.")
                else:
                    st.session_state.trace_log.append("Tool call completed: MCP web_search.")

            if "scraped_notes" in state_update:
                all_scraped_notes.extend(state_update["scraped_notes"])
                st.session_state.results["reader"] = "\n\n---\n\n".join(all_scraped_notes)
                st.session_state.trace_log.append("Tool call completed: MCP scrape_url.")

            if "report" in state_update:
                st.session_state.results["writer"] = state_update["report"]
                st.session_state.trace_log.append(
                    f"Writer completed Draft #{st.session_state.revision_count}."
                )

            if "critique" in state_update:
                c = state_update["critique"]
                formatted_critique = (
                    f"**Score:** {c['score']}/10 (`{c['decision']}`)\n\n"
                    f"**Strengths:**\n" + "\n".join(f"- {s}" for s in c["strengths"]) + "\n\n"
                    f"**Areas to Improve:**\n" + "\n".join(f"- {a}" for a in c["areas_to_improve"]) + "\n\n"
                    f"**Verdict:** {c['verdict']}"
                )
                st.session_state.results["critic"] = formatted_critique
                st.session_state.trace_log.append(
                    f"Critic scored {c['score']}/10 → `{c['decision']}`."
                )

            if "delivery_status" in state_update:
                st.session_state.results["deliver"] = state_update["delivery_status"]
                st.session_state.trace_log.append(
                    f"Email Delivery (MCP): {state_update['delivery_status']}"
                )

            render_pipeline(node_name)


# ── Trigger Run ──────────────────────────────────────────────────────────────
if run_btn:
    if not topic.strip():
        st.warning("Please enter a research topic first.")
    else:
        st.session_state.results = {}
        st.session_state.trace_log = []
        st.session_state.revision_count = 0
        st.session_state.research_steps = 0
        st.session_state.running = True
        st.session_state.done = False
        st.session_state.active_stage = "orchestrator"
        st.session_state.failed_stage = None
        st.session_state.failure_injection_enabled = bool(simulate_failure)
        st.rerun()


if st.session_state.running and not st.session_state.done:
    topic_val = st.session_state.topic_input.strip()
    email_val = st.session_state.email_input.strip()

    try:
        with st.spinner("Connecting to Custom MCP server & running autonomous agents..."):
            asyncio.run(execute_mcp_graph(topic_val, email_val, simulate_failure))

        st.session_state.running = False
        st.session_state.done = True
        st.session_state.active_stage = None
        st.session_state.failed_stage = None
        render_pipeline(None)
        st.success("Autonomous MCP research & delivery loop completed!")

    except Exception as error:
        st.session_state.running = False
        st.session_state.failed_stage = st.session_state.active_stage
        failed_stage_name = (st.session_state.failed_stage or "unknown").title()
        render_pipeline(None)
        st.error(f"{failed_stage_name} failed: {error}")


# ── Results display ───────────────────────────────────────────────────────────
r = st.session_state.results

if r or st.session_state.trace_log:
    st.markdown('<div class="hairline"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Output</div>', unsafe_allow_html=True)

    if st.session_state.trace_log:
        with st.expander("Agentic execution trace — MCP decisions & revision history", expanded=False):
            trace_text = "\n".join(f"{i+1}. {entry}" for i, entry in enumerate(st.session_state.trace_log))
            st.markdown(
                f'<div class="result-panel"><div class="result-panel-title">LangGraph + MCP Trajectory</div>'
                f'<div class="result-content">{html.escape(trace_text)}</div></div>',
                unsafe_allow_html=True,
            )
        log_payload = {
            "topic": st.session_state.topic_input.strip(),
            "events": st.session_state.trace_log,
            "results": st.session_state.results,
            "completed": st.session_state.done,
            "failure_injection_enabled": st.session_state.failure_injection_enabled,
        }
        st.download_button(
            "Download execution log (.json)",
            data=json.dumps(log_payload, indent=2, ensure_ascii=False),
            file_name="researchmind_execution_log.json",
            mime="application/json",
        )

    if "search" in r:
        with st.expander("Search results — Custom MCP Server output", expanded=False):
            st.markdown(
                f'<div class="result-panel"><div class="result-panel-title">Search Agent</div>'
                f'<div class="result-content">{html.escape(r["search"])}</div></div>',
                unsafe_allow_html=True,
            )

    if "reader" in r:
        with st.expander("Scraped content — Custom MCP Server output", expanded=False):
            st.markdown(
                f'<div class="result-panel"><div class="result-panel-title">Reader Agent</div>'
                f'<div class="result-content">{html.escape(r["reader"])}</div></div>',
                unsafe_allow_html=True,
            )

    if "writer" in r:
        st.markdown('<div style="margin-top: 1.2rem;"></div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown('<div class="doc-label teal">Research Report</div>', unsafe_allow_html=True)
            st.markdown(r["writer"])

        st.download_button(
            label="Download report (.md)",
            data=r["writer"],
            file_name=f"research_report_{int(time.time())}.md",
            mime="text/markdown",
        )

    if "critic" in r:
        st.markdown('<div style="margin-top: 1.2rem;"></div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown('<div class="doc-label gold">Critic Review</div>', unsafe_allow_html=True)
            st.markdown(r["critic"])

    if "deliver" in r:
        st.markdown('<div style="margin-top: 1.2rem;"></div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown('<div class="doc-label teal">Email MCP Delivery Status</div>', unsafe_allow_html=True)
            st.markdown(r["deliver"])


# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="notice">
    ResearchMind · LangGraph + Custom FastMCP Server · Built on Streamlit
</div>
""", unsafe_allow_html=True)
