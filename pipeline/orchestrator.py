"""
Orchestrator — Chains all 6 agents to build a complete course for a subject.

Usage:
    python -m pipeline.orchestrator basic_circuits
    python -m pipeline.orchestrator --all
"""

import argparse
import sys
import time

from rich.console import Console
from rich.panel import Panel

from pipeline.agents import (
    content_generator,
    course_builder,
    curator,
    researcher,
    reviewer,
    taxonomy,
)
from pipeline.config import SUBJECTS

console = Console()


def build_course(subject_key: str) -> dict:
    """
    Run the full agent pipeline for a single subject.

    Pipeline:
        Researcher → Curator → Taxonomy → Course Builder → Content Generator → Reviewer

    Args:
        subject_key: Key from config.SUBJECTS (e.g., "basic_circuits")

    Returns:
        Dict with pipeline results summary
    """
    if subject_key not in SUBJECTS:
        available = ", ".join(SUBJECTS.keys())
        raise ValueError(
            f"Unknown subject '{subject_key}'. Available: {available}"
        )

    subject_config = SUBJECTS[subject_key]
    subject_name = subject_config["name"]
    start_time = time.time()

    console.print(
        Panel(
            f"[bold]Building course: {subject_name}[/bold]\n"
            f"Topics: {len(subject_config['topics'])}\n"
            f"Difficulty: {subject_config['difficulty']}",
            title="⚡ ElectroLearn Pipeline",
            border_style="blue",
        )
    )

    # ── Step 1: Research ───────────────────────────────────────────────────
    console.print("\n[bold]━━━ Step 1/6: Research ━━━[/bold]")
    raw_resources = researcher.run(subject_key, subject_config)

    # ── Step 2: Curate ─────────────────────────────────────────────────────
    console.print("\n[bold]━━━ Step 2/6: Curate ━━━[/bold]")
    curated_resources = curator.run(subject_key, raw_resources)

    # ── Step 3: Taxonomy ───────────────────────────────────────────────────
    console.print("\n[bold]━━━ Step 3/6: Build Taxonomy ━━━[/bold]")
    taxonomy_graph = taxonomy.run(subject_key, subject_config, curated_resources)

    # ── Step 4: Course Outline ─────────────────────────────────────────────
    console.print("\n[bold]━━━ Step 4/6: Build Course Outline ━━━[/bold]")
    outline = course_builder.run(
        subject_key, subject_config, taxonomy_graph, curated_resources
    )

    # ── Step 5: Generate Content ───────────────────────────────────────────
    console.print("\n[bold]━━━ Step 5/6: Generate Content ━━━[/bold]")
    content_meta = content_generator.run(subject_key, outline)

    # ── Step 6: Review ─────────────────────────────────────────────────────
    console.print("\n[bold]━━━ Step 6/6: Review & QA ━━━[/bold]")
    review_report = reviewer.run(subject_key)

    # ── Summary ────────────────────────────────────────────────────────────
    elapsed = time.time() - start_time
    minutes = int(elapsed // 60)
    seconds = int(elapsed % 60)

    summary = {
        "subject": subject_name,
        "subject_key": subject_key,
        "total_resources": sum(len(v) for v in raw_resources.values()),
        "curated_resources": sum(len(v) for v in curated_resources.values()),
        "modules": len(outline.get("modules", [])),
        "lessons": content_meta.get("total_lessons", 0),
        "review_passed": review_report.get("passed", 0),
        "review_revised": review_report.get("revised", 0),
        "elapsed_time": f"{minutes}m {seconds}s",
    }

    console.print(
        Panel(
            f"[bold green]Pipeline Complete![/bold green]\n\n"
            f"Subject: {summary['subject']}\n"
            f"Resources: {summary['total_resources']} found → "
            f"{summary['curated_resources']} curated\n"
            f"Course: {summary['modules']} modules, {summary['lessons']} lessons\n"
            f"Review: {summary['review_passed']}/{summary['lessons']} passed, "
            f"{summary['review_revised']} revised\n"
            f"Time: {summary['elapsed_time']}",
            title="✅ Build Summary",
            border_style="green",
        )
    )

    return summary


def main():
    parser = argparse.ArgumentParser(
        description="ElectroLearn — Build electronics courses with AI agents"
    )
    parser.add_argument(
        "subject",
        nargs="?",
        help=f"Subject to build. Options: {', '.join(SUBJECTS.keys())}",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Build courses for all subjects",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available subjects",
    )

    args = parser.parse_args()

    if args.list:
        console.print("\n[bold]Available subjects:[/bold]")
        for key, config in SUBJECTS.items():
            console.print(
                f"  {key:20s} — {config['name']} "
                f"({len(config['topics'])} topics, {config['difficulty']})"
            )
        return

    if args.all:
        for subject_key in SUBJECTS:
            build_course(subject_key)
        return

    if not args.subject:
        parser.print_help()
        sys.exit(1)

    build_course(args.subject)


if __name__ == "__main__":
    main()
