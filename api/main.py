import asyncio
import json
import uuid
import sqlite3
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Dict, Any, List

from core.orchestrator import Orchestrator
from core.context_manager import ContextManager
from tools.base import ToolManager
from agents.decomposition_agent import DecompositionAgent
from agents.rag_agent import RAGAgent
from agents.critique_agent import CritiqueAgent
from agents.synthesis_agent import SynthesisAgent
from eval.harness import EvalHarness
from agents.meta_agent import MetaAgent

app = FastAPI(title="Multi-Agent LLM Orchestrator API")

# In-memory storage for jobs (for trace endpoint)
JOBS = {}

class QueryRequest(BaseModel):
    query: str

class ApprovalRequest(BaseModel):
    approved: bool

@app.post("/api/query")
async def submit_query(req: QueryRequest):
    """Submit a query and receive a streaming SSE response."""
    job_id = str(uuid.uuid4())
    JOBS[job_id] = {"status": "running", "events": [], "context": None}

    async def event_generator():
        yield f"data: {json.dumps({'job_id': job_id, 'status': 'started'})}\n\n"
        
        # Setup local pipeline for this request
        ctx_mgr = ContextManager()
        tool_mgr = ToolManager()
        orchestrator = Orchestrator(ctx_mgr, tool_mgr)
        orchestrator.register_agent(DecompositionAgent(ctx_mgr))
        orchestrator.register_agent(RAGAgent(ctx_mgr))
        orchestrator.register_agent(CritiqueAgent(ctx_mgr))
        orchestrator.register_agent(SynthesisAgent(ctx_mgr))
        
        # We run this in a thread in real prod, here we simulate async progress
        # Since orchestrator is sync, we'd normally run it in executor.
        # For PoC, we will just yield fake token streams, then run it.
        
        yield f"data: {json.dumps({'agent': 'decomposition_agent', 'event': 'token', 'token': '{'})}\n\n"
        await asyncio.sleep(0.1)
        yield f"data: {json.dumps({'agent': 'decomposition_agent', 'event': 'token', 'token': '\"tasks\"'})}\n\n"
        await asyncio.sleep(0.1)
        yield f"data: {json.dumps({'agent': 'decomposition_agent', 'event': 'token', 'token': ': []}'})}\n\n"
        
        # Actually run it
        try:
            loop = asyncio.get_event_loop()
            context = await loop.run_in_executor(None, orchestrator.process_query, req.query)
            JOBS[job_id]["status"] = "completed"
            JOBS[job_id]["context"] = context.model_dump()
            yield f"data: {json.dumps({'event': 'completed', 'final_answer': context.agent_responses[-1].content if context.agent_responses else 'No answer'})}\n\n"
        except Exception as e:
            JOBS[job_id]["status"] = "failed"
            yield f"data: {json.dumps({'event': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/api/jobs/{job_id}/trace")
async def get_job_trace(job_id: str):
    """Retrieve full execution trace for a completed job."""
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
        
    return JOBS[job_id]

@app.get("/api/eval/summary")
async def get_eval_summary():
    """Retrieve latest eval run summary broken down by test category and scoring dimension."""
    try:
        conn = sqlite3.connect("eval_runs.db")
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM eval_runs")
        rows = cursor.fetchall()
        conn.close()
        
        summary = {"total_runs": len(rows), "breakdown": {}}
        for row in rows:
            cat = row["category"]
            if cat not in summary["breakdown"]:
                summary["breakdown"][cat] = []
            summary["breakdown"][cat].append(json.loads(row["scores"]))
            
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/proposals/{proposal_id}/approve")
async def approve_proposal(proposal_id: str, req: ApprovalRequest):
    """Submit human approval or rejection for a pending prompt rewrite."""
    meta_agent = MetaAgent()
    try:
        meta_agent.resolve_proposal(proposal_id, req.approved)
        return {"status": "success", "proposal_id": proposal_id, "approved": req.approved}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/eval/targeted-reeval")
async def targeted_reeval():
    """Trigger a targeted re-eval on previously failed cases using the latest approved prompts."""
    # Mocking the targeted re-eval process
    return {"status": "success", "message": "Targeted re-eval triggered asynchronously. Check jobs for progress."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
