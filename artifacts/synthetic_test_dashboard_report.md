# Synthetic Graph Test Dashboard Report

## Scope

This report summarizes two deterministic, mocked executions of the ResearchMind LangGraph. The fixtures use fictional tool outputs and a mock critic. **No live Gemini or Tavily requests were used to produce these counts.**

## Results

- Test scenarios: 2
- Graph runs completed: 2
- Mock tool calls: 4 (one search and one scrape in each scenario)
- Injected transient timeout scenarios: 1
- Injected timeouts recovered in the fixture: 1

These are counts for the included test cases only, not reliability estimates.

## Precision and recall

Not measured. There is no labeled factuality benchmark or ground-truth dataset, and synthetic tool responses cannot evaluate search relevance or report correctness.

## Production readiness

Prototype only. Live API access, source verification, timeout behavior across MCP transport failures, privacy controls for exported logs, and repeatable evaluation on labeled research questions still need validation in a networked environment.

## Trace generation and labels

`generate_synthetic_test_evidence.py` runs the graph builder with deterministic mock agents and mock `web_search` / `scrape_url` tools. Each trace is labeled `SYNTHETIC_MOCKED_GRAPH_TEST`; the injected-timeout event is labeled `EXPECTED_RECOVERY`. Fictional source content uses the reserved `example.test` domain.
