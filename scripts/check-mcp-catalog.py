# /// script
# requires-python = ">=3.10"
# dependencies = ["jsonschema>=4.18,<5"]
# ///
"""Offline acceptance. Run once on each profile's combined tools/list export.

uv run scripts/check-mcp-catalog.py catalog.json [--market-tasks tasks.jsonl]
Accept a JSON-RPC response, result object, or array. Never make network calls.
The optional historical suite checks argument compatibility, not model choices.
"""

import argparse
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator


def rows(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            yield json.loads(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--market-tasks", type=Path)
    args = parser.parse_args()
    tools = json.loads(args.catalog.read_text(encoding="utf-8"))
    if isinstance(tools, dict):
        tools = tools.get("result", tools)["tools"]

    validators = {}
    failures = []
    size = examples = pairs = historical = 0

    def check(name, arguments, expected, label):
        validator = validators.get(name)
        if validator is None or validator.is_valid(arguments) != expected:
            failures.append(f"{name} {label}")

    for tool in tools:
        name = tool["name"]
        if name in validators:
            raise ValueError(f"duplicate tool {name}")
        schema = tool["inputSchema"]
        Draft202012Validator.check_schema(schema)
        validators[name] = Draft202012Validator(schema)
        text = tool.get("description", "")
        size += len(text.encode("utf-8"))
        snippets = re.findall(r"<example>(.*?)</example>", text, flags=re.S)
        if len(snippets) != text.count("<example>"):
            failures.append(f"{name} unclosed example")
        for value in snippets:
            examples += 1
            try:
                arguments = json.loads(value)
            except json.JSONDecodeError:
                failures.append(f"{name} example is not JSON")
            else:
                check(name, arguments, True, "example")

    for pairs, case in enumerate(
        rows(Path(__file__).with_name("catalog-cases.jsonl")), 1
    ):
        for label in ("reject", "accept"):
            check(case["tool"], case[label], label == "accept", f"pair {pairs} {label}")

    if args.market_tasks:
        for task in rows(args.market_tasks):
            name = task["gold_tool"]
            if name == "REFUSE":
                continue
            arguments = task["gold_arguments"]
            if name.startswith("query_"):
                arguments = {"request": arguments}
            check(name, arguments, True, task["id"])
            historical += 1

    print(
        json.dumps(
            dict(
                tools=len(tools),
                description_bytes=size,
                examples=examples,
                pairs=pairs,
                historical=historical,
                failures=failures,
            )
        )
    )
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
