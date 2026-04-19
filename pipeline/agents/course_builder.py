"""
Course Builder Agent — Designs the full course outline with resources mapped to lessons.

Takes the taxonomy (knowledge graph) and curated resources, then produces
a complete course outline with resources assigned to each lesson.
"""

import json

from rich.console import Console

from pipeline.config import COURSES_DIR, CURATED_DIR
from pipeline.utils import call_claude, load_json, save_json

console = Console()

COURSE_BUILDER_SYSTEM = """\
You are an expert course designer building an electronics course for \
working professionals. Given a course taxonomy and available curated resources, \
create a detailed course outline that maps resources to each lesson.

For each lesson, select the most relevant resources and order them for \
optimal learning (conceptual overview first, then deeper dives, then practice).

Return a JSON object with this structure:
{
  "subject": "Subject Name",
  "description": "Course description",
  "difficulty": "beginner",
  "estimated_total_hours": <number>,
  "modules": [
    {
      "id": "mod_01",
      "title": "Module Title",
      "description": "Module description",
      "lessons": [
        {
          "id": "les_01",
          "title": "Lesson Title",
          "description": "Lesson description",
          "duration_minutes": 30,
          "difficulty": "beginner",
          "prerequisites": [],
          "learning_objectives": ["obj1", "obj2"],
          "key_concepts": ["concept1", "concept2"],
          "practical_application": "Real-world relevance",
          "resources": [
            {
              "title": "Resource Title",
              "url": "https://...",
              "source": "Source name",
              "type": "video",
              "description": "Why this resource is useful for this lesson",
              "is_primary": true
            }
          ]
        }
      ]
    }
  ]
}

Return ONLY the JSON object, no other text."""


def _load_curated_resources(subject_key: str) -> dict[str, list[dict]]:
    """Load all curated resources for a subject from disk."""
    curated_dir = CURATED_DIR / subject_key
    resources = {}
    if curated_dir.exists():
        for file_path in sorted(curated_dir.glob("*.json")):
            data = load_json(file_path)
            topic_slug = file_path.stem
            resources[topic_slug] = data.get("resources", [])
    return resources


def run(
    subject_key: str,
    subject_config: dict,
    taxonomy: dict | None = None,
    curated_resources: dict[str, list[dict]] | None = None,
) -> dict:
    """
    Run the Course Builder Agent.

    Args:
        subject_key: The subject identifier
        subject_config: The subject configuration from config.SUBJECTS
        taxonomy: The knowledge graph from the Taxonomy Agent
        curated_resources: Curated resources from the Curator Agent

    Returns:
        The complete course outline dict
    """
    console.print(
        f"\n[bold blue]📐 Course Builder Agent[/bold blue] — {subject_config['name']}"
    )

    # Load taxonomy from disk if not provided
    if taxonomy is None:
        taxonomy_path = COURSES_DIR / subject_key / "taxonomy.json"
        if taxonomy_path.exists():
            taxonomy = load_json(taxonomy_path)
        else:
            raise FileNotFoundError(f"No taxonomy found at {taxonomy_path}")

    # Load curated resources if not provided
    if curated_resources is None:
        curated_resources = _load_curated_resources(subject_key)

    # Format resources for Claude
    resources_text = ""
    for slug, resources in curated_resources.items():
        topic_name = slug.replace("_", " ").title()
        resources_text += f"\n--- {topic_name} ---\n"
        for r in resources[:8]:  # Top 8 per topic
            resources_text += (
                f"  - {r.get('title', 'N/A')} ({r.get('type', 'N/A')})\n"
                f"    URL: {r.get('url', 'N/A')}\n"
                f"    Source: {r.get('source', 'N/A')}\n"
                f"    Difficulty: {r.get('difficulty', 'N/A')}\n"
                f"    Description: {r.get('description', 'N/A')}\n"
            )

    taxonomy_text = json.dumps(taxonomy, indent=2)

    prompt = (
        f"Course Taxonomy:\n{taxonomy_text}\n\n"
        f"Available Curated Resources:\n{resources_text}\n\n"
        f"Build a complete course outline. Map the most relevant resources to "
        f"each lesson. Mark the single best resource per lesson as 'is_primary': true. "
        f"Ensure every lesson has at least 2-3 resources."
    )

    console.print("  Building course outline with resource mapping...")
    response = call_claude(prompt, system=COURSE_BUILDER_SYSTEM)

    try:
        outline = json.loads(response)
    except json.JSONDecodeError:
        start = response.find("{")
        end = response.rfind("}") + 1
        if start >= 0 and end > start:
            outline = json.loads(response[start:end])
        else:
            raise ValueError("Failed to parse course outline as JSON")

    # Save the outline
    output_path = COURSES_DIR / subject_key / "outline.json"
    save_json(outline, output_path)

    # Print summary
    total_lessons = sum(
        len(m.get("lessons", [])) for m in outline.get("modules", [])
    )
    total_resources = sum(
        len(les.get("resources", []))
        for m in outline.get("modules", [])
        for les in m.get("lessons", [])
    )
    console.print(
        f"  [green]✓ Course outline complete:[/green] "
        f"{len(outline.get('modules', []))} modules, "
        f"{total_lessons} lessons, "
        f"{total_resources} mapped resources"
    )

    return outline
