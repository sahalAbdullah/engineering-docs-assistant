"""Settings and helpers shared by ingestion and retrieval."""

import os
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

from dotenv import load_dotenv

if TYPE_CHECKING:
    from chromadb.api import ClientAPI
    from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CHROMA_DIR = ROOT / "chroma_db"

COLLECTION_NAME = "engineering_docs"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

load_dotenv(ROOT / ".env")

LLM_BASE_URL = os.getenv("LLM_BASE_URL") or "https://api.groq.com/openai/v1"
LLM_API_KEY = os.getenv("LLM_API_KEY") or ""
LLM_MODEL = os.getenv("LLM_MODEL") or "llama-3.3-70b-versatile"


class RagError(Exception):
    """A problem the user can fix, with a message meant to be shown to them."""


@lru_cache(maxsize=1)
def get_embedder() -> "SentenceTransformer":
    """Load the embedding model once (downloaded on first use)."""
    # Imported here because it is slow, and errors should be reported before it.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def get_chroma_client() -> "ClientAPI":
    """Open the on-disk vector database."""
    import chromadb
    from chromadb.config import Settings

    return chromadb.PersistentClient(
        path=str(CHROMA_DIR), settings=Settings(anonymized_telemetry=False)
    )
