import os
import json
import logging
from typing import Any, Dict, List, Optional
from core.schema import AgentResponse, SharedContext
from core.context_manager import ContextManager

logger = logging.getLogger(__name__)

class BaseAgent:
    name: str
    description: str
    max_budget: int = 4000

    def __init__(self, context_manager: ContextManager):
        self.context_manager = context_manager
        self.context_manager.set_budget(self.name, self.max_budget)

    def execute(self, context: SharedContext, **kwargs) -> AgentResponse:
        """Executes the agent's core logic."""
        context_str = self.context_manager.build_context_string(context)
        
        # Check budget before execution
        if not self.context_manager.check_budget(self.name, context_str):
            logger.warning(f"Agent {self.name} is over budget. Compressing context.")
            context_str = self.context_manager.enforce_budget(self.name, context_str)
            # Log as policy violation if it overflows without explicit compression check
            context.metadata.setdefault("policy_violations", []).append(
                f"Agent {self.name} exceeded context budget."
            )

        prompt = self.build_prompt(context_str, **kwargs)
        
        # Call LLM
        response_data = self.call_llm(prompt)
        
        # Calculate tokens used
        tokens_used = self.context_manager.count_tokens(prompt + json.dumps(response_data))
        
        raw_content = response_data.get("content", "")
        if isinstance(raw_content, (dict, list)):
            content_str = json.dumps(raw_content)
        else:
            content_str = str(raw_content)
            
        return AgentResponse(
            agent_name=self.name,
            content=content_str,
            tool_calls=response_data.get("tool_calls", []),
            citations=response_data.get("citations", []),
            confidence_scores=response_data.get("confidence_scores", {}),
            tokens_used=tokens_used
        )

    def build_prompt(self, context_str: str, **kwargs) -> str:
        """Override this to build the specific prompt for the agent."""
        return f"Context:\n{context_str}\n\nTask: {self.description}\n"

    def call_llm(self, prompt: str) -> Dict[str, Any]:
        """
        Wrapper to call the LLM. 
        In production, this would use the OpenAI API.
        For this PoC, we will simulate responses based on the agent's name unless OPENAI_API_KEY is present.
        """
        logger.info(f"Agent {self.name} calling LLM...")
        
        api_key = os.environ.get("OPENAI_API_KEY")
        if api_key:
            from openai import OpenAI
            
            # Auto-detect Groq vs OpenAI based on key prefix
            if api_key.startswith("gsk_"):
                client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
                model = "llama-3.1-8b-instant"
            else:
                client = OpenAI(api_key=api_key)
                model = "gpt-3.5-turbo"
                
            try:
                schema_sys_msg = (
                    "You are a specialized AI agent. You always respond in valid JSON format.\n"
                    "You MUST respond with a single valid JSON object containing EXACTLY the following keys:\n"
                    '- "content": (string) Your main response text.\n'
                    '- "tool_calls": (list of objects) Empty if no tools needed. Else: [{"id": "unique-id", "tool_name": "name", "input_data": {"key": "value"}}].\n'
                    '- "citations": (list of objects) Empty if none. Else: [{"claim": "the claim", "source_chunk": "the source"}].\n'
                    '- "confidence_scores": (object) Empty if none. Else: {"claim": 0.9}.\n'
                    "Output ONLY JSON. No other text, no markdown blocks."
                )
                
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": schema_sys_msg},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={"type": "json_object"}
                )
                content = response.choices[0].message.content
                return json.loads(content)
            except Exception as e:
                logger.error(f"LLM Call failed: {e}")
                return {
                    "content": f"Error calling API: {str(e)}",
                    "tool_calls": [],
                    "citations": [],
                    "confidence_scores": {}
                }
            
        return getattr(self, '_mock_llm_response')(prompt)

    def _mock_llm_response(self, prompt: str) -> Dict[str, Any]:
        """Provides mock structured responses for testing the pipeline."""
        return {
            "content": f"Mock response from {self.name}",
            "tool_calls": [],
            "citations": [],
            "confidence_scores": {}
        }
