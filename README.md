# Engineering Docs Assistant

Engineers lose time searching manuals, datasheets and specifications for a single value or procedure. This tool answers questions over a folder of technical PDFs and cites the file and page behind each answer, so it can be checked against the original. It is a small retrieval-augmented generation (RAG) pipeline with a command line, a chat UI and a retrieval evaluation.

## Architecture

```mermaid
flowchart LR
    A[PDFs] --> B[Chunking]
    B --> C[Embeddings]
    C --> D[(ChromaDB)]
    Q[Question] --> E[Retrieval]
    D --> E
    E --> F[LLM]
    F --> G[Cited answer]
```

| File | Role |
| --- | --- |
| `src/ingest.py` | Reads, chunks, embeds and stores the PDFs |
| `src/rag.py` | Retrieves chunks and asks the LLM |
| `src/cli.py` | Command line |
| `src/config.py` | Settings, embedding model and database client |
| `app.py` | Streamlit chat UI |
| `eval/evaluate.py` | Retrieval evaluation |

## Setup

Requires Python 3.10 or later and an API key for an OpenAI-compatible LLM provider. The default is [Groq](https://console.groq.com/keys).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # then set LLM_API_KEY in .env
```

## Usage

Run all commands from the project root.

**Ingest documents.** Put PDFs in `data/`, then build the index. Run this again whenever the PDFs change, and restart the UI if it is open.

```bash
python -m src.ingest
```

**Ask from the command line.**

```bash
python -m src.cli "What is the maximum operating temperature?"
```

**Start the chat UI.**

```bash
streamlit run app.py
```

**Evaluate retrieval.** Fill in `eval/questions.json` with questions about your own documents, then run:

```bash
python -m eval.evaluate
```

A question counts as a hit if the expected file and page are among the top-k chunks. Page numbers count from the first page of the PDF, so they can differ from the printed ones.

## Design choices

- **Local embeddings.** `all-MiniLM-L6-v2` runs on a CPU at no cost, and documents are indexed without leaving the machine. Only the question and the retrieved chunks are sent to the LLM provider.
- **Swappable LLM.** Any OpenAI-compatible endpoint works by changing three environment variables. With a local server such as Ollama, nothing leaves the machine.
- **Answers only from context.** The prompt tells the model to use only the retrieved text, cite it, and say "I don't know" otherwise. This reduces made-up answers but does not rule them out, so the UI shows the retrieved text for checking.
- **Page-level chunks.** Each page is split separately, so every chunk has exactly one page to cite. The cost is that passages running across pages are split.
- **Retrieval evaluation.** If the right page is not retrieved, the LLM cannot answer correctly. Measuring retrieval alone is fast, free and repeatable.

## Next steps

- **Reranking:** rescore the retrieved chunks with a cross-encoder.
- **Hybrid search:** add keyword search for exact terms such as part numbers and error codes.
- **Larger evaluation set:** cover more documents, and score answers as well as retrieval.
