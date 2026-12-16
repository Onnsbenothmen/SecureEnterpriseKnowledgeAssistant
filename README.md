# Secure Enterprise Knowledge Assistant

RAG assistant for a fictional company where answers are **filtered by the
employee's role before any document reaches the LLM**. Built with LangChain,
LangGraph, a FastMCP server, ChromaDB, SQLite-based RBAC, a FastAPI backend, a
React web UI and a Streamlit UI.

> University final project -- AI Engineering. Documents and users are synthetic.

## Highlights

- **RBAC enforced inside the vector search** (Chroma metadata filters), never in
  the prompt.
- **MCP server** exposing exactly `search_documents`, `get_user_permissions`
  and `get_document_metadata`.
- **LangGraph agent** with permission resolution, query rewriting, retrieval,
  reranking, refusal handling and citations.
- **Benchmarks** for retrieval (Recall@k, MRR, nDCG@k), generation, security
  (leakage must be 0%) and hash vs semantic embeddings.
- **Audit dashboard** for administrators, backed by an append-only SQLite log.
- **Two-person workstreams**: security/governance and retrieval/quality, with a
  written plan and threat model.
- **Mock mode**: tests and demos run without downloading any model.
- **Web interface**: React + Vite + Tailwind with ten French screens backed by the API.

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

## Web interface (React + FastAPI)

Run the API and the frontend in two separate terminals from the project root:

```powershell
# Terminal 1 - API
.\.venv\Scripts\python.exe -m uvicorn src.api.app:app --reload --port 8001

# Terminal 2 - frontend
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` and sign in with a demo account. All demo accounts
use the password `Demo@2026!` unless `SEKA_DEMO_PASSWORD` is set in `.env`.
The Streamlit interface remains available with `streamlit run src/ui/app.py`.

The frontend calls the API through Vite's same-origin `/api` proxy, which keeps
the session cookie valid. Set `VITE_API_PROXY_TARGET` in `frontend/.env.local` if
the API runs elsewhere, or `VITE_API_URL=/api` to override the browser prefix.
`SEKA_CORS_ORIGINS` is only needed when calling the API directly from another
origin. Main endpoint groups:
`/api/auth`, `/api/dashboard`, `/api/assistant`, `/api/documents`, `/api/users`,
`/api/permissions`, `/api/audit`, `/api/evaluation` and `/api/health`.

Optional real embeddings and reranker: `pip install -r requirements-ml.txt`, then
set `EMBEDDING_BACKEND=sentence-transformers` and
`RERANKER_BACKEND=cross-encoder`. The default hash embeddings and mock reranker
never download a model.

Run the reference evaluation with `python -m src.evaluation.run_eval` (or the
scripts in `scripts/`); results are written to `results/`. Run the embedding
benchmark with:

```powershell
python -m src.evaluation.benchmark_backends --backends hash,sentence-transformers
```

The benchmark requires the optional ML dependencies and the cached
`intfloat/multilingual-e5-small` model. Without them, use `--backends hash`.

## Recherche hybride et évaluation

`SEARCH_MODE` = `dense`, `sparse` (BM25) ou `hybrid` (défaut).

```bash
python -m src.evaluation.compare_retrieval          # dense / BM25 / hybride
python -m src.reranker.compare_finetuning           # fine-tuning : avant / après
python -m src.evaluation.eval_llm --limit 50        # vrai LLM (+ juge si JUDGE_PROVIDER)
python -m src.evaluation.check_judge export         # annotation humaine, puis : score
```

## Documentation

| File | Content |
|------|---------|
| `docs/PROJECT_PLAN.md` | Two-person workstreams, milestones and risks |
| `docs/THREAT_MODEL.md` | Assets, trust boundaries, STRIDE and mitigations |
| `docs/ARCHITECTURE.md` | Components and data flow |
| `docs/DECISIONS.md` | Ambiguities and technical choices |
| `docs/EVALUATION.md` | Benchmark protocol and results |
| `docs/REPORT.md` | Technical report draft (French) |
| `docs/PRESENTATION.md` | Defence plan, slide split and likely questions |
| `docs/DEMO_SCRIPT.md` | Ten-minute demo scenario |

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
src/api/                 FastAPI backend (auth, RBAC, documents, audit, evaluation)
src/ui/                  Streamlit application
frontend/                React + Vite + Tailwind web interface
tests/                   pytest suite (permissions, MCP, leakage, ...)
```

Architecture diagrams, the technical report, the work plan, the threat model and
the demo scenario are in `docs/`.
