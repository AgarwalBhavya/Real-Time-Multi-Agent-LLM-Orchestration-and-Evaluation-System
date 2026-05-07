from typing import Any, Dict
from .base import BaseAgent
import json
import uuid

class RAGAgent(BaseAgent):
    name = "rag_agent"
    description = "Performs multi-hop reasoning across retrieved chunks and provides citations."
    
    def build_prompt(self, context_str: str, **kwargs) -> str:
        task_desc = kwargs.get("task_description", "")
        return f"""
You are the RAG Agent. Your job is to answer queries using multi-hop reasoning across available context.
You must cite the source chunks for your claims.

Context:
{context_str}

Current Task: {task_desc}

If you need more information, output tool calls for 'web_search'.
"""

    def _mock_llm_response(self, prompt: str) -> Dict[str, Any]:
        """Mock response that pretends to do multi-hop reasoning."""
        
        # If it's just starting, mock a tool call
        if "web_search" not in prompt:
            return {
                "content": "I need more information. Initiating web search.",
                "tool_calls": [
                    {
                        "id": str(uuid.uuid4()),
                        "tool_name": "web_search",
                        "input_data": {"query": "multi-hop reasoning topic part 1"}
                    }
                ],
                "citations": [],
                "confidence_scores": {}
            }
            
        # Mock final answer after retrieval
        return {
            "content": "Based on the retrieved documents, the entity was founded in 2020 and acquired in 2023. This shows a rapid growth trajectory.",
            "tool_calls": [],
            "citations": [
                {
                    "claim": "the entity was founded in 2020",
                    "source_chunk": "Result 1 for multi-hop reasoning"
                },
                {
                    "claim": "acquired in 2023",
                    "source_chunk": "Result 2 for multi-hop reasoning"
                }
            ],
            "confidence_scores": {}
        }
