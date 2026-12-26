#!/usr/bin/env python3
"""Check that the using-mercury/outeredge skill and docs cite only live v2 tools.

Extracts every backticked snake_case token from the skill files and the two
docs files, drops wildcard patterns (``query_*``) and a small explicit list of
non-tool backticked tokens (field names, enum windows, phases), and verifies
the rest against the pinned v2 allowlist below. Exits non-zero and lists any
unknown names.

Allowlist provenance (verified from source docstrings/registrations, short SHAs):

- Market Data (market-data @ 1cf8e3535caa, api/docstrings/__init__.py
  TOOL_DOCSTRINGS + CANONICAL_TOOL_NAMES lines 40-53, per-tool docstrings).
  CANONICAL_TOOL_NAMES includes discover_market_data and
  check_market_data_health but NOT the older guide entry point (superseded
  by get_markets_guide per its docstring), so that name is excluded here;
  discover_market_data is retained (CANONICAL_TOOL_NAMES) as the older
  catalogue entry point, while get_markets_guide is the preferred guide entry:
  discover_market_data, query_market, query_volatility, query_correlations,
  query_rates, query_options, query_candles, query_profiles, query_studies,
  check_market_data_health, check_markets_health, get_markets_guide.
- Econ Data (economic-data master @ d05a53ca8d23,
  mcp_server/docstrings/__init__.py CANONICAL_TOOL_NAMES + TOOL_OPERATIONS):
  discover_economic_data, query_economic_calendar, query_economic_releases,
  query_economic_history, query_economic_quality, query_economic_state,
  health_check.
- PubFinance (treasury-cb xt/program38-docstrings @ b2a00d6e99ed,
  mcp_pubfinance/server.py registrations + mcp_pubfinance/v2 modules;
  cross-checked on xt/tcb-lead-2 @ 115df880dc95):
  discover_public_finance, query_public_finance_state, query_liquidity,
  query_fiscal, query_market_plumbing, query_treasury_debt,
  query_treasury_auctions, health_check.
- News (darth-feedor origin/main @ dff4a7c3e44c, ext_mcp/server.py
  @mcp.tool registrations; get_research_series is NOT registered there):
  check_news_health, list_articles, search_article_bullets,
  get_article_bullets, get_article_detail, aggregate_articles,
  article_graph, progressive_article_search, get_squawks,
  get_squawk_context, get_research, get_research_detail, get_news_guide.

Mapping source: REV section 7 ("Modifiche proposte 7") in
mcp-review-2026-12-20.txt. This script deliberately contains no legacy tool
names; do not add any here.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

TARGETS = [
    "plugins/outeredge/skills/outeredge/SKILL.md",
    "plugins/outeredge/skills/outeredge/references/advanced-workflows.md",
    "plugins/outeredge/skills/outeredge/references/client-reads.md",
    "plugins/outeredge/skills/outeredge/references/delegated-research.md",
    "plugins/outeredge/skills/outeredge/references/filing-bugs.md",
    "plugins/outeredge/skills/outeredge/references/newsletter-research-workflows.md",
    "plugins/outeredge/skills/outeredge/references/tool-selection-cheatsheet.md",
    "docs/tool-reference.md",
    "docs/workflows.md",
    "docs/concepts.md",
    "docs/troubleshooting.md",
    "docs/quickstart.md",
]

# Live v2 tool allowlist (see provenance in module docstring).
ALLOWLIST = frozenset(
    {
        # Market Data
        "discover_market_data",
        "query_market",
        "query_volatility",
        "query_correlations",
        "query_rates",
        "query_options",
        "query_candles",
        "query_profiles",
        "query_studies",
        "check_market_data_health",
        "check_markets_health",
        "get_markets_guide",
        # Econ Data
        "discover_economic_data",
        "query_economic_calendar",
        "query_economic_releases",
        "query_economic_history",
        "query_economic_quality",
        "query_economic_state",
        "health_check",
        # PubFinance
        "discover_public_finance",
        "query_public_finance_state",
        "query_liquidity",
        "query_fiscal",
        "query_market_plumbing",
        "query_treasury_debt",
        "query_treasury_auctions",
        # News (canonical registrations only)
        "check_news_health",
        "list_articles",
        "search_article_bullets",
        "get_article_bullets",
        "get_article_detail",
        "aggregate_articles",
        "article_graph",
        "progressive_article_search",
        "get_squawks",
        "get_squawk_context",
        "get_research",
        "get_research_detail",
        "get_news_guide",
    }
)

# Backticked snake_case tokens that are field names, parameters, enum values,
# or phases — not tool citations. Keep minimal and explicit.
NON_TOOL_TOKENS = frozenset(
    {
        "source_asof_utc",
        "published_at",
        "next_7_days",
        "this_week",
        "last_week",
        "next_week",
        "event_risk",
        "primary_dealers",
        "settlement_fails",
        "fed_liquidity",
        "reference_rates",
        "tic_flows",
        "asset_class",
        "curve_analysis",
        "stir_matrix",
        "next_action",
        "scope_id",
        "volume_profile",
        # asset_class enum values that contain an underscore (AssetClass literal @1cf8e35)
        "equity_index",
        "eurex_rates",
        # query_studies pipeline ids, a refusal code and an answer field (not tools)
        "pca_curve",
        "ns_stir",
        "futures_convexity",
        "data_limit",
        "missing_cell_count",
        "explained_shares",
        "input_changes_bp",
        "residuals_bp",
        "tau_ambiguous",
        "alt_fit_gap_bp",
        "ca_bp",
        "forward_rate",
        # concepts.md volatility output fields (not tools)
        "vol_regime",
        "vol_rv_annual",
        "vol_adr_pct",
        "vol_switch_risk",
        "tick_compression",
        "AMT_DAY",
        "AMT_EVENING",
        "POST_DAY",
    }
)

BACKTICK_RE = re.compile(r"`([^`\n]+)`")
SNAKE_RE = re.compile(r"^[a-z][a-z0-9_]*_[a-z0-9_]+$")


def extract(text: str) -> set[str]:
    found: set[str] = set()
    for raw in BACKTICK_RE.findall(text):
        token = raw.strip()
        # Skip wildcards (query_*, get_*), paths, and anything with spaces,
        # slashes, parens, or uppercase tool-like futures symbols.
        if "*" in token or " " in token or "/" in token or "(" in token:
            continue
        if SNAKE_RE.match(token):
            found.add(token)
    return found - NON_TOOL_TOKENS


# Explicit contracts (ESH27, SR3H27) are served. 1.1.0 told users that only the front continuous series is,
# so setup refused SR3 contracts (PROGRAM-139). Fail if that claim returns anywhere users or the skill read it.
# A sentence about one named tool ("only `c1` is accepted by `query_market`") can be true, so it passes. The claim
# about `query_candles` is false in every form, and so are the full forms of the claim, whatever tool they name.
_SERVED = r"(?:served|supported|available|accepted)\b"
_NO_TOOL = r"(?!\s+(?:by|in|for|from)\s+`?(?!query_candles)(?:query|get)_)"
FALSE_CLAIM_RE = re.compile(
    # "only the front continuous series is served", "Only `c1` is served."
    r"only\s+(?:the\s+)?(?:front\s+)?continuous(?:\s+(?:front|series|futures|symbols?|contracts?|form))*\s+(?:is|are)\s+" + _SERVED
    + r"|only\s+(?:the\s+)?(?:front\s+)?`?(?:\w+)?c1`?(?:\s+(?:front|series|futures|symbols?|contracts?|form))*"
    r"\s+(?:is|are)\s+" + _SERVED + _NO_TOOL
    # "explicit contracts are not served", "Contracts such as ESH27 are not served."
    + r"|\b(?:explicit|dated)\s+contracts?\s+(?:(?:is|are)\s+(?:not|never)|isn't|aren't)\s+" + _SERVED
    + r"|\bcontracts?\s+such\s+as\b[^.;:|\n]{0,60}?\s(?:(?:is|are)\s+(?:not|never)|isn't|aren't)\s+" + _SERVED
    + r"|\bcontracts?\b[^.;:|\n]{0,60}?\s(?:(?:is|are)\s+(?:not|never)|isn't|aren't)\s+" + _SERVED + _NO_TOOL
    + r"|(?:(?<!`)\b(?:we|server|service|connector|plugin|skill|outeredge)|\bquery_candles)`?\s+(?:does|do)(?:\s+not|n't)\s+(?:serve|support|accept)\s+(?:explicit|dated|single)\s+contracts?"
    r"|second\s+continuous\s+series",
    re.IGNORECASE,
)
# Checked on every run, so a change of the pattern cannot stop it from finding the claim.
FALSE_EXAMPLES = (
    "Only the front continuous series is served.",
    "Only c1 is served.",
    "Only `ESc1` is supported.",
    "Explicit contracts are not served.",
    "Contracts such as ESH27 are not served.",
    "The server does not accept explicit contracts.",
    "Explicit contracts aren't served.",
    "Only the front continuous series is served by `query_candles`.",
    "Only `c1` is accepted by `query_candles`.",
    "Explicit contracts are not served by `query_candles`.",
    "`query_candles` does not serve explicit contracts.",
    "We do not serve explicit contracts.",
)
TRUE_EXAMPLES = (
    "`c1` is the only continuous form; there is no `c2`.",
    "An explicit contract does not appear in `query_candles` discover, which lists the continuous series.",
    "While the market is open only the bar that is still forming is served.",
    "`query_market` does not accept single contracts.",
    "Only `c1` is accepted by `query_market`.",
    "Some contracts are not available in `query_profiles`.",
)


def false_claims() -> list[str]:
    skill = REPO / "plugins/outeredge/skills/outeredge"
    files = [REPO / "README.md", *(REPO / "docs").rglob("*.md"), *skill.rglob("*.md"), *skill.rglob("*.json")]
    return [
        f"{path.relative_to(REPO)}: {' '.join(match.group(0).split())}"
        for path in sorted(files)
        for match in FALSE_CLAIM_RE.finditer(path.read_text(encoding="utf-8"))
    ]


def main() -> int:
    wrong = [t for t in FALSE_EXAMPLES if not FALSE_CLAIM_RE.search(t)] + [t for t in TRUE_EXAMPLES if FALSE_CLAIM_RE.search(t)]
    if wrong:
        print("The pattern FALSE_CLAIM_RE no longer sorts its own examples:", *wrong, sep="\n  ")
        return 1
    claims = false_claims()
    if claims:
        print("FALSE claim about explicit contracts (they are served):")
        for claim in claims:
            print(f"  {claim}")
        return 1

    unknown: dict[str, list[str]] = {}
    cited: set[str] = set()
    for rel in TARGETS:
        path = REPO / rel
        if not path.exists():
            print(f"MISSING: {rel}", file=sys.stderr)
            unknown.setdefault("<missing-target>", []).append(rel)
            continue
        names = extract(path.read_text(encoding="utf-8"))
        cited |= names
        for name in sorted(names - ALLOWLIST):
            unknown.setdefault(name, []).append(rel)

    if unknown:
        print(f"UNKNOWN tool-like names ({len(unknown)}):")
        for name in sorted(unknown):
            print(f"  {name}  cited in: {', '.join(unknown[name])}")
        return 1

    print(
        f"OK: {len(cited)} tool-like names cited across {len(TARGETS)} files; "
        f"0 unknown (allowlist of {len(ALLOWLIST)} live v2 tools)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
