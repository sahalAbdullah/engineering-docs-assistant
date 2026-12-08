"""Measure retrieval hit rate and latency. The LLM is not called.

Usage: python -m eval.evaluate
"""

import argparse
import json
import sys
import time
from pathlib import Path

from src.config import RagError
from src.rag import retrieve

QUESTIONS_FILE = Path(__file__).parent / "questions.json"
PLACEHOLDER = "REPLACE_ME.pdf"


def load_questions() -> list[dict]:
    """Load the questions, skipping template entries that are not filled in."""
    try:
        entries = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
        questions = [
            {
                "question": e["question"],
                "source": e["expected_source"],
                "page": int(e["expected_page"]),
            }
            for e in entries
            if e["expected_source"] != PLACEHOLDER
        ]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RagError(f"Could not read {QUESTIONS_FILE}: {exc!r}") from exc

    if not questions:
        raise RagError(f"Replace the {PLACEHOLDER} entries in {QUESTIONS_FILE} first.")
    if len(questions) < len(entries):
        print(f"Skipping {len(entries) - len(questions)} entries not filled in.")
    return questions


def evaluate(k: int) -> None:
    """Run retrieval for every question and print the results."""
    questions = load_questions()
    retrieve("warm-up", k)  # keep model loading out of the latency figures

    hits = 0
    latencies: list[float] = []
    print(f"\n{'Question':<45} {'Expected':<32} {'Hit':<4} {'ms':>6}")
    print("-" * 90)
    for q in questions:
        start = time.perf_counter()
        chunks = retrieve(q["question"], k)
        latencies.append((time.perf_counter() - start) * 1000)

        hit = any(c.source == q["source"] and c.page == q["page"] for c in chunks)
        hits += hit
        expected = f"{q['source'][:23]}, p.{q['page']}"
        print(
            f"{q['question'][:45]:<45} {expected:<32} "
            f"{'yes' if hit else 'no':<4} {latencies[-1]:>6.0f}"
        )

    total = len(questions)
    print("-" * 90)
    print(f"Hit rate @ {k}: {hits}/{total} ({hits / total:.0%})")
    print(f"Average retrieval latency: {sum(latencies) / total:.0f} ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate retrieval.")
    parser.add_argument("-k", type=int, default=4, help="chunks to retrieve (default 4)")
    try:
        evaluate(parser.parse_args().k)
    except RagError as exc:
        sys.exit(f"Error: {exc}")
