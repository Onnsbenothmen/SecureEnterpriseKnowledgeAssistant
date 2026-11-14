# Secure Enterprise Knowledge Assistant

RAG assistant for a fictional company where answers are **filtered by the
employee's role before any document reaches the LLM**. Built with LangChain,
LangGraph, a FastMCP server, ChromaDB, SQLite-based RBAC and a Streamlit UI.

> University final project -- AI Engineering. Documents and users are synthetic.

## Highlights

- **RBAC enforced inside the vector search** (Chroma metadata filters), never in
  the prompt.
- **MCP server** exposing exactly `search_documents`, `get_user_permissions`
  and `get_document_metadata`.
- **LangGraph agent** with permission resolution, query rewriting, retrieval,
  reranking, refusal handling and citations.
- **Benchmarks** for retrieval (Recall@k, MRR, nDCG@k), generation and security
  (leakage must be 0%).
- **Mock mode**: tests and demos run without downloading any model.

## Quick start

```bash
# Linux / macOS
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m src.data_gen.generate_data
python -m src.ingestion.pipeline
pytest
streamlit run src/ui/app.py
```

```powershell
# Windows PowerShell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m src.data_gen.generate_data
python -m src.ingestion.pipeline
pytest
streamlit run src/ui/app.py
```

Optional real embeddings and reranker: `pip install -r requirements-ml.txt`, then
set `EMBEDDING_BACKEND=sentence-transformers` and
`RERANKER_BACKEND=cross-encoder`. The default hash embeddings and mock reranker
never download a model.

Run the offline benchmark with `python -m src.evaluation.run_eval` (or the
scripts in `scripts/`); results are written to `results/`.

## Documentation

| File | Content |
|------|---------|
| `docs/ARCHITECTURE.md` | Components and data flow |
| `docs/DECISIONS.md` | Ambiguities and technical choices |
| `docs/EVALUATION.md` | Benchmark protocol and results |
| `docs/REPORT.md` | Technical report draft (French) |
| `docs/DEMO_SCRIPT.md` | Five-minute demo scenario |

## Repository layout

```
src/config.py            typed settings from .env
src/data_gen/            synthetic documents, users, roles, eval datasets
src/ingestion/           load -> chunk -> embed -> Chroma
src/permissions/         RBAC policy + SQLite user store
src/mcp_server/          FastMCP server (3 tools)
src/agent/               LangGraph agent, prompts, guardrails, LLM clients
src/reranker/            baseline + fine-tuned cross-encoder
src/evaluation/          retrieval / generation / security benchmarks
src/ui/                  Streamlit application
tests/                   pytest suite (permissions, MCP, leakage, ...)
```

Architecture diagrams, the technical report and the demo scenario are in
`docs/ARCHITECTURE.md`, `docs/REPORT.md` and `docs/DEMO_SCRIPT.md`.
