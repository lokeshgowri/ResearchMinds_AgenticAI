# ResearchMind — Agentic Research Assistant

ResearchMind accepts a research topic, plans a sequence of searches and source reads, gathers live web evidence, writes a cited report, and asks a critic to approve or request revisions. It is a small take-home project focused on observable planning, tool use, and recovery.

## What it does

- **Plans:** Gemini creates the initial research instruction. LangGraph then routes search → source read → draft deterministically, and the selected actions appear in the UI trace.
- **Uses tools:** A custom MCP server exposes Tavily web search and URL scraping as separate tools. The graph calls these tools directly, without an extra model round-trip just to select a single available tool.
- **Recovers:** Gemini calls use bounded exponential backoff for rate-limit and temporary service errors. The UI also has an optional one-time search-timeout injection; the graph records the failure, retries once, and continues.
- **Reviews:** A structured critic scores the report and requests revisions or more research. Revision count is capped at three.
- **Reports:** The Streamlit UI displays the report, source material, critic feedback, and an execution trace. Download the Markdown report and JSON execution log from the results area.

## Architecture

See [`artifacts/architecture.png`](artifacts/architecture.png) for the upload-ready diagram and [`artifacts/architecture.mmd`](artifacts/architecture.mmd) for the editable Mermaid source.

## Requirements

- Python 3.10+
- Gemini API key
- Tavily API key
- Optional Gmail SMTP credentials only if you want to use report email delivery

## Setup

From the project directory:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and add your keys. Do not commit `.env`.

```env
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
# Optional; only needed for email delivery
SMTP_EMAIL=your_gmail_address
SMTP_APP_PASSWORD=your_gmail_app_password
```

## Run

```powershell
streamlit run app.py
```

Enter a specific topic, leave the email field blank unless you have configured SMTP, and select **Run autonomous agent**. To demonstrate recovery, select **Demonstrate recovery from a one-time search timeout** before starting. That option injects one deterministic timeout before the first search attempt; the subsequent attempt uses the normal live MCP search path. It still requires working API credentials and network access.

When the run finishes, download both `research_report_*.md` and `researchmind_execution_log.json`. Keep the JSON log as the sample transcript evidence; it records the topic, visible decisions, recovery events, results, and whether the run completed.

To reproduce the deterministic, offline graph tests and their dashboard (no API calls):

```powershell
python artifacts/generate_synthetic_test_evidence.py
```

These outputs are labeled synthetic and are useful for checking routing/recovery wiring. They are not live research transcripts or accuracy metrics; see [`artifacts/synthetic_test_dashboard_report.md`](artifacts/synthetic_test_dashboard_report.md).

## Project files

```text
app.py                 Streamlit interface and execution trace display
pipeline.py            LangGraph state, routing, tool agents, retries
agents.py              Gemini prompts, structured schemas, bounded API retries
mcp_server.py          MCP tools: Tavily search, URL scraping, optional email
artifacts/             Architecture diagram, run evidence, and synthetic test fixtures
.env.example           Environment variable template (no credentials)
```

## Known limitations

- Search and scraping depend on external services, network access, and API quotas.
- The report and critic are LLM-generated; scores are advisory and not a factuality guarantee.
- Source quality and coverage depend on search results and page accessibility. Scraped pages may omit dynamic content.
- Retry handling is intentionally limited. Search gets one additional attempt at the graph level; Gemini temporary errors get up to three attempts.
- For responsiveness, ordinary tool-to-tool routing is deterministic after the initial plan. A new planning call is made only when the critic requests additional research.
- Email delivery is optional and uses Gmail SMTP credentials. It is not required for the core workflow.
- No benchmark dataset is supplied or assumed. The application gathers live data at run time; any examples marked synthetic are only illustrative logs, not real evaluation results.

## Track and domain

**Track:** Agentic AI Engineer Intern  
**Domain:** Live web research and structured summarization  
**Assumption:** Publicly accessible pages and API search results are sufficient evidence for a concise research brief. The system does not treat the LLM critic as independent ground truth.
