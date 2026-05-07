from typing import Any, Dict, List
from .base import BaseTool, ToolFailureException
import random

class WebSearchTool(BaseTool):
    name = "web_search"
    description = "Searches the web and returns structured results with URLs and relevance scores."

    def execute(self, input_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        query = input_data.get("query")
        if not query:
            raise ToolFailureException("Malformed input: 'query' is required.")
        
        # Stub implementation
        if "timeout" in query.lower():
            raise TimeoutError("Web search timed out.")
            
        if "empty" in query.lower():
            return []
            
        # Mock results
        return [
            {
                "url": "https://example.com/result1",
                "title": f"Result 1 for {query}",
                "snippet": f"This is a mock snippet containing information about {query}.",
                "relevance_score": round(random.uniform(0.7, 0.99), 2)
            },
            {
                "url": "https://example.com/result2",
                "title": f"Result 2 for {query}",
                "snippet": f"Another perspective on {query} with additional context.",
                "relevance_score": round(random.uniform(0.5, 0.8), 2)
            }
        ]

    def get_failure_contract(self) -> Dict[str, str]:
        return {
            "timeout": "Raises TimeoutError, caught by ToolManager which triggers a retry or returns failure.",
            "empty_results": "Returns an empty list []. Orchestrator should interpret as 'no information found'.",
            "malformed_input": "Raises ToolFailureException if 'query' key is missing."
        }
