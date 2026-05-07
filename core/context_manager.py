import tiktoken
from typing import Dict, Any, List
import logging
from core.schema import SharedContext, AgentResponse, ToolResult

logger = logging.getLogger(__name__)

class ContextBudgetExceeded(Exception):
    pass

class ContextManager:
    def __init__(self, model_name: str = "cl100k_base"):
        try:
            self.encoding = tiktoken.get_encoding(model_name)
        except Exception:
            # Fallback if tiktoken is not available
            self.encoding = None
            
        self.agent_budgets: Dict[str, int] = {}
        
    def count_tokens(self, text: str) -> int:
        if not text:
            return 0
        if self.encoding:
            return len(self.encoding.encode(text))
        # Rough estimation fallback
        return len(text) // 4

    def set_budget(self, agent_name: str, max_tokens: int):
        self.agent_budgets[agent_name] = max_tokens

    def check_budget(self, agent_name: str, current_context_text: str) -> bool:
        """Expose a method that any agent can call to check remaining budget."""
        budget = self.agent_budgets.get(agent_name)
        if budget is None:
            return True # No budget limit set
            
        current_tokens = self.count_tokens(current_context_text)
        return current_tokens <= budget

    def enforce_budget(self, agent_name: str, current_context_text: str) -> str:
        """
        Checks budget and triggers compression if exceeded.
        Returns the compressed context if compression was needed, else the original.
        """
        budget = self.agent_budgets.get(agent_name)
        if budget is None:
            return current_context_text
            
        current_tokens = self.count_tokens(current_context_text)
        if current_tokens > budget:
            logger.warning(f"Agent '{agent_name}' exceeded budget ({current_tokens} > {budget}). Triggering compression.")
            # Trigger compression
            return self.compress_context(current_context_text)
            
        return current_context_text

    def compress_context(self, context_text: str) -> str:
        """
        Compresses the context.
        In a full implementation, this would use a CompressionAgent.
        Here we do a simple truncation as a placeholder, but we log it as a policy violation if it happens unexpectedly.
        """
        # Lossless for structured data (tool outputs, scores, citations)
        # Lossy only for conversational filler
        # For this PoC, we will extract JSON-like structures and truncate the rest.
        logger.info("Compressing context...")
        
        # Simple lossy compression: take the last 50% of the text
        # A real compression agent would use an LLM to summarize
        half_length = len(context_text) // 2
        compressed = "... [COMPRESSED] ...\n" + context_text[half_length:]
        return compressed

    def build_context_string(self, context: SharedContext) -> str:
        """Builds a string representation of the shared context for agent prompts."""
        parts = [f"Original Query: {context.original_query}"]
        
        if context.task_graph:
            parts.append("\nTask Graph:")
            for task in context.task_graph.tasks:
                parts.append(f"- [{task.status}] {task.id}: {task.description}")
                
        if context.agent_responses:
            parts.append("\nPrevious Agent Responses:")
            for resp in context.agent_responses:
                parts.append(f"[{resp.agent_name}]: {resp.content}")
                
        if context.tool_results:
            parts.append("\nTool Results:")
            for res in context.tool_results:
                parts.append(f"[{res.tool_name}]: {res.result}")
                
        return "\n".join(parts)
