from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class ToolFailureException(Exception):
    pass

class BaseTool(ABC):
    name: str
    description: str

    @abstractmethod
    def execute(self, input_data: Dict[str, Any]) -> Any:
        """Execute the tool with given input."""
        pass
        
    @abstractmethod
    def get_failure_contract(self) -> Dict[str, str]:
        """Returns how this tool behaves under failure modes (timeout, empty, malformed)."""
        pass

class ToolManager:
    def __init__(self):
        self.tools: Dict[str, BaseTool] = {}
        
    def register_tool(self, tool: BaseTool):
        self.tools[tool.name] = tool
        
    def execute_tool(self, tool_name: str, input_data: Dict[str, Any], max_retries: int = 2) -> Tuple[Any, Optional[str]]:
        """
        Executes a tool and handles retries.
        Returns (result, error_message). If error_message is None, it succeeded.
        """
        if tool_name not in self.tools:
            return None, f"Tool '{tool_name}' not found."
            
        tool = self.tools[tool_name]
        attempts = 0
        
        while attempts <= max_retries:
            try:
                # Log execution attempt
                logger.info(f"Executing tool {tool_name} with input {input_data} (Attempt {attempts + 1})")
                result = tool.execute(input_data)
                return result, None
            except Exception as e:
                attempts += 1
                logger.error(f"Tool {tool_name} failed: {e}")
                if attempts > max_retries:
                    return None, f"Tool {tool_name} failed after {max_retries} retries. Error: {str(e)}"
        
        return None, "Unknown failure."
