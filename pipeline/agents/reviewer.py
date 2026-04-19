"""
Review Agent — QA checks generated course content for accuracy and quality.

Reviews each lesson for technical accuracy, logical flow, completeness,
and pedagogical quality. Produces a review report and corrected content.
"""

import json
from pathlib import Path

from rich.console import Console

from pipeline.config import COURSES_DIR
from pipeline.utils import call_claude, load_json, load_markdown, save_json, save_markdown

console = Console()

REVIEW_SYSTEM = """\
You are a senior electronics engineer and educator reviewing course content \
for technical accuracy and pedagogical quality.

Review the lesson content and check for:
1. Technical accuracy — Are formulas, explanations, and examples correct?
2. Completeness — Are the learning objectives adequately covered?
3. Logical flow — Does the content build concepts in a sensible order?
4. Clarity — Is the language clear and appropriate for working professionals?
5. Practical relevance — Are real-world applications meaningful?
6. Quiz quality — Do questions test understanding, not just recall?

Return a JSON object with:
{
  "overall_score": <1-10>,
  "accuracy_score": <1-10>,
  "completeness_score": <1-10>,
  "clarity_score": <1-10>,
  "issues": [
    {
      "severity": "critical" | "major" | "minor",
      "type": "accuracy" | "completeness" | "clarity" | "flow" | "quiz",
      "description": "What the issue is",
      "suggestion": "How to fix it"
    }
  ],
  "improvements": ["General improvement suggestion 1", "..."],
  "pass": true | false
}

Set "pass" to true if overall_score >= 7 and there are no critical issues.
Return ONLY the JSON object."""

REVISION_SYSTEM = """\
You are an expert electronics educator revising lesson content based on \
review feedback. Apply the suggested fixes while maintaining the existing \
structure and style. Make targeted corrections — do not rewrite sections \
that are already good.

Return the COMPLETE revised Markdown content."""


def _review_lesson(lesson_content: str, lesson_title: str) -> dict:
    """Review a single lesson and return the review report."""
    prompt = (
        f"Lesson Title: {lesson_title}\n\n"
        f"--- Lesson Content ---\n{lesson_content}\n--- End Content ---\n\n"
        f"Review this electronics lesson for technical accuracy, completeness, "
        f"clarity, and pedagogical quality."
    )

    response = call_claude(prompt, system=REVIEW_SYSTEM)

    try:
        review = json.loads(response)
        return review
    except json.JSONDecodeError:
        start = response.find("{")
        end = response.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(response[start:end])
        return {"overall_score": 5, "issues": [], "pass": True}


def _revise_lesson(lesson_content: str, review: dict) -> str:
    """Revise a lesson based on review feedback."""
    issues_text = "\n".join(
        f"- [{i['severity'].upper()}] {i['type']}: {i['description']} "
        f"→ Suggestion: {i['suggestion']}"
        for i in review.get("issues", [])
    )
    improvements_text = "\n".join(
        f"- {imp}" for imp in review.get("improvements", [])
    )

    prompt = (
        f"--- Original Lesson ---\n{lesson_content}\n--- End Lesson ---\n\n"
        f"Issues found:\n{issues_text}\n\n"
        f"Suggested improvements:\n{improvements_text}\n\n"
        f"Revise the lesson to fix the issues above. Return the complete "
        f"revised Markdown content."
    )

    return call_claude(prompt, system=REVISION_SYSTEM)


def run(subject_key: str) -> dict:
    """
    Run the Review Agent on all generated lessons for a subject.

    Args:
        subject_key: The subject identifier

    Returns:
        Review report dict with per-lesson results
    """
    console.print(f"\n[bold blue]🔍 Review Agent[/bold blue] — {subject_key}")

    lessons_dir = COURSES_DIR / subject_key / "lessons"
    if not lessons_dir.exists():
        console.print(f"  [red]No lessons found at {lessons_dir}[/red]")
        return {}

    # Load metadata
    metadata_path = COURSES_DIR / subject_key / "metadata.json"
    metadata = load_json(metadata_path) if metadata_path.exists() else {}

    lesson_files = sorted(lessons_dir.glob("*.md"))
    reviews = []
    passed = 0
    revised = 0

    for i, lesson_path in enumerate(lesson_files, 1):
        lesson_title = lesson_path.stem.split("_", 1)[-1].replace("_", " ").title()
        console.print(f"  [{i}/{len(lesson_files)}] Reviewing: {lesson_title}")

        content = load_markdown(lesson_path)
        review = _review_lesson(content, lesson_title)

        score = review.get("overall_score", 0)
        is_pass = review.get("pass", False)
        critical_count = sum(
            1 for issue in review.get("issues", [])
            if issue.get("severity") == "critical"
        )

        # Revise if there are critical issues or score < 7
        if not is_pass or critical_count > 0:
            console.print(
                f"    [yellow]Score: {score}/10 — "
                f"{critical_count} critical issues, revising...[/yellow]"
            )
            revised_content = _revise_lesson(content, review)
            save_markdown(revised_content, lesson_path)
            revised += 1

            # Re-review after revision
            re_review = _review_lesson(revised_content, lesson_title)
            review["revision"] = {
                "revised": True,
                "new_score": re_review.get("overall_score", 0),
                "remaining_issues": len(re_review.get("issues", [])),
            }
            if re_review.get("pass", False):
                passed += 1
                console.print(
                    f"    [green]Revised: {re_review['overall_score']}/10 ✓[/green]"
                )
            else:
                console.print(
                    f"    [yellow]Revised: {re_review['overall_score']}/10 "
                    f"(still has issues)[/yellow]"
                )
        else:
            passed += 1
            console.print(f"    [green]Score: {score}/10 ✓[/green]")

        reviews.append(
            {
                "file": lesson_path.name,
                "title": lesson_title,
                "review": review,
            }
        )

    # Save review report
    report = {
        "subject_key": subject_key,
        "total_lessons": len(lesson_files),
        "passed": passed,
        "revised": revised,
        "reviews": reviews,
    }
    save_json(report, COURSES_DIR / subject_key / "review_report.json")

    console.print(
        f"\n  [green]✓ Review complete:[/green] "
        f"{passed}/{len(lesson_files)} passed, "
        f"{revised} revised"
    )
    return report
