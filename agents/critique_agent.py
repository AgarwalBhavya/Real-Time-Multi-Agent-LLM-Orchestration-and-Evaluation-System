from typing import Any, Dict
from .base import BaseAgent

class CritiqueAgent(BaseAgent):
    name = "critique_agent"
    description = "Reviews outputs of other agents, assigns structured confidence scores per claim, and flags specific spans of text it disagrees with."
    
    def build_prompt(self, context_str: str, **kwargs) -> str:
        target_agent = kwargs.get("target_agent", "unknown")
        target_content = kwargs.get("target_content", "")
        return f"""
You are the Critique Agent. Your job is to review the following output from {target_agent}.
Assign a confidence score (0.0 to 1.0) to each major claim.
If you disagree with any part, flag the specific span of text.

Output to Review:
{target_content}

Context:
{context_str}
"""

    def _mock_llm_response(self, prompt: str) -> Dict[str, Any]:
        """Mock response for critique."""
        return {
            "content": "I have reviewed the response. Most claims seem accurate, but there is one contradiction regarding the timeline.",
            "tool_calls": [],
            "citations": [],
            "confidence_scores": {
                "the entity was founded in 2020": 0.9,
                "acquired in 2023": 0.4 # Flagging this as low confidence
            },
            "flagged_spans": [
                {
                    "span": "acquired in 2023",
                    "reason": "This contradicts the earlier document stating acquisition in 2024."
                }
            ]
        }
