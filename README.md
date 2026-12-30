# Agent Run Audit

A small, offline, model-independent Python CLI for comparing recorded AI-agent workflows. Inspect descriptive time, token use, cost, failures, externally assessed quality, and human interventions without hiding missing data. Compare common tasks rather than treating unequal task sets as equivalent.

**Status:** early experimental MVP. The included sample is entirely synthetic; it is not evidence that one agent architecture outperforms another.

## Quick start

Requires Python 3.10 or later; no dependencies, API keys, or network access.

```bash
git clone https://github.com/romanzyba-ux/agent-run-audit.git
cd agent-run-audit
python3 -m agent_run_audit examples/synthetic.jsonl > report.md
python3 -m unittest discover -s tests -v
```

See [example report](examples/report.md), generated from the synthetic input.

You can also pipe a JSON Lines file into `python3 -m agent_run_audit -`.

## Record format

One JSON object per line, one run per object. Blank lines are ignored.

```json
{"run_id":"direct-001","task_id":"task-01","strategy":"direct","status":"success","duration_s":12.5,"tokens":1100,"cost_usd":0.012,"quality":0.75,"interventions":0,"errors":0}
```

| Field | Type | Meaning |
| --- | --- | --- |
| run_id | string, required, unique | Stable ID of one attempted run |
| task_id | string, required | Shared ID of the same frozen evaluation task |
| strategy | string, required | Workflow label, e.g. direct, pipeline, team |
| status | string, required | success, failed, or cancelled |
| duration_s | nonnegative number or null | Total elapsed seconds |
| tokens | nonnegative integer or null | Total measured tokens, using a consistent definition |
| cost_usd | nonnegative number or null | Actual measured or consistently calculated API cost, USD |
| quality | number 0–1 or null | Supplied assessment using a fixed rubric; never inferred |
| interventions | nonnegative integer or null | Number of human interventions |
| errors | nonnegative integer or null | Number of errors under a defined counting rule |

All six measurement fields may be omitted or null; zero is a measured value, not missing. Additional fields are ignored in the report. Duplicate run IDs, invalid required fields and invalid measurements cause exit code 2 before a report is emitted.

## How to interpret the report

- Overall counts and means cover all recorded attempts, including failed and cancelled runs. Each mean reports its measured count over total runs. A dash indicates missing data, not zero.
- Matched tasks are tasks recorded under every strategy. The report gives separate rows by task and strategy so that unequal numbers of repetitions remain visible.
- A successful status is an execution outcome, not a quality score. Failures with unmeasured quality are not assigned an invented score.
- Matching task IDs is not enough for causal inference. Use identical input versions, comparable budgets and models, consistent human-time and cost measurement, and blinded quality assessment when possible. This CLI does not compute significance or claim that a workflow is better.
- Do not commit logs containing secrets, personal information, customer records or proprietary prompts. Run locally on appropriately redacted logs.

## Contributing

Issues describing reproducible bugs, example input (synthetic or explicitly publishable), and small pull requests with tests are welcome. For security reports, do not include sensitive inputs in public issues.

Licensed under MIT.
