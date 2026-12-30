"""Offline summaries for recorded agent runs (Python 3.10+)."""
from __future__ import annotations

import argparse
import html
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

METRICS = (
    ("duration_s", "Mean seconds"),
    ("tokens", "Mean tokens"),
    ("cost_usd", "Mean USD"),
    ("quality", "Mean quality"),
    ("interventions", "Mean interventions"),
    ("errors", "Mean errors"),
)
INTEGER_METRICS = {"tokens", "interventions", "errors"}
STATUSES = {"success", "failed", "cancelled"}


def validate(record: Any) -> dict:
    if not isinstance(record, dict):
        raise ValueError("expected a JSON object")
    for field in ("run_id", "task_id", "strategy"):
        value = record.get(field)
        if not isinstance(value, str) or not value.strip() or any(
            ord(ch) < 32 or ord(ch) == 127 for ch in value
        ):
            raise ValueError(f"{field} must be a nonempty string without control characters")
    status = record.get("status")
    if not isinstance(status, str) or status not in STATUSES:
        raise ValueError("status must be success, failed or cancelled")
    for field, _ in METRICS:
        value = record.get(field)
        if value is None:
            continue
        if type(value) not in (int, float):
            raise ValueError(f"{field} must be a nonnegative finite number or null")
        try:
            valid = math.isfinite(value) and value >= 0
        except OverflowError:
            valid = False
        if not valid:
            raise ValueError(f"{field} must be a nonnegative finite number or null")
        if field in INTEGER_METRICS and type(value) is not int:
            raise ValueError(f"{field} must be a nonnegative integer or null")
        if field == "quality" and value > 1:
            raise ValueError("quality must be in [0, 1] or null")
    return record


def load_runs(lines: Iterable[str]) -> list[dict]:
    runs, seen = [], set()
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            record = validate(json.loads(line))
            if record["run_id"] in seen:
                raise ValueError("duplicate run_id")
        except json.JSONDecodeError:
            raise ValueError(f"line {number}: invalid JSON") from None
        except ValueError as exc:
            raise ValueError(f"line {number}: {exc}") from None
        seen.add(record["run_id"])
        runs.append(record)
    if not runs:
        raise ValueError("no runs in input")
    return runs


def escape_cell(value: str) -> str:
    escaped = html.escape(value, quote=True)
    for ch in "|\\`*_[~]":
        escaped = escaped.replace(ch, f"&#{ord(ch)};")
    return escaped


def metric_cell(group: list[dict], field: str) -> str:
    values = [r[field] for r in group if r.get(field) is not None]
    count = len(values)
    if not count:
        return f"— (0/{len(group)})"
    # statistics.mean avoids intermediate overflow in a naive sum.
    return f"{statistics.mean(values):.6g} ({count}/{len(group)})"


def summary_row(group: list[dict]) -> list[str]:
    return [
        str(len(group)),
        str(sum(r["status"] == "success" for r in group)),
        *(metric_cell(group, field) for field, _ in METRICS),
    ]


def table(headers: list[str], rows: Iterable[list[str]]) -> str:
    def line(cells: list[str]) -> str:
        return "| " + " | ".join(cells) + " |"
    return "\n".join([line(headers), line(["---"] * len(headers)), *(line(row) for row in rows)])


def report(runs: list[dict]) -> str:
    strategies: dict[str, list[dict]] = defaultdict(list)
    tasks: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for run in runs:
        strategies[run["strategy"]].append(run)
        tasks[run["task_id"]][run["strategy"]].append(run)
    names = sorted(strategies)
    matched = [task for task in sorted(tasks) if set(tasks[task]) == set(names)]
    headers = ["Runs", "Successes", *(title for _, title in METRICS)]
    sections = [
        "# Agent Run Audit",
        f"Runs: {len(runs)} · Strategies: {len(names)} · Distinct tasks: {len(tasks)}",
        f"Matched tasks: {len(matched)} of {len(tasks)}",
        "Means use recorded values only. Parentheses are known/total runs; — means unknown. "
        "Failures and cancellations are included in run counts and resource summaries. "
        "Quality is supplied by the caller, not scored by this tool.",
        "## Overall (may include different tasks)",
        table(["Strategy", *headers], (
            [escape_cell(name), *summary_row(strategies[name])] for name in names
        )),
        "## Matched tasks (all strategies)",
    ]
    if matched:
        sections.append(table(["Task", "Strategy", *headers], (
            [escape_cell(task), escape_cell(name), *summary_row(tasks[task][name])]
            for task in matched for name in names
        )))
    else:
        sections.append("No matched tasks. Do not compare overall means as a matched evaluation.")
    sections.append(
        "Matched task IDs only establish common identifiers. Ensure inputs, models, budgets, "
        "repetitions, measurement definitions and quality rubrics are comparable. "
        "The report is descriptive, not a significance test or causal conclusion."
    )
    return "\n\n".join(sections) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSONL file, or - for stdin")
    args = parser.parse_args(argv)
    try:
        if args.input == "-":
            runs = load_runs(sys.stdin)
        else:
            with Path(args.input).open(encoding="utf-8") as source:
                runs = load_runs(source)
        print(report(runs), end="")
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"agent-run-audit: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
