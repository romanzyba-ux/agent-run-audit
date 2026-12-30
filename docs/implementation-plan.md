# Agent Run Audit implementation plan
- Define the input contract and first write CLI tests for matched tasks, failures, missing measurements, invalid/duplicate records and unsafe Markdown.
- Implement strict JSONL loading, summary and matched task report. Use the Python standard library.
- Add a synthetic demo and documentation, MIT license, CI (Python 3.10 and 3.13).
- Verify unit tests and demo end to end; inspect the exact public file set before creating the new repository.
