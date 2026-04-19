"""
Content Generator Agent — Creates lesson content in Markdown format.

Takes the course outline and generates rich lesson content including
explanations, formulas, real-world examples, and self-assessment quizzes.
"""

import json

from rich.console import Console

from pipeline.config import COURSES_DIR
from pipeline.utils import call_claude, load_json, save_json, save_markdown

console = Console()

LESSON_SYSTEM = """\
You are an expert electronics educator writing lesson content for working \
professionals. Write clear, practical, and engaging content.

Writing guidelines:
- Assume the reader is an intelligent adult with no electronics background
- Use real-world analogies to explain abstract concepts
- Include relevant formulas with clear explanations of each variable
- Give practical examples from everyday electronics
- Keep explanations concise but thorough
- Use a professional but approachable tone

Format the lesson in Markdown with this structure:

# [Lesson Title]

## Overview
Brief introduction to the topic and why it matters.

## Learning Objectives
- Objective 1
- Objective 2

## Core Concepts

### [Concept 1 Heading]
Explanation with examples...

### [Concept 2 Heading]
Explanation with examples...

## Key Formulas
(if applicable — use clear notation)

## Real-World Applications
How these concepts apply in practice.

## Common Misconceptions
What people often get wrong about this topic.

## Summary
Key takeaways in bullet points.

## Self-Assessment Quiz

**Q1:** Question text
- A) Option
- B) Option
- C) Option
- D) Option

<details>
<summary>Show Answer</summary>
**Answer: B)** Explanation of why this is correct.
</details>

(Include 10 quiz questions per lesson)

## Recommended Resources
(List will be provided separately — just include placeholder)

Write the COMPLETE lesson content. Do not abbreviate or use placeholders \
for the main content sections."""

QUIZ_SYSTEM = """\
You are an electronics educator creating assessment questions. \
Given a lesson topic and its key concepts, create quiz questions that \
test understanding, not just memorization.

Return a JSON array of question objects:
[
  {
    "question": "Question text",
    "options": ["A) option", "B) option", "C) option", "D) option"],
    "correct_answer": "B",
    "explanation": "Why B is correct and common mistakes"
  }
]

Include 10 questions per lesson, ranging from basic recall to application and analysis.
Return ONLY the JSON array."""


def _generate_lesson_content(lesson: dict, module_title: str, subject: str) -> str:
    """Generate Markdown content for a single lesson."""
    resources_text = ""
    for r in lesson.get("resources", []):
        primary = " ⭐ (Primary)" if r.get("is_primary") else ""
        resources_text += (
            f"- [{r.get('title', 'Resource')}]({r.get('url', '#')})"
            f" — {r.get('type', 'resource')}{primary}\n"
            f"  {r.get('description', '')}\n"
        )

    prompt = (
        f"Subject: {subject}\n"
        f"Module: {module_title}\n"
        f"Lesson: {lesson['title']}\n"
        f"Description: {lesson.get('description', '')}\n"
        f"Difficulty: {lesson.get('difficulty', 'beginner')}\n"
        f"Duration: {lesson.get('duration_minutes', 30)} minutes\n\n"
        f"Learning Objectives:\n"
        + "\n".join(f"- {obj}" for obj in lesson.get("learning_objectives", []))
        + f"\n\nKey Concepts: {', '.join(lesson.get('key_concepts', []))}\n"
        f"Practical Application: {lesson.get('practical_application', '')}\n\n"
        f"Write the complete lesson content. Make it thorough but accessible "
        f"for a working professional learning electronics."
    )

    content = call_claude(prompt, system=LESSON_SYSTEM)

    # Append the recommended resources section
    if resources_text:
        content += "\n\n## Recommended Resources\n\n" + resources_text

    return content


def _generate_quiz(lesson: dict, subject: str) -> list[dict]:
    """Generate quiz questions for a lesson."""
    prompt = (
        f"Subject: {subject}\n"
        f"Lesson: {lesson['title']}\n"
        f"Key Concepts: {', '.join(lesson.get('key_concepts', []))}\n"
        f"Learning Objectives:\n"
        + "\n".join(f"- {obj}" for obj in lesson.get("learning_objectives", []))
        + f"\n\nCreate 10 quiz questions that test understanding of these concepts, ranging from recall to application."
    )

    response = call_claude(prompt, system=QUIZ_SYSTEM)

    try:
        questions = json.loads(response)
        if isinstance(questions, list):
            return questions
    except json.JSONDecodeError:
        pass

    return []


def run(subject_key: str, outline: dict | None = None) -> dict:
    """
    Run the Content Generator Agent.

    Args:
        subject_key: The subject identifier
        outline: The course outline from the Course Builder Agent

    Returns:
        Dict with metadata about generated content
    """
    console.print(
        f"\n[bold blue]✍️  Content Generator Agent[/bold blue] — {subject_key}"
    )

    # Load outline from disk if not provided
    if outline is None:
        outline_path = COURSES_DIR / subject_key / "outline.json"
        if outline_path.exists():
            outline = load_json(outline_path)
        else:
            raise FileNotFoundError(f"No outline found at {outline_path}")

    subject_name = outline.get("subject", subject_key.replace("_", " ").title())
    lessons_dir = COURSES_DIR / subject_key / "lessons"
    generated_lessons = []

    total_lessons = sum(
        len(m.get("lessons", [])) for m in outline.get("modules", [])
    )
    lesson_counter = 0

    for module in outline.get("modules", []):
        module_title = module.get("title", "Module")
        console.print(f"\n  📦 {module_title}")

        for lesson in module.get("lessons", []):
            lesson_counter += 1
            lesson_id = lesson.get("id", f"les_{lesson_counter:02d}")
            console.print(
                f"    [{lesson_counter}/{total_lessons}] "
                f"Generating: {lesson['title']}"
            )

            # Generate lesson content
            content = _generate_lesson_content(lesson, module_title, subject_name)

            # Generate quiz separately for structured data
            quiz = _generate_quiz(lesson, subject_name)

            # Save lesson Markdown
            filename = f"{lesson_counter:02d}_{lesson_id}.md"
            lesson_path = lessons_dir / filename
            save_markdown(content, lesson_path)

            # Save quiz as JSON alongside the lesson
            if quiz:
                quiz_path = lessons_dir / f"{lesson_counter:02d}_{lesson_id}_quiz.json"
                save_json(quiz, quiz_path)

            generated_lessons.append(
                {
                    "lesson_id": lesson_id,
                    "title": lesson["title"],
                    "module": module_title,
                    "file": filename,
                    "quiz_count": len(quiz),
                }
            )

    # Save generation metadata
    metadata = {
        "subject": subject_name,
        "subject_key": subject_key,
        "total_lessons": len(generated_lessons),
        "lessons": generated_lessons,
    }
    save_json(metadata, COURSES_DIR / subject_key / "metadata.json")

    console.print(
        f"\n  [green]✓ Content generation complete:[/green] "
        f"{len(generated_lessons)} lessons written"
    )
    return metadata
