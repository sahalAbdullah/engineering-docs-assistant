"""Ask a question from the command line.

Usage: python -m src.cli "What is the maximum operating temperature?"
"""

import argparse
import sys

from src.config import RagError
from src.rag import answer


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask a question about your PDFs.")
    parser.add_argument("question")
    parser.add_argument("-k", type=int, default=4, help="chunks to retrieve (default 4)")
    args = parser.parse_args()

    try:
        result = answer(args.question, k=args.k)
    except RagError as exc:
        sys.exit(f"Error: {exc}")

    print(f"\n{result.text}\n\nRetrieved sources:")
    for chunk in result.chunks:
        print(f"  - {chunk.source}, page {chunk.page} (distance {chunk.distance:.2f})")


if __name__ == "__main__":
    main()
