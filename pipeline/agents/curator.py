"""
Curator Agent — Evaluates, ranks, and deduplicates collected resources.

Takes raw resources from the Researcher Agent and produces a curated,
quality-ranked set of learning resources for each topic.
"""

import json

from rich.console import Console

from pipeline.config import CURATED_DIR, RAW_RESOURCES_DIR
from pipeline.utils import call_claude, load_json, save_json

console = Console()

CURATION_SYSTEM = """\
You are an expert electronics educator curating learning resources for \
working professionals who want to learn electronics fundamentals.

Given a list of resources for an electronics topic, evaluate each one and:
1. Remove duplicates (same content, different URLs)
2. Remove low-quality, broken, or irrelevant resources
3. Rate each remaining resource from 1-5 on:
   - relevance: How well it covers the topic
   - quality: Production quality, clarity, accuracy
   - accessibility: How beginner-friendly it is
4. Sort by overall score (relevance + quality + accessibility)
5. Select the top resources (aim for 5-8 best resources per topic)

For each selected resource, also extract the key concepts it covers.

Return a JSON array of objects with these fields:
- title (string)
- url (string)
- source (string)
- type (string): video/article/tutorial/textbook/reference/course
- difficulty (string): beginner/intermediate/advanced
- description (string): 1-2 sentence summary
- relevance_score (int): 1-5
- quality_score (int): 1-5
- accessibility_score (int): 1-5
- key_concepts (array of strings): concepts covered by this resource

Return ONLY the JSON array, no other text."""


def _curate_topic_resources(topic: str, resources: list[dict]) -> list[dict]:
    """Use Claude to curate and rank resources for a single topic."""
    if not resources:
        return []

    resources_text = json.dumps(resources, indent=2)

    prompt = (
        f"Topic: {topic}\n\n"
        f"Here are the collected resources:\n{resources_text}\n\n"
        f"Curate these resources: remove duplicates, evaluate quality, "
        f"rank them, and return the best 5-8 resources."
    )

    response = call_claude(prompt, system=CURATION_SYSTEM)

    try:
        curated = json.loads(response)
        if isinstance(curated, list):
            # Sort by total score descending
            for r in curated:
                r["total_score"] = (
                    r.get("relevance_score", 0)
                    + r.get("quality_score", 0)
                    + r.get("accessibility_score", 0)
                )
            curated.sort(key=lambda x: x["total_score"], reverse=True)
            return curated
    except json.JSONDecodeError:
        pass

    # Fallback: return original resources as-is
    return resources


def run(
    subject_key: str, raw_resources: dict[str, list[dict]] | None = None
) -> dict[str, list[dict]]:
    """
    Run the Curator Agent for a given subject.

    Args:
        subject_key: The subject identifier (e.g., "basic_circuits")
        raw_resources: Optional dict of topic_slug -> resources.
                       If None, loads from disk.

    Returns:
        Dict mapping topic slugs to lists of curated resource dicts
    """
    console.print(f"\n[bold blue]📋 Curator Agent[/bold blue] — {subject_key}")

    # Load raw resources from disk if not provided
    if raw_resources is None:
        raw_dir = RAW_RESOURCES_DIR / subject_key
        if not raw_dir.exists():
            console.print(f"  [red]No raw resources found at {raw_dir}[/red]")
            return {}

        raw_resources = {}
        for file_path in sorted(raw_dir.glob("*.json")):
            data = load_json(file_path)
            topic_slug = file_path.stem
            raw_resources[topic_slug] = data.get("resources", [])

    curated_all: dict[str, list[dict]] = {}
    total_before = 0
    total_after = 0

    topics = list(raw_resources.items())
    for i, (topic_slug, resources) in enumerate(topics, 1):
        topic_name = topic_slug.replace("_", " ").title()
        console.print(f"  [{i}/{len(topics)}] Curating: {topic_name}")

        total_before += len(resources)
        curated = _curate_topic_resources(topic_name, resources)
        curated_all[topic_slug] = curated
        total_after += len(curated)

        # Save curated results
        output_path = CURATED_DIR / subject_key / f"{topic_slug}.json"
        save_json(
            {
                "topic": topic_name,
                "topic_slug": topic_slug,
                "resource_count": len(curated),
                "resources": curated,
            },
            output_path,
        )

        console.print(
            f"    {len(resources)} raw → {len(curated)} curated "
            f"(top score: {curated[0]['total_score'] if curated else 'N/A'})"
        )

    console.print(
        f"\n  [green]✓ Curator complete:[/green] "
        f"{total_before} raw → {total_after} curated resources"
    )
    return curated_all
