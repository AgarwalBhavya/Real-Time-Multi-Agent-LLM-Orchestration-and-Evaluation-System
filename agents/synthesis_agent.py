from typing import Any, Dict
from .base import BaseAgent

class SynthesisAgent(BaseAgent):
    name = "synthesis_agent"
    description = "Merges outputs, resolves contradictions flagged by the critique agent, and produces a final answer with a provenance map linking each sentence to its source agent and chunk."
    
    def build_prompt(self, context_str: str, **kwargs) -> str:
        return f"""
You are the Synthesis Agent. Your job is to compile the final answer based on all previous agent outputs and tool results.
You MUST resolve any contradictions flagged by the Critique Agent.
You MUST provide a provenance map linking EVERY sentence in your final output to its source agent and source chunk.

Context:
{context_str}
"""

    def _mock_llm_response(self, prompt: str) -> Dict[str, Any]:
        """Mock synthesis response."""
        return {
            "content": "The entity was founded in 2020. Despite some conflicting reports, the verified data shows it was acquired in 2024, not 2023.",
            "tool_calls": [],
            "citations": [],
            "provenance_map": {
                "The entity was founded in 2020.": {
                    "source_agent": "rag_agent",
                    "source_chunk": "Result 1"
                },
                "Despite some conflicting reports, the verified data shows it was acquired in 2024, not 2023.": {
                    "source_agent": "critique_agent",
                    "source_chunk": "Critique Flagged Span resolution"
                }
            },
            "confidence_scores": {}
        }
