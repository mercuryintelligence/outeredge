---
title: Outeredge Docs
description: Outeredge documentation landing page and navigation map.
nav_order: 1
publish: true
---

# Outeredge Docs

Outeredge connects your agents to market data, economic calendars, public finance data, and news and newsletter research through MCP.

These docs are intentionally compact: fewer pages, more substance per page. Start with setup, then use the workflow guide when you know the market question, the tool reference when you need exact tool names/parameters, and the concepts guide when you need to interpret returned market structure.

## Documentation map

| Page | Use it for |
|---|---|
| [Connect a client](connect-a-client.md) | Install or configure Outeredge for your client, and set up authentication. |
| [[quickstart|Quickstart]] | What Outeredge is, how to install it, and how to invoke `/outeredge`. |
| [[workflows|Workflows]] | Morning brief, market scan, instrument deep dive, rates/STIR, liquidity, newsletter research. |
| [[tool-reference|Tool reference]] | All MCP tools grouped by service, with source-backed descriptions, parameters, defaults, and guardrails. |
| [[concepts|Concepts]] | AMT, volatility regime, LCI/liquidity pillars, curve/STIR, newsletter retrieval model. |
| [[troubleshooting|Troubleshooting]] | MCP connection, sign-in, Desktop connector, stale/missing data. |
| [Workspace host matrix](workspace-hosts.md) | Which Workspace features each client supports, verified or only documented. |

## Start here

1. [Connect your client](connect-a-client.md).
2. Say `outeredge setup` and answer up to three short questions.
3. Say `Give me a tour of what the Outeredge connector offers`.
4. Ask your first question, for example `/outeredge morning brief`.

[//]: # (Place for the video tour: add the link here when it is public.)

If your client has no skill, skip the setup and paste this instead:

> Use the Outeredge tools. Read their guides first, then give me a short tour of what I can ask, with one example question for each area.

## What Outeredge is best at

Outeredge is strongest when the answer needs more than one layer of market context:

1. **Regime** — what macro/market state are we in?
2. **Price** — what is actually moving?
3. **Structure** — is the auction accepting or rejecting the move?
4. **Volatility** — is the move orderly, compressed, or expanding?
5. **Liquidity** — are fiscal/Fed/plumbing conditions supportive or restrictive?
6. **Narrative** — does live news or newsletter research explain the move?


_Last verified against the live MCP tool list: 2026-12-23._
