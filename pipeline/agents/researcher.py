"""
Researcher Agent — Searches the web for free electronics learning resources.

Finds YouTube videos, articles, tutorials, datasheets, and open textbooks
for each topic in a subject area using DuckDuckGo search.
"""

import json
import time

from duckduckgo_search import DDGS
from rich.console import Console

from pipeline.config import (
    MAX_SEARCH_RESULTS,
    RAW_RESOURCES_DIR,
    SEARCH_PAUSE_SECONDS,
)
from pipeline.utils import call_claude, save_json

console = Console()

SEARCH_QUERIES_SYSTEM = """\
You are an expert electronics educator. Given a topic in electronics, \
generate search queries to find the best free learning resources online.

Return a JSON array of search query strings. Include queries targeting:
- YouTube tutorial videos
- Free articles and tutorials
- Open textbooks and course materials
- Datasheets and reference guides (when relevant)

Return ONLY the JSON array, no other text."""

RESOURCE_EXTRACTION_SYSTEM = """\
You are an expert at evaluating electronics learning resources. \
Given a list of search results for an electronics topic, extract and \
structure each result as a learning resource.

For each result, determine:
- type: "video", "article", "tutorial", "textbook", "reference", or "course"
- estimated difficulty: "beginner", "intermediate", or "advanced"
- a brief description of what the learner will gain

Return a JSON array of objects with these fields:
- title (string)
- url (string)
- source (string): the website/channel name
- type (string): one of the types above
- difficulty (string): beginner/intermediate/advanced
- description (string): 1-2 sentence summary of what the resource covers

Return ONLY the JSON array, no other text."""


def _generate_search_queries(topic: str, subject_name: str) -> list[str]:
    """Use Claude to generate targeted search queries for a topic."""
    prompt = (
        f"Subject: {subject_name}\n"
        f"Topic: {topic}\n\n"
        f"Generate 4-5 search queries to find the best free learning resources "
        f"for this electronics topic. Target YouTube, tutorials, and articles."
    )
    response = call_claude(prompt, system=SEARCH_QUERIES_SYSTEM)

    # Parse JSON from response
    try:
        queries = json.loads(response)
        if isinstance(queries, list):
            return queries[:5]
    except json.JSONDecodeError:
        pass

    # Fallback: generate basic queries
    return [
        f"{topic} tutorial for beginners",
        f"{topic} electronics explained YouTube",
        f"{topic} free course electronics",
    ]


def _search_web(query: str) -> list[dict]:
    """Search DuckDuckGo and return results."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=MAX_SEARCH_RESULTS))
        return results
    except Exception as e:
        console.print(f"  [yellow]Search failed for '{query}': {e}[/yellow]")
        return []


def _search_videos(query: str) -> list[dict]:
    """Search DuckDuckGo for videos and return results."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.videos(query, max_results=5))
        return results
    except Exception as e:
        console.print(f"  [yellow]Video search failed for '{query}': {e}[/yellow]")
        return []


def _extract_resources(
    topic: str, web_results: list[dict], video_results: list[dict]
) -> list[dict]:
    """Use Claude to structure raw search results into learning resources."""
    # Format search results for Claude
    formatted = "Web Results:\n"
    for r in web_results:
        formatted += f"- Title: {r.get('title', 'N/A')}\n"
        formatted += f"  URL: {r.get('href', r.get('link', 'N/A'))}\n"
        formatted += f"  Snippet: {r.get('body', r.get('snippet', 'N/A'))}\n\n"

    formatted += "\nVideo Results:\n"
    for r in video_results:
        formatted += f"- Title: {r.get('title', 'N/A')}\n"
        formatted += f"  URL: {r.get('content', r.get('url', 'N/A'))}\n"
        formatted += f"  Publisher: {r.get('publisher', 'N/A')}\n"
        formatted += f"  Duration: {r.get('duration', 'N/A')}\n\n"

    prompt = (
        f"Topic: {topic}\n\n"
        f"Here are search results for this electronics topic:\n\n"
        f"{formatted}\n"
        f"Extract and structure these as learning resources."
    )

    response = call_claude(prompt, system=RESOURCE_EXTRACTION_SYSTEM)

    try:
        resources = json.loads(response)
        if isinstance(resources, list):
            return resources
    except json.JSONDecodeError:
        pass

    return []


def run(subject_key: str, subject_config: dict) -> dict[str, list[dict]]:
    """
    Run the Researcher Agent for a given subject.

    Args:
        subject_key: The subject identifier (e.g., "basic_circuits")
        subject_config: The subject configuration dict from config.SUBJECTS

    Returns:
        Dict mapping topic slugs to lists of resource dicts
    """
    subject_name = subject_config["name"]
    topics = subject_config["topics"]
    all_resources: dict[str, list[dict]] = {}

    console.print(f"\n[bold blue]🔍 Researcher Agent[/bold blue] — {subject_name}")
    console.print(f"  Searching for resources across {len(topics)} topics...\n")

    for i, topic in enumerate(topics, 1):
        console.print(f"  [{i}/{len(topics)}] {topic}")

        # Generate search queries
        queries = _generate_search_queries(topic, subject_name)

        # Collect all search results
        web_results = []
        video_results = []
        for query in queries:
            web_results.extend(_search_web(query))
            time.sleep(SEARCH_PAUSE_SECONDS)

        # Also search for videos specifically
        video_query = f"{topic} electronics tutorial"
        video_results = _search_videos(video_query)
        time.sleep(SEARCH_PAUSE_SECONDS)

        # Deduplicate by URL
        seen_urls = set()
        unique_web = []
        for r in web_results:
            url = r.get("href", r.get("link", ""))
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_web.append(r)

        # Extract structured resources using Claude
        resources = _extract_resources(topic, unique_web, video_results)

        # Create topic slug for file naming
        topic_slug = (
            topic.lower()
            .replace(",", "")
            .replace("(", "")
            .replace(")", "")
            .replace(" ", "_")[:60]
        )
        all_resources[topic_slug] = resources

        # Save per-topic results
        output_path = RAW_RESOURCES_DIR / subject_key / f"{topic_slug}.json"
        save_json(
            {"topic": topic, "resources": resources, "query_count": len(queries)},
            output_path,
        )

        console.print(f"    Found {len(resources)} resources")

    console.print(
        f"\n  [green]✓ Researcher complete:[/green] "
        f"{sum(len(v) for v in all_resources.values())} total resources"
    )
    return all_resources
