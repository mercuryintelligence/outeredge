"""Offline smoke test for the catalogue CLI. Synthetic schemas only."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class CatalogTest(unittest.TestCase):
    def test_examples_pairs_and_history(self):
        # Accept exactly the positive fixtures. Real service schemas are checked
        # separately with each profile export and the Market Data evaluation set.
        tools = {}
        for line in (HERE / "catalog-cases.jsonl").read_text().splitlines():
            case = json.loads(line)
            name = case["tool"]
            tool = tools.setdefault(name, {"name": name, "inputSchema": {"enum": []}})
            tool["inputSchema"]["enum"].append(case["accept"])
        name = "query_liquidity"
        args = tools[name]["inputSchema"]["enum"][0]
        task = {"id": "history", "gold_tool": name, "gold_arguments": args["request"]}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "catalog.json"
            tasks = Path(temp) / "tasks.jsonl"
            tasks.write_text(json.dumps(task) + "\n")
            for example, expected in [(args, []), ({}, [f"{name} example"])]:
                tools[name]["description"] = f"<example>{json.dumps(example)}</example>"
                path.write_text(json.dumps({"result": {"tools": list(tools.values())}}))
                result = subprocess.run(
                    [sys.executable, HERE / "check-mcp-catalog.py", path, "--market-tasks", tasks],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode, int(bool(expected)), result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["failures"], expected)
                self.assertEqual(report["pairs"], 17)
                self.assertEqual(report["examples"], 1)
                self.assertEqual(report["historical"], 1)


if __name__ == "__main__":
    unittest.main()
