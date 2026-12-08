"""Build the vector index from the PDFs in data/.

Usage: python -m src.ingest
"""

import sys
from pathlib import Path

from pypdf import PdfReader

from src.config import (
    COLLECTION_NAME,
    DATA_DIR,
    RagError,
    get_chroma_client,
    get_embedder,
)

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
BATCH_SIZE = 1000


def split_text(
    text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[str]:
    """Split text into overlapping chunks of up to `size` characters, between words."""
    # Dropping invalid characters: some PDFs yield ones the tokenizer rejects.
    text = " ".join(text.encode("utf-8", "ignore").decode("utf-8").split())
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            space = text.rfind(" ", start + size // 2, end)
            if space != -1:
                end = space
        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        # Step back by the overlap, then forward to the start of a word.
        start = end - overlap
        space = text.find(" ", start, end)
        if space != -1:
            start = space + 1
    return chunks


def load_pdf(path: Path) -> list[dict]:
    """Return the chunks of one PDF. Pages are chunked separately to keep page numbers."""
    chunks: list[dict] = []
    for page_number, page in enumerate(PdfReader(path).pages, start=1):
        for text in split_text(page.extract_text() or ""):
            chunks.append({"text": text, "source": path.name, "page": page_number})
    return chunks


def load_all_pdfs() -> list[dict]:
    """Load every PDF in data/, skipping unreadable ones with a warning."""
    pdfs = sorted(p for p in DATA_DIR.glob("*") if p.suffix.lower() == ".pdf")
    if not pdfs:
        raise RagError(f"No PDFs found in {DATA_DIR}. Add at least one and try again.")

    chunks: list[dict] = []
    for pdf in pdfs:
        try:
            pdf_chunks = load_pdf(pdf)
        except Exception as exc:  # one broken PDF should not stop the others
            print(f"  Skipped {pdf.name}: could not read it ({exc})", file=sys.stderr)
            continue
        if not pdf_chunks:
            print(f"  Skipped {pdf.name}: no text found (scanned PDF?)", file=sys.stderr)
            continue
        print(f"  {pdf.name}: {len(pdf_chunks)} chunks")
        chunks.extend(pdf_chunks)

    if not chunks:
        raise RagError("No text could be extracted from the PDFs in data/.")
    return chunks


def ingest() -> int:
    """Rebuild the index from scratch and return the number of chunks stored."""
    print(f"Reading PDFs from {DATA_DIR}")
    chunks = load_all_pdfs()

    print(f"Embedding {len(chunks)} chunks")
    embeddings = get_embedder().encode(
        [c["text"] for c in chunks], show_progress_bar=True
    )

    # Rebuilding means PDFs removed from data/ also leave the index.
    client = get_chroma_client()
    if any(c.name == COLLECTION_NAME for c in client.list_collections()):
        client.delete_collection(COLLECTION_NAME)
    collection = client.create_collection(
        COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
    )

    for i in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[i : i + BATCH_SIZE]
        collection.add(
            ids=[str(i + n) for n in range(len(batch))],
            documents=[c["text"] for c in batch],
            embeddings=embeddings[i : i + BATCH_SIZE],
            metadatas=[{"source": c["source"], "page": c["page"]} for c in batch],
        )
    return len(chunks)


if __name__ == "__main__":
    try:
        total = ingest()
    except RagError as exc:
        sys.exit(f"Error: {exc}")
    print(f"Done: {total} chunks indexed.")
