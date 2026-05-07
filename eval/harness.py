import json
import sqlite3
import datetime
import uuid
from typing import Dict, Any, List
from core.orchestrator import Orchestrator
from eval.scorers import run_all_scorers
from core.context_manager import ContextManager
from tools.base import ToolManager
from agents.decomposition_agent import DecompositionAgent
from agents.rag_agent import RAGAgent
from agents.critique_agent import CritiqueAgent
from agents.synthesis_agent import SynthesisAgent

class EvalHarness:
    def __init__(self, db_path: str = "eval_runs.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS eval_runs (
                run_id TEXT PRIMARY KEY,
                timestamp TEXT,
                test_case_id TEXT,
                category TEXT,
                query TEXT,
                context_dump TEXT,
                scores TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def run_eval(self, cases_file: str = "eval/cases.json"):
        with open(cases_file, "r") as f:
            cases = json.load(f)
            
        print(f"Loaded {len(cases)} test cases.")
        
        # Setup Orchestrator (fresh per case to avoid state leak)
        for case in cases:
            print(f"Running test case: {case['id']} - {case['query']}")
            
            ctx_mgr = ContextManager()
            tool_mgr = ToolManager()
            orchestrator = Orchestrator(ctx_mgr, tool_mgr)
            orchestrator.register_agent(DecompositionAgent(ctx_mgr))
            orchestrator.register_agent(RAGAgent(ctx_mgr))
            orchestrator.register_agent(CritiqueAgent(ctx_mgr))
            orchestrator.register_agent(SynthesisAgent(ctx_mgr))
            
            # Execute Pipeline
            try:
                context = orchestrator.process_query(case["query"])
                
                # Score
                scores = run_all_scorers(context, case)
                
                # Save to DB
                self._save_run(case, context, scores)
                print(f"  Scores: {scores}")
            except Exception as e:
                print(f"  Failed: {e}")

    def _save_run(self, case: Dict[str, Any], context: Any, scores: Dict[str, Any]):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        run_id = str(uuid.uuid4())
        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        cursor.execute(
            "INSERT INTO eval_runs VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                run_id,
                timestamp,
                case["id"],
                case["category"],
                case["query"],
                context.model_dump_json(),
                json.dumps(scores)
            )
        )
        conn.commit()
        conn.close()

if __name__ == "__main__":
    harness = EvalHarness()
    harness.run_eval("eval/cases.json")
