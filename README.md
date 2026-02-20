# CareersNG AI Chat

RAG-powered chat assistant that turns 20 years of CareersNG.com forum content into an instantly queryable knowledge base for careers, jobs, and professional advice in Nigeria.

---

## Overview

CareersNG.com is a Nigerian careers and jobs forum with ~20 years of community content: job listings, career advice, salary discussions, and professional networking. This project:

- **Crawls** publicly accessible forum pages (Scrapy + Playwright)
- **Processes** raw HTML into clean text, chunks it, and embeds it
- **Indexes** chunks in a vector database (ChromaDB)
- **Serves** a chat API and Streamlit UI that answer questions using retrieved forum content and an LLM (OpenAI, Anthropic, or Ollama)

Answers are grounded in forum content, with source links. Guardrails keep use on-topic and limit message length to control cost.

---

## Target Audience

- **Developers** integrating career Q&A into apps or workflows
- **Researchers** studying Nigerian job markets or forum discourse
- **End users** (via the Streamlit UI) seeking career and job advice from historical forum wisdom
- **DevOps** deploying the stack with Docker

---

## Prerequisites

- **Python** 3.11+
- **API keys**: At least one of:
  - OpenAI API key (for `LLM_PROVIDER=openai`)
  - Anthropic API key (for `LLM_PROVIDER=anthropic`)
- **Optional**: OpenAI key for embeddings (`EMBEDDING_PROVIDER=openai`); otherwise local sentence-transformers are used
- **Hardware**: ~4GB RAM for local embeddings; more for large crawls
- **OS**: Windows, macOS, or Linux

---

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/careersng-ai.git
   cd careersng-ai
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   python -m playwright install chromium
   ```

4. **Environment setup** (see [Environment Setup](#environment-setup))
   ```bash
   cp .env.example .env
   # Edit .env: set LLM_PROVIDER and the matching API key(s)
   ```

5. **Optional: build the index** (if you have no `data/` yet)
   ```bash
   python -m scrapy crawl careersng -s CLOSESPIDER_PAGECOUNT=50
   python pipeline/run_pipeline.py
   ```

---

## Environment Setup

Create `.env` from `.env.example`. Required and common variables:

| Variable | Description | Example |
|----------|-------------|---------|
| `LLM_PROVIDER` | `openai`, `anthropic`, or `ollama` | `openai` |
| `OPENAI_API_KEY` | Required if `LLM_PROVIDER=openai` | `sk-proj-...` |
| `ANTHROPIC_API_KEY` | Required if `LLM_PROVIDER=anthropic` | `sk-ant-...` |
| `EMBEDDING_PROVIDER` | `local` (sentence-transformers) or `openai` | `local` |
| `CHUNK_SIZE` | Chunk size in tokens | `600` |
| `TOP_K` | Number of chunks retrieved per query | `6` |
| `MAX_CONTEXT_TOKENS` | Max context sent to LLM | `4000` |

- Do **not** put comments on the same line as a key (e.g. `OPENAI_API_KEY=sk-... # comment`); the value may include the comment and break auth.
- For local development, `API_URL` in the frontend defaults to `http://localhost:8000/api`.

---

## Usage

### Start the API and frontend

```bash
# Terminal 1 – API
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000

# Terminal 2 – Streamlit UI
python -m streamlit run frontend/app.py --server.port 8501
```

- **API**: http://localhost:8000  
- **API docs**: http://localhost:8000/docs  
- **Chat UI**: http://localhost:8501  

### Example: Python RAG chain

```python
from rag.chain import create_chain

chain = create_chain()
result = chain.ask("What skills do I need for a banking job in Nigeria?")
print(result["answer"])
print(result["sources"])
```

### Example: REST API

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What career advice is available for fresh graduates?"}'
```

### Docker

```bash
docker-compose up --build
```

- API: http://localhost:8000  
- Frontend: http://localhost:8501  

---

## Data Requirements

- **Crawler output**: JSON Lines at `data/raw/careersng_raw.jsonl` (one JSON object per line: `url`, `title`, `content`, etc.).
- **Processed**: `data/processed/careersng_clean.jsonl` (cleaned text + metadata).
- **Chunks**: `data/chunks/careersng_chunks.jsonl` (chunk text + metadata).
- **Vector DB**: ChromaDB under `data/chroma_db/` (created by the pipeline).

To rebuild from scratch:

```bash
python -m scrapy crawl careersng
python pipeline/run_pipeline.py --reset
```

---

## Testing

**RAG chain (no API):**
```bash
python test_complete_system.py
```

**API health:**
```bash
curl http://localhost:8000/api/health
```

**Chat (after API is running):**
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What job search tips are in the forum?"}'
```

