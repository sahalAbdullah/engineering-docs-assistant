"""Evaluate retrieval and answers on the questions in questions.json.

Usage: python -m eval.evaluate [--retrieval-only]
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

from src.config import LLM_MODEL, RagError
from src.rag import answer, retrieve

EVAL_DIR = Path(__file__).parent
QUESTIONS_FILE = EVAL_DIR / "questions.json"
RESULTS_JSON = EVAL_DIR / "results.json"
RESULTS_MD = EVAL_DIR / "results.md"

FIELDS = {
    "question",
    "expected_source",
    "expected_page",
    "expected_keywords",
    "answerable",
}


def load_questions() -> list[dict]:
    """Load the questions and check that every entry is complete."""
    try:
        questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RagError(f"Could not read {QUESTIONS_FILE}: {exc}") from exc
    if not questions:
        raise RagError(f"{QUESTIONS_FILE} is empty.")
    for number, q in enumerate(questions, start=1):
        if missing := FIELDS - q.keys():
            raise RagError(f"Question {number} is missing: {', '.join(sorted(missing))}")
        if q["answerable"] and not q["expected_keywords"]:
            raise RagError(f"Question {number} is answerable but has no keywords.")
    return questions


def contains_keyword(text: str, keyword: str) -> bool:
    """Check for a keyword, ignoring case and spaces ("10 ms" matches "10ms")."""
    text, keyword = (re.sub(r"\s+", "", s).lower() for s in (text, keyword))
    pattern = re.escape(keyword)
    # Numbers must match whole: "21" should not match "210".
    if keyword[0].isdigit():
        pattern = r"(?<!\d)" + pattern
    if keyword[-1].isdigit():
        pattern += r"(?!\d)"
    return re.search(pattern, text) is not None


def is_correct(q: dict, text: str) -> bool:
    """Score an answer: all keywords present, or "I don't know" if unanswerable."""
    if not q["answerable"]:
        return "i don't know" in text.lower().replace("’", "'")
    # Remove citations, so that a page number cannot count as a keyword.
    text = re.sub(r"\[[^\]]*\.pdf[^\]]*\]", " ", text, flags=re.IGNORECASE)
    return all(contains_keyword(text, keyword) for keyword in q["expected_keywords"])


def run_question(q: dict, k: int, retrieval_only: bool) -> dict:
    """Run one question. Values that do not apply are None."""
    start = time.perf_counter()
    chunks = retrieve(q["question"], k)
    result = {
        **q,
        "retrieved": [{"source": c.source, "page": c.page} for c in chunks],
        "hit": None,
        "source_hit": None,
        "rank": None,
        "answer": None,
        "answer_correct": None,
        "error": None,
        "retrieval_seconds": time.perf_counter() - start,
        "answer_seconds": None,
    }

    if q["answerable"]:
        expected = (q["expected_source"], q["expected_page"])
        ranks = [i for i, c in enumerate(chunks, 1) if (c.source, c.page) == expected]
        result["rank"] = ranks[0] if ranks else None
        result["hit"] = bool(ranks)
        result["source_hit"] = any(c.source == q["expected_source"] for c in chunks)

    if not retrieval_only:
        start = time.perf_counter()
        try:
            text = answer(q["question"], k).text
        except RagError as exc:
            result["error"] = str(exc)
        else:
            result["answer_seconds"] = time.perf_counter() - start
            result["answer"] = text
            result["answer_correct"] = is_correct(q, text)
    return result


def mean(values: list) -> float | None:
    """Average of the values that are not None, or None if there are none."""
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def summarize(results: list[dict]) -> dict:
    """Compute the overall metrics. Failed LLM calls are left out of accuracy."""
    answerable = [r for r in results if r["answerable"]]
    unanswerable = [r for r in results if not r["answerable"]]
    return {
        "hit_rate": mean([r["hit"] for r in answerable]),
        "source_hit_rate": mean([r["source_hit"] for r in answerable]),
        "mrr": mean([1 / r["rank"] if r["rank"] else 0 for r in answerable]),
        "answer_accuracy": mean([r["answer_correct"] for r in answerable]),
        "dont_know_accuracy": mean([r["answer_correct"] for r in unanswerable]),
        "avg_retrieval_seconds": mean([r["retrieval_seconds"] for r in results]),
        "avg_answer_seconds": mean([r["answer_seconds"] for r in results]),
        "llm_errors": sum(r["error"] is not None for r in results),
    }


def summary_rows(summary: dict, k: int) -> list[tuple[str, str]]:
    """Format the summary as (metric, value) pairs."""

    def show(key: str, spec: str, unit: str = "") -> str:
        return "n/a" if summary[key] is None else f"{summary[key]:{spec}}{unit}"

    return [
        (f"Hit@{k} (file and page)", show("hit_rate", ".0%")),
        (f"Source hit@{k} (file only)", show("source_hit_rate", ".0%")),
        ("MRR", show("mrr", ".2f")),
        ("Answer accuracy", show("answer_accuracy", ".0%")),
        ('"I don\'t know" accuracy', show("dont_know_accuracy", ".0%")),
        ("Average retrieval latency", show("avg_retrieval_seconds", ".3f", " s")),
        ("Average answer latency", show("avg_answer_seconds", ".2f", " s")),
        ("Failed LLM calls", str(summary["llm_errors"])),
    ]


def yes_no(value: bool | None) -> str:
    return "-" if value is None else "yes" if value else "no"


def question_row(r: dict) -> tuple[str, str, str, str]:
    """Format one result as (question, hit, rank, answer correct)."""
    correct = "error" if r["error"] else yes_no(r["answer_correct"])
    return r["question"], yes_no(r["hit"]), str(r["rank"] or "-"), correct


def save_results(results: list[dict], summary: dict, config: dict) -> None:
    """Write results.json and results.md."""
    data = {"config": config, "summary": summary, "results": results}
    RESULTS_JSON.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    model = config["model"] or "none (retrieval only)"
    lines = [
        "# Evaluation results",
        "",
        f"{config['date']}, {len(results)} questions, k = {config['k']}, LLM: {model}",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        *(f"| {name} | {value} |" for name, value in summary_rows(summary, config["k"])),
        "",
        "| Question | Hit | Rank | Answer correct |",
        "| --- | --- | --- | --- |",
        *(f"| {' | '.join(question_row(r))} |" for r in results),
    ]
    RESULTS_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def evaluate(k: int, retrieval_only: bool, sleep: float) -> None:
    """Run all questions, then print and save the results."""
    questions = load_questions()
    retrieve("warm-up", k)  # keep model loading out of the latency figures

    print(f"\n{'Question':<60} {'Hit':<4} {'Rank':<5} Answer correct")
    print("-" * 86)
    results: list[dict] = []
    for q in questions:
        if results and not retrieval_only:
            time.sleep(sleep)  # respect free-tier rate limits
        result = run_question(q, k, retrieval_only)
        results.append(result)
        question, hit, rank, correct = question_row(result)
        print(f"{question[:60]:<60} {hit:<4} {rank:<5} {correct}", flush=True)
        if result["error"]:
            print(f"  {result['error']}", file=sys.stderr)
    print("-" * 86)

    summary = summarize(results)
    for name, value in summary_rows(summary, k):
        print(f"{name:<28} {value}")

    config = {
        "date": time.strftime("%Y-%m-%d"),
        "k": k,
        "model": None if retrieval_only else LLM_MODEL,
    }
    save_results(results, summary, config)
    print(f"\nSaved to {RESULTS_JSON} and {RESULTS_MD}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate retrieval and answers.")
    parser.add_argument("-k", type=int, default=4, help="chunks to retrieve (default 4)")
    parser.add_argument(
        "--retrieval-only", action="store_true", help="skip the LLM calls"
    )
    parser.add_argument(
        "--sleep", type=float, default=3, help="seconds between LLM calls (default 3)"
    )
    args = parser.parse_args()
    try:
        evaluate(args.k, args.retrieval_only, args.sleep)
    except RagError as exc:
        sys.exit(f"Error: {exc}")
