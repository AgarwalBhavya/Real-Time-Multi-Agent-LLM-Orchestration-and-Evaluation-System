import subprocess
import tempfile
import os
from typing import Any, Dict
from .base import BaseTool, ToolFailureException

class CodeSandboxTool(BaseTool):
    name = "code_sandbox"
    description = "Executes Python snippets in a restricted sandbox and returns stdout, stderr, and exit code."

    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        code = input_data.get("code")
        timeout = input_data.get("timeout", 5) # Default 5 seconds
        
        if not code:
            raise ToolFailureException("Malformed input: 'code' is required.")

        # Create a temporary file to hold the code
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as temp_file:
            # Basic restriction: prevent os/sys imports in a crude way for this PoC
            # In production, use gVisor or actual container sandboxing
            if "import os" in code or "import sys" in code or "import subprocess" in code:
                return {
                    "stdout": "",
                    "stderr": "SecurityException: Dangerous imports detected.",
                    "exit_code": 1
                }
            temp_file.write(code)
            temp_path = temp_file.name

        try:
            result = subprocess.run(
                ["python", temp_path],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode
            }
        except subprocess.TimeoutExpired:
            raise ToolFailureException(f"Execution timed out after {timeout} seconds.")
        except Exception as e:
            raise ToolFailureException(f"Execution failed: {str(e)}")
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def get_failure_contract(self) -> Dict[str, str]:
        return {
            "timeout": "Raises ToolFailureException which is caught by ToolManager. Agent can retry with optimized code.",
            "empty_results": "Returns dict with empty stdout. Agent must interpret if this was expected (e.g. no print statements).",
            "malformed_input": "Raises ToolFailureException if 'code' is missing."
        }
