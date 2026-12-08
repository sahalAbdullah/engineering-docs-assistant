# Engineering Docs Assistant

Engineers lose time searching manuals, datasheets and specifications for a single value or procedure. This tool answers questions over a folder of technical PDFs and cites the file and page behind each answer, so it can be checked against the original. It is a small retrieval-augmented generation (RAG) pipeline with a command line, a chat UI and an evaluation.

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
| `eval/evaluate.py` | Retrieval and answer evaluation |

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

**Run the evaluation.** The questions in `eval/questions.json` are about a specific set of PDFs, so replace them if you use your own documents.

```bash
python -m eval.evaluate --retrieval-only    # no LLM calls
python -m eval.evaluate                     # retrieval and answers
```

Each run overwrites `eval/results.json` (details) and `eval/results.md` (summary).

## How it is evaluated

The test set has 20 questions. 17 can be answered from one known page of the documents. The other 3 are not covered by any document, to test whether the assistant admits it.

**Does it find the right page?** (17 answerable questions)

- **Hit@4:** how often the right page of the right file is among the 4 retrieved chunks.
- **Source hit@4:** the same, but any page of the right file counts. If this is much higher than hit@4, the search finds the right document but the wrong part of it.
- **MRR (mean reciprocal rank):** how high up the right page is. A question scores 1 if it comes first, 1/2 if second, 1/3 if third, and 0 if it is missing. MRR is the average score.

**Does it give the right answer?**

- **Answer accuracy:** how often the answer contains all the expected keywords, such as a number or a term (17 answerable questions).
- **"I don't know" accuracy:** how often the assistant says "I don't know" when it should (3 unanswerable questions).

**How fast is it?** Average latency is reported for retrieval alone and for the whole answer.

Limits: keyword matching is a simple check that can reject a correct answer worded differently, or accept a wrong one that happens to contain the keywords. Some documents overlap, and only the one expected page counts as a hit. With 20 questions, small differences in scores mean little. Page numbers count from the first page of the PDF, so they can differ from the printed ones.

## Design choices

- **Local embeddings.** `all-MiniLM-L6-v2` runs on a CPU at no cost, and documents are indexed without leaving the machine. Only the question and the retrieved chunks are sent to the LLM provider.
- **Swappable LLM.** Any OpenAI-compatible endpoint works by changing three environment variables. With a local server such as Ollama, nothing leaves the machine.
- **Answers only from context.** The prompt tells the model to use only the retrieved text, cite it, and say "I don't know" otherwise. This reduces made-up answers but does not rule them out, so the UI shows the retrieved text for checking.
- **Page-level chunks.** Each page is split separately, so every chunk has exactly one page to cite. The cost is that passages running across pages are split.
- **Retrieval evaluation.** If the right page is not retrieved, the LLM is unlikely to answer correctly. Measuring retrieval separately is fast and free, and shows which part to improve.

## Next steps

- **Reranking:** rescore the retrieved chunks with a cross-encoder.
- **Hybrid search:** add keyword search for exact terms such as part numbers and error codes.
- **Larger evaluation set:** cover more documents, with better answer scoring than keywords.
