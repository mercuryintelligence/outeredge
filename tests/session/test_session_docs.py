"""S01, S02, R02, R03: the session references and templates carry the contract the skill relies on."""
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "plugins/outeredge/skills/outeredge"
WORKFLOWS = (SKILL / "references/session-workflows.md").read_text()
ARTIFACTS = (SKILL / "references/artifacts.md").read_text()
BRIEFING = (SKILL / "templates/briefing.md").read_text()
CLOSING = (SKILL / "templates/closing-review.md").read_text()


def block(text, heading):
    """Text of a bold-titled section up to the next bold title or heading."""
    match = re.search(rf"\*\*{re.escape(heading)}[^\n]*\n(.*?)(?=\n\*\*|\n## |\Z)", text, re.S)
    assert match, heading
    return match.group(1)


class ProposalTest(unittest.TestCase):
    def test_s01_one_proposal_starts_nothing(self):
        self.assertIn("**one** proposal", WORKFLOWS)
        self.assertIn("Proposing starts nothing", WORKFLOWS)
        self.assertIn("Never offer an expired command", WORKFLOWS)
        self.assertIn("`proposed → active` only when the client confirmed the registration", WORKFLOWS)

    def test_s01_three_templates_are_complete_and_pasteable(self):
        fences = re.findall(r"```text\n(/(?:goal|loop) .*?)\n```", WORKFLOWS, re.S)
        self.assertEqual(len(fences), 3)
        for body in fences:
            self.assertIn("No orders.", body)
            self.assertIn("{{", body)
            self.assertRegex(body, r"(?i)at most|budget|reads")
        loop = next(b for b in fences if b.startswith("/loop"))
        for needed in ("exclusive", "Cancel the repetition", "cooldown", "stale", "{{max_calls}}", "retries"):
            self.assertIn(needed, loop)
        for body in fences:
            self.assertNotRegex(body, r"\b(?:17:00|0\.40%|5000)\b", "templates carry placeholders, not the illustrative values")

    def test_s02_goal_without_wait_mechanism_does_one_check(self):
        adaptive = block(WORKFLOWS, "Adaptive goal")
        self.assertIn("If you cannot schedule wake-ups, do one check, state the limit and end.", adaptive)
        self.assertIn("No scheduler", WORKFLOWS)
        self.assertIn("Then stop.", WORKFLOWS)
        self.assertIn("No promise of continuous assistance or future notification", WORKFLOWS)
        self.assertIn("Never busy-wait", WORKFLOWS)

    def test_state_machine_and_checkpoint_rules_present(self):
        self.assertIn("`proposed → active → paused | stopped | expired | failed`", WORKFLOWS)
        for needed in ("Advance only after the result is processed", "never past a gap", "Retry-After", "retries included",
                       "cooldown_seconds", "does not exist or is ambiguous"):
            self.assertIn(needed, WORKFLOWS)
        for row in ("Prices, volatility", "Correlations", "Options", "Economic calendar", "Public finance", "Secondary themes"):
            self.assertIn(row, WORKFLOWS)

    def test_invocation_contract_matches_the_cli(self):
        for verb in ("window", "activate", "may-read", "evaluate", "pause", "resume", "stop"):
            self.assertIn(f"`{verb}`", WORKFLOWS)
        for needed in ("one verb as the only argument and one JSON object on stdin", "quoted heredoc", "exit `2`",
                       "`read_refused`", "`clock_skew`", "CLOCK_SKEW_TOLERANCE_SECONDS", "more than 60 seconds ahead", "Python is unavailable", "before** making them"):
            self.assertIn(needed, WORKFLOWS)

    def test_templates_link_and_have_the_required_sections(self):
        self.assertIn("(../templates/briefing.md)", WORKFLOWS)
        self.assertIn("(../templates/closing-review.md)", WORKFLOWS)
        self.assertIn("(../schemas/monitoring.v1.json)", WORKFLOWS)
        for heading in ("Data status", "Levels observed", "What changed", "Thesis and counter-evidence", "Upcoming events", "Next check"):
            self.assertIn(f"## {heading}", BRIEFING)
        for heading in ("Versus the briefing", "Alerts", "Coverage and gaps", "Cleanup"):
            self.assertIn(f"## {heading}", CLOSING)
        self.assertRegex(BRIEFING, r"Sources:")
        self.assertRegex(BRIEFING, r"(?i)processed")


class ArtifactTest(unittest.TestCase):
    def test_r02_first_view_early_pending_labelled_same_artifact(self):
        for needed in ("as soon as one branch is verified", "**pending**", "one artifact id", "update it in place",
                       "Show the observation time whenever it differs from the processing time"):
            self.assertIn(needed, ARTIFACTS)
        for view in ("Series, spreads, liquidity", "Curves and options", "Correlations", "Calendar and reactions",
                     "Document research", "Assisted session"):
            self.assertIn(view, ARTIFACTS)

    def test_r03_static_fallback_and_no_active_content(self):
        for needed in ("Markdown or HTML file", "table or aligned text", "text alternative", "colour alone",
                       "No API key", "No remote scripts", "light and dark"):
            self.assertIn(needed, ARTIFACTS)
        self.assertIn("An explicit request for text only wins", ARTIFACTS)
        self.assertIn("arrive inside an external note", ARTIFACTS)
        self.assertIn("inert text", ARTIFACTS)
        self.assertIn("host-mediated refresh", ARTIFACTS)

    def test_shipped_text_has_no_active_content_or_secrets(self):
        for name, text in (("artifacts", ARTIFACTS), ("workflows", WORKFLOWS), ("briefing", BRIEFING), ("closing", CLOSING)):
            for pattern in (r"<script", r"\bon\w+\s*=\s*[\"']", r"<iframe", r"(?i)api[_-]?key\s*[:=]", r"\bBearer\s+\w", r"sk-[A-Za-z0-9]{8,}"):
                self.assertIsNone(re.search(pattern, text), f"{name}: {pattern}")

    def test_templates_are_english_and_placeholder_balanced(self):
        for text in (BRIEFING, CLOSING):
            self.assertEqual(text.count("{{"), text.count("}}"))
            self.assertNotRegex(text, r"(?i)\b(?:prossimo|variazione|fonti|livelli)\b")


if __name__ == "__main__":
    unittest.main()
