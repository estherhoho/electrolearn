"""
Taxonomy Agent — Organizes knowledge into a structured graph with prerequisites.

Takes the curated resources and subject topics, then builds a hierarchical
knowledge structure: Subject → Modules → Lessons, with prerequisite mappings.
"""

import json

from rich.console import Console

from pipeline.config import COURSES_DIR
from pipeline.utils import call_claude, save_json

console = Console()

TAXONOMY_SYSTEM = """\
You are an expert electronics curriculum designer creating a structured \
learning path for working professionals. Your task is to organize electronics \
topics into a logical course structure with modules and lessons.

Design principles:
- Start from fundamentals, build up gradually
- Each lesson should take 20-40 minutes
- Group related concepts into modules of 3-5 lessons
- Map clear prerequisite relationships
- Include practical application context for each lesson
- Target audience: working professionals (not university students)

Return a JSON object with this structure:
{
  "subject": "Subject Name",
  "estimated_total_hours": <number>,
  "modules": [
    {
      "id": "mod_01",
      "title": "Module Title",
      "description": "What this module covers",
      "lessons": [
        {
          "id": "les_01",
          "title": "Lesson Title",
          "description": "What this lesson covers",
          "duration_minutes": 30,
          "difficulty": "beginner",
          "prerequisites": [],
          "learning_objectives": ["Objective 1", "Objective 2"],
          "key_concepts": ["concept1", "concept2"],
          "practical_application": "How this applies in real work"
        }
      ]
    }
  ]
}

Return ONLY the JSON object, no other text."""


def run(
    subject_key: str,
    subject_config: dict,
    curated_resources: dict[str, list[dict]] | None = None,
) -> dict:
    """
    Run the Taxonomy Agent to create a knowledge graph for a subject.

    Args:
        subject_key: The subject identifier
        subject_config: The subject configuration from config.SUBJECTS
        curated_resources: Optional curated resources to inform the structure

    Returns:
        The knowledge graph / course taxonomy dict
    """
    subject_name = subject_config["name"]
    topics = subject_config["topics"]
    difficulty = subject_config["difficulty"]

    console.print(f"\n[bold blue]🗂️  Taxonomy Agent[/bold blue] — {subject_name}")

    # Build context about available resources
    resource_context = ""
    if curated_resources:
        resource_context = "\n\nAvailable curated resources by topic:\n"
        for slug, resources in curated_resources.items():
            topic_name = slug.replace("_", " ").title()
            concepts = set()
            for r in resources:
                concepts.update(r.get("key_concepts", []))
            resource_context += (
                f"- {topic_name}: {len(resources)} resources, "
                f"concepts: {', '.join(list(concepts)[:5])}\n"
            )

    prompt = (
        f"Subject: {subject_name}\n"
        f"Overall difficulty: {difficulty}\n"
        f"Description: {subject_config['description']}\n\n"
        f"Topics to cover:\n"
        + "\n".join(f"- {t}" for t in topics)
        + f"\n{resource_context}\n\n"
        f"Create a structured course taxonomy with modules and lessons. "
        f"Organize these topics into a logical learning progression suitable "
        f"for working professionals. Group related topics into modules of "
        f"3-5 lessons each."
    )

    console.print("  Generating course taxonomy...")
    response = call_claude(prompt, system=TAXONOMY_SYSTEM)

    try:
        taxonomy = json.loads(response)
    except json.JSONDecodeError:
        # Try to extract JSON from response
        start = response.find("{")
        end = response.rfind("}") + 1
        if start >= 0 and end > start:
            taxonomy = json.loads(response[start:end])
        else:
            raise ValueError("Failed to parse taxonomy response as JSON")

    # Save the taxonomy
    output_path = COURSES_DIR / subject_key / "taxonomy.json"
    save_json(taxonomy, output_path)

    # Print summary
    total_lessons = sum(
        len(m.get("lessons", [])) for m in taxonomy.get("modules", [])
    )
    console.print(
        f"  [green]✓ Taxonomy complete:[/green] "
        f"{len(taxonomy.get('modules', []))} modules, "
        f"{total_lessons} lessons, "
        f"~{taxonomy.get('estimated_total_hours', '?')} hours"
    )

    return taxonomy
