"""
Shared utilities for the ElectroLearn agent pipeline.
"""

import json
import time
from pathlib import Path

from anthropic import Anthropic
from rich.console import Console

from pipeline.config import ANTHROPIC_API_KEY, CLAUDE_MODEL, MAX_TOKENS

console = Console()


def get_claude_client() -> Anthropic:
    """Get an Anthropic client instance."""
    if not ANTHROPIC_API_KEY:
        raise ValueError(
            "ANTHROPIC_API_KEY environment variable is not set. "
            "Set it with: export ANTHROPIC_API_KEY='your-key-here'"
        )
    return Anthropic(api_key=ANTHROPIC_API_KEY)


def call_claude(prompt: str, system: str = "", temperature: float = 0.3) -> str:
    """
    Call Claude API with the given prompt and return the response text.

    Args:
        prompt: The user message to send
        system: Optional system prompt
        temperature: Response randomness (0.0 = deterministic, 1.0 = creative)

    Returns:
        The text response from Claude
    """
    client = get_claude_client()
    kwargs: dict = {
        "model": CLAUDE_MODEL,
        "max_tokens": MAX_TOKENS,
        "temperature": temperature,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system

    response = client.messages.create(**kwargs)
    return response.content[0].text


def save_json(data: dict | list, path: Path) -> None:
    """Save data as a JSON file, creating parent directories if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    console.print(f"  [green]Saved:[/green] {path}")


def load_json(path: Path) -> dict | list:
    """Load data from a JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_markdown(content: str, path: Path) -> None:
    """Save content as a Markdown file, creating parent directories if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    console.print(f"  [green]Saved:[/green] {path}")


def load_markdown(path: Path) -> str:
    """Load content from a Markdown file."""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def retry_with_backoff(
    func: callable,
    max_retries: int = 3,
    base_delay: float = 2.0,
) -> any:
    """
    Retry a function with exponential backoff.

    Args:
        func: The function to call (no arguments)
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay in seconds (doubles each retry)

    Returns:
        The return value of the function

    Raises:
        The last exception if all retries fail
    """
    last_exception = None
    for attempt in range(max_retries + 1):
        try:
            return func()
        except Exception as e:
            last_exception = e
            if attempt < max_retries:
                delay = base_delay * (2 ** attempt)
                console.print(
                    f"  [yellow]Retry {attempt + 1}/{max_retries} "
                    f"after {delay}s: {e}[/yellow]"
                )
                time.sleep(delay)
    raise last_exception
