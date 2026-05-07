# Real-Time Multi-Agent LLM Orchestration System

## Overview
This repository contains a containerized, production-grade multi-agent system. It demonstrates a deep understanding of LLM internals, dynamic routing, tool failure handling, context window management, and adversarial evaluation.

## Architecture

```text
[ Client (SSE) ] <--> [ FastAPI Server ]
                            |
                            v
[ Orchestrator ] <--> [ Context Manager ]
      |                      |
      v                      v
[ Agents ]           [ Tool Manager ]
- Decomposition      - Web Search
- RAG                - Code Sandbox
- Critique           - SQL Lookup
- Synthesis          - Self Reflection
      |
      v
[ Eval Pipeline & Meta-Agent ]
```

### Agents
1. **Decomposition Agent**: Breaks ambiguous queries into a DAG of sub-tasks.
2. **RAG Agent**: Performs multi-hop reasoning with explicit citations.
3. **Critique Agent**: Reviews outputs, flags spans, and assigns confidence scores.
4. **Synthesis Agent**: Merges outputs, resolves contradictions, maps provenance.
5. **Meta-Agent**: Analyzes pipeline failures and proposes prompt rewrites.

### Known Limitations
- **Security**: The Python Code Sandbox currently uses `subprocess` and basic string filtering. In production, this must use a hardened sandbox like gVisor or Firecracker VMs.
- **Compression Loss**: The current context compression logic uses simple truncation instead of an LLM summarization pass to save API costs in this PoC.
- **LLM Independence**: Mocking is used heavily if `OPENAI_API_KEY` is not present, limiting full functionality without a key.
- **Self-Improving Loop**: Currently identifies the worst-performing prompt and proposes a static rewrite. In a real system, the Meta-Agent would use an LLM to generate the prompt rewrite based on the specific failure traceback.

## Setup Instructions

### Option 1: Docker (Recommended)
1. **Clone the repository.**
2. **Set your environment variables.**
   ```bash
   export OPENAI_API_KEY="your-key-here"
   ```
3. **Run via Docker Compose.**
   ```bash
   docker-compose up -d
   ```
   This starts the API (port 8000), Postgres DB (5432), Redis (6379), Worker, and Log Viewer (8080).

### Option 2: Run Locally (Python)
If you don't have Docker installed, you can run the services directly via Python:

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Set your API Key:**
   ```powershell
   $env:OPENAI_API_KEY="your-groq-or-openai-key"
   ```
3. **Start the API Server:**
   ```bash
   python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
   ```
4. **Run the Evaluation Harness:**
   Open a new terminal, ensure the API key is set, and run:
   ```bash
   python -m eval.harness
   ```

## Endpoints
- `POST /api/query`: Submit query, returns SSE stream.
- `GET /api/jobs/{job_id}/trace`: Full execution trace.
- `GET /api/eval/summary`: Latest eval run summary.
- `POST /api/proposals/{proposal_id}/approve`: Approve/reject prompt rewrite.
- `POST /api/eval/targeted-reeval`: Re-eval on failed cases.

## Future Work
- Implement actual LLM-based Compression Agent.
- Replace SQLite mock DBs with full PostgreSQL integration across all tools.
- Add Web UI for the prompt approval workflow.
