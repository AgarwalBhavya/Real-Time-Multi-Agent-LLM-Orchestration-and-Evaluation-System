import json
from typing import Any, Dict
from core.schema import TaskGraph, SubTask
from .base import BaseAgent

class DecompositionAgent(BaseAgent):
    name = "decomposition_agent"
    description = "Breaks ambiguous queries into typed sub-tasks with explicit dependency graphs."
    
    def build_prompt(self, context_str: str, **kwargs) -> str:
        return f"""
You are the Decomposition Agent. Your job is to analyze the original query and break it down into a logical sequence of sub-tasks.
Create a Directed Acyclic Graph (DAG) of these tasks.

Context:
{context_str}

Please output your response in the standard JSON format. 
Inside the 'content' field, provide a JSON string representing an object with a "tasks" array, where each task has:
- id: unique string
- description: what needs to be done
- task_type: e.g., 'retrieval', 'reasoning', 'execution', 'critique', 'synthesis'
- dependencies: list of task IDs that must be completed before this one.

Example 'content' field value: '{{"tasks": [{{"id": "t1", "description": "...", "task_type": "retrieval", "dependencies": []}}]}}'
"""

    def _mock_llm_response(self, prompt: str) -> Dict[str, Any]:
        """Provides mock DAG for testing."""
        # In a real scenario, this parses the LLM JSON output.
        # We mock a standard 3-step process.
        dag = {
            "tasks": [
                {
                    "id": "task_1",
                    "description": "Retrieve information about the main entity.",
                    "task_type": "retrieval",
                    "dependencies": []
                },
                {
                    "id": "task_2",
                    "description": "Analyze the retrieved information.",
                    "task_type": "reasoning",
                    "dependencies": ["task_1"]
                },
                {
                    "id": "task_3",
                    "description": "Synthesize the final answer.",
                    "task_type": "synthesis",
                    "dependencies": ["task_2"]
                }
            ]
        }
        return {
            "content": json.dumps(dag),
            "tool_calls": [],
            "citations": [],
            "confidence_scores": {}
        }
