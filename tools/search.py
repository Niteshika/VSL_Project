"""
Search Tool — Tavily-powered web research for the Research Agent.

Builds targeted queries from the coordinator brief and product description,
runs them through Tavily, and returns formatted results ready to inject
into the research prompt.
"""

import json
import os
from typing import Optional

from tavily import TavilyClient


def _build_queries(product_description: str, coordinator_brief: str) -> list[str]:
    """
    Extract search queries from the coordinator brief.
    Falls back to product-description-based queries if JSON parsing fails.
    """
    queries = []

    try:
        brief = json.loads(coordinator_brief)
        research = brief.get("research_assignment", {})
        product_summary = brief.get("product_summary", product_description[:120])
        competitive_landscape = research.get("competitive_landscape", "")
        focus_areas = research.get("focus_areas", [])
        key_questions = research.get("key_questions", [])

        # Query 1 — competitor landscape
        if competitive_landscape:
            queries.append(f"{competitive_landscape} competitors comparison review 2024")
        else:
            queries.append(f"{product_summary} top competitors alternatives comparison")

        # Query 2 — customer pain points from focus areas
        if focus_areas:
            queries.append(f"{focus_areas[0]} customer pain points frustrations reddit")
        else:
            queries.append(f"{product_summary} customer problems complaints frustrations")

        # Query 3 — market positioning / trends
        if len(focus_areas) > 1:
            queries.append(f"{focus_areas[1]} market positioning trends 2024")
        else:
            queries.append(f"{product_summary} market trends growth opportunities 2024")

        # Query 4 — key question or objections
        if key_questions:
            queries.append(key_questions[0])
        else:
            queries.append(f"why do people stop using {product_summary} alternatives")

    except (json.JSONDecodeError, KeyError, TypeError):
        # Fallback queries derived directly from product description
        desc = product_description[:120]
        queries = [
            f"{desc} competitors alternatives comparison review",
            f"{desc} customer pain points problems reddit",
            f"{desc} market trends positioning 2024",
            f"why people switch from {desc} alternatives",
        ]

    return queries[:4]  # Always return exactly 4 queries


def _format_results(query: str, results: list[dict]) -> str:
    """Format a single search result set into a readable block."""
    lines = [f"### Search: {query}"]
    for i, r in enumerate(results[:3], 1):  # Top 3 results per query
        title = r.get("title", "No title")
        url = r.get("url", "")
        content = r.get("content", "").strip()
        lines.append(f"\n[{i}] {title}\n{url}\n{content}")
    return "\n".join(lines)


def run_research_searches(
    product_description: str,
    coordinator_brief: str,
    max_results_per_query: int = 3,
) -> str:
    """
    Run 4 targeted Tavily searches based on the coordinator brief.
    Returns a formatted string of all results to inject into the research prompt.
    """
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return "[Web Search Unavailable — TAVILY_API_KEY not set. Proceeding with training knowledge only.]"

    client = TavilyClient(api_key=api_key)
    queries = _build_queries(product_description, coordinator_brief)

    all_results = []
    for query in queries:
        try:
            print(f"  [Search] {query}")
            response = client.search(
                query=query,
                search_depth="basic",
                max_results=max_results_per_query,
                include_answer=False,
            )
            results = response.get("results", [])
            all_results.append(_format_results(query, results))
        except Exception as e:
            all_results.append(f"### Search: {query}\n[Search failed: {e}]")

    return "\n\n".join(all_results)
