# ResearchMind — Design Notes

**Goal.** Build a small agent that turns a high-level research topic into a source-backed brief using live public web data.

**Design.** A LangGraph state machine separates planning, tool execution, drafting, and review. Gemini creates the initial research instruction; the graph then routes search, source reading, and drafting deterministically. The search and reader nodes call separate MCP tools directly, avoiding a model call just to choose their single available tool. A writer produces a Markdown report and a structured critic can approve it, request a writing revision, or ask the orchestrator for additional evidence. The workflow caps research steps and writing revisions to prevent an unbounded loop. The UI shows decisions and stage progress; a JSON download preserves the execution trace.

**Recovery.** Gemini API calls retry selected transient/rate-limit errors up to three times with exponential backoff. Search-agent failures get one additional attempt at the graph level. The UI exposes a deterministic, one-time search timeout injection so a reviewer can observe the failure and recovery event. If the retry also fails, the run retains a visible failure message instead of silently discarding it.

**Test evidence.** An offline harness runs the LangGraph with labeled mock agents and tools for the normal route and injected-timeout route. Both fixtures complete; they test control flow only. They do not measure live tool quality, factuality, precision, or recall. Live API calls from the supplied workspace could not resolve the Gemini host, so real research transcripts must be captured in a networked environment before claiming live-run validation.

**Assumptions and limitations.** The agent assumes public pages and search snippets are useful evidence. Search coverage, source accessibility, and the generated report can be incomplete or wrong; the critic is an LLM reviewer, not independent verification. Dynamic pages may not scrape well. Credentials and network access are required for live runs. Email delivery is optional and is not needed to demonstrate the core workflow. No curated dataset or fixed answer key is used.

**With more time.** Add automated graph tests with mocked MCP tools, structured citation checks, source diversity/recency evaluation, observability with run IDs, and a deployment-safe secret configuration. Benchmark precision/recall only after defining a labeled evaluation set; this project does not claim those metrics today.
