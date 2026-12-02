# Run evidence and test fixtures

The two `test_*_mock.json` files are **synthetic graph tests**. They execute the LangGraph with deterministic mock model/tool adapters and clearly labeled fictional evidence. They test routing and the injected-timeout recovery path; they do not show live API behavior, factuality, precision, or recall. A dashboard and report summarize only these two fixtures.

For actual live run transcripts, set your API keys and run the Streamlit UI:

1. Run once with the failure checkbox off.
2. Run again with **Demonstrate recovery from a one-time search timeout** selected.
3. Download each JSON execution log and Markdown report. Capture a screenshot of the page showing the trace and report.

The workspace used for this assignment could not resolve the Gemini API host (`getaddrinfo failed`), so live reports were not generated here. If live runs work on your own network, replace the synthetic fixtures with those actual logs before submitting the engineer-track sample-run field. Never label the mock fixtures as live runs.

Remove private recipient data from any live log before uploading.
