import sqlite3
import json
import uuid
import datetime
from typing import Dict, Any, List

class MetaAgent:
    def __init__(self, db_path: str = "eval_runs.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS prompt_proposals (
                proposal_id TEXT PRIMARY KEY,
                timestamp TEXT,
                agent_name TEXT,
                original_prompt TEXT,
                proposed_prompt TEXT,
                justification TEXT,
                status TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def analyze_failures(self):
        """Analyzes recent eval runs to find failures and proposes prompt rewrites."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Simple heuristic: find runs where answer_correctness < 1.0
        cursor.execute("SELECT run_id, test_case_id, context_dump, scores FROM eval_runs")
        runs = cursor.fetchall()
        
        failures = []
        for run_id, test_case_id, context_dump, scores_json in runs:
            scores = json.loads(scores_json)
            if scores.get("answer_correctness", {}).get("score", 1.0) < 1.0:
                failures.append({
                    "run_id": run_id,
                    "test_case_id": test_case_id,
                    "context": json.loads(context_dump)
                })
        
        if not failures:
            print("No failures to analyze.")
            return

        # Mock LLM analysis of the worst failure
        worst_failure = failures[0]
        
        # We propose a rewrite for the rag_agent as an example
        proposal_id = str(uuid.uuid4())
        timestamp = datetime.datetime.utcnow().isoformat()
        
        proposed_prompt = "You are the RAG Agent. You MUST extract facts EXACTLY as they appear in the chunks. Do not hallucinate."
        justification = f"Agent failed on test case {worst_failure['test_case_id']}. It missed expected facts. Stronger instruction against hallucination is needed."
        
        cursor.execute(
            "INSERT INTO prompt_proposals VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                proposal_id,
                timestamp,
                "rag_agent",
                "Original RAG Agent prompt",
                proposed_prompt,
                justification,
                "pending"
            )
        )
        conn.commit()
        conn.close()
        print(f"Generated proposal {proposal_id} for rag_agent.")

    def get_pending_proposals(self) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM prompt_proposals WHERE status = 'pending'")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
        
    def resolve_proposal(self, proposal_id: str, approved: bool):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        status = "approved" if approved else "rejected"
        cursor.execute("UPDATE prompt_proposals SET status = ? WHERE proposal_id = ?", (status, proposal_id))
        conn.commit()
        conn.close()