---

## Configuration

| Area | Where | Notes |
|------|--------|--------|
| LLM / embeddings | `.env` | `LLM_PROVIDER`, `EMBEDDING_PROVIDER`, API keys |
| Chunking | `.env` | `CHUNK_SIZE`, `CHUNK_OVERLAP` |
| Retrieval | `.env` | `TOP_K`, `MAX_CONTEXT_TOKENS` |
| API | `.env` | `API_HOST`, `API_PORT`, `RATE_LIMIT_PER_MINUTE` |
| Paths | `.env` | `CHROMA_DB_PATH`, `RAW_DATA_PATH`, etc. |
| Crawler | `crawler/settings.py` | `DOWNLOAD_DELAY`, `CONCURRENT_REQUESTS`, etc. |
| Guardrails | `api/guardrails.py` | Greetings list, `MIN_QUESTION_LENGTH`, `MAX_MESSAGE_LENGTH` |

---

## Methodology

- **Crawling**: Scrapy with Playwright for JavaScript-rendered phpBB pages; same-domain only; respects robots.txt and rate limits.
- **Cleaning**: BeautifulSoup to strip HTML and remove boilerplate; whitespace normalization; drop documents with very short content.
- **Chunking**: Recursive character text splitting (e.g. 600 tokens, 100 overlap) with separators `\n\n`, `\n`, `. `, space.
- **Embeddings**: Default `sentence-transformers/all-MiniLM-L6-v2` (local); optional OpenAI embeddings.
- **Retrieval**: ChromaDB similarity search with optional metadata filters (e.g. category).
- **Generation**: User query + retrieved chunks as context; system prompt restricts answers to career/job/professional advice and refuses off-topic; single LLM call (OpenAI, Anthropic, or Ollama).
- **Guardrails**: Pre-LLM checks for greetings, very short input, obvious off-topic phrases, and message length cap (e.g. 600 chars) to avoid abuse and control cost.

---

## Performance

- **Query latency**: Typically a few seconds (embedding + retrieval + LLM). Streaming reduces perceived latency.
- **Indexing**: Depends on corpus size; embedding is the bottleneck (batch size 64 by default).
- **Scalability**: Single-process API and in-memory session store; for production, consider a shared session store and horizontal scaling.

**Trade-offs**: Guardrails and strict prompts reduce off-topic use and token usage but may reject some valid edge-case questions; adjust `api/guardrails.py` and the generator system prompt if needed.

---

## License

MIT License. See [LICENSE](LICENSE) if present.

---

## Contributing

1. Fork the repository.
2. Create a branch, make changes, and add tests where relevant.
3. Open a pull request with a short description of the change.

---

## Changelog

### 1.0.0
- Full pipeline: Scrapy + Playwright crawler, clean/chunk/embed/index, ChromaDB.
- RAG engine: retriever, multi-LLM generator, chain with streaming.
- FastAPI: `/chat`, `/chat/stream`, `/health`, `/categories`.
- Streamlit chat UI with category filter and sources.
- Guardrails: input checks and prompt scope to limit off-topic use and credits.
- Docker and docker-compose for API and frontend.

---

## Citation

If you use this project in academic work, you can cite it as:

```bibtex
@software{careersng_ai_chat,
  title = {CareersNG AI Chat},
  year = {2025},
  url = {https://github.com/YOUR_USERNAME/careersng-ai},
  note = {RAG-powered chat over CareersNG forum content}
}
```

---

## Contact

- **Repository**: [GitHub](https://github.com/YOUR_USERNAME/careersng-ai)
- **Issues**: Open an issue in the repo for bugs or feature requests.

---

## Project structure (reference)

```
careersng-ai/
├── crawler/           # Scrapy spider, settings, pipelines, middlewares
├── pipeline/          # cleaner, chunker, embedder, indexer, run_pipeline
├── rag/               # retriever, generator, chain
├── api/               # FastAPI app, routes, models, guardrails
├── frontend/          # Streamlit app
├── data/              # raw, processed, chunks, chroma_db (gitignored)
├── scripts/           # start_api.sh, start_frontend.sh
├── .env.example
├── requirements.txt
├── Dockerfile
├── Dockerfile.streamlit
└── docker-compose.yml
```
