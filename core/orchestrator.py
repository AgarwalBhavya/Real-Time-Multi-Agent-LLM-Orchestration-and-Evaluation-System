import json
import logging
from typing import Dict, Any, List
from core.schema import SharedContext, TaskGraph, SubTask, ToolCall, ToolResult
from core.context_manager import ContextManager
from tools.base import ToolManager
from agents.base import BaseAgent

logger = logging.getLogger(__name__)

class Orchestrator:
    def __init__(self, context_manager: ContextManager, tool_manager: ToolManager):
        self.context_manager = context_manager
        self.tool_manager = tool_manager
        self.agents: Dict[str, BaseAgent] = {}

    def register_agent(self, agent: BaseAgent):
        self.agents[agent.name] = agent

    def _dynamic_route(self, task: SubTask, context_str: str) -> str:
        """
        Dynamically decides which agent to invoke based on structured reasoning.
        For PoC, we mock the LLM reasoning and routing.
        """
        logger.info(f"Dynamically routing task: {task.description} (Type: {task.task_type})")
        # In a real system, we'd prompt an LLM: "Given these agents {self.agents.keys()} and this task, which agent is best?"
        
        if task.task_type == "retrieval" or task.task_type == "reasoning":
            chosen_agent = "rag_agent"
            reason = "Task requires retrieval and multi-hop reasoning."
        elif task.task_type == "critique":
            chosen_agent = "critique_agent"
            reason = "Task requires review and confidence scoring."
        elif task.task_type == "synthesis":
            chosen_agent = "synthesis_agent"
            reason = "Task requires merging outputs and resolving contradictions."
        else:
            chosen_agent = "rag_agent" # fallback
            reason = "Default fallback agent."

        logger.info(f"Routing Decision: {chosen_agent}. Justification: {reason}")
        return chosen_agent

    def process_query(self, query: str) -> SharedContext:
        logger.info(f"Processing query: {query}")
        context = SharedContext(original_query=query)
        
        # 1. Decomposition
        decomp_agent = self.agents.get("decomposition_agent")
        if not decomp_agent:
            raise ValueError("Decomposition agent not registered.")
            
        decomp_response = decomp_agent.execute(context)
        context.add_response(decomp_response)
        
        # Parse DAG
        try:
            dag_data = json.loads(decomp_response.content)
            tasks = [SubTask(**t) for t in dag_data.get("tasks", [])]
            context.task_graph = TaskGraph(tasks=tasks)
        except Exception as e:
            logger.error(f"Failed to parse task graph: {e}")
            return context

        # 2. Execute DAG
        while True:
            ready_tasks = context.task_graph.get_ready_tasks()
            if not ready_tasks:
                # Check if all completed
                if all(t.status == "completed" for t in context.task_graph.tasks):
                    break
                else:
                    logger.error("Deadlock in task graph or tasks failed.")
                    break
                    
            for task in ready_tasks:
                task.status = "running"
                context_str = self.context_manager.build_context_string(context)
                
                # Dynamic Routing
                agent_name = self._dynamic_route(task, context_str)
                agent = self.agents.get(agent_name)
                
                if not agent:
                    logger.error(f"Routed to unknown agent: {agent_name}")
                    task.status = "failed"
                    continue
                    
                # Agent Execution Loop (handling tools)
                max_agent_turns = 3
                for turn in range(max_agent_turns):
                    response = agent.execute(context, task_description=task.description)
                    context.add_response(response)
                    
                    if not response.tool_calls:
                        # Agent is done
                        task.result = response.content
                        task.status = "completed"
                        break
                        
                    # Execute Tools
                    for t_call in response.tool_calls:
                        result_data, err = self.tool_manager.execute_tool(t_call.tool_name, t_call.input_data)
                        t_result = ToolResult(
                            call_id=t_call.id,
                            tool_name=t_call.tool_name,
                            result=result_data,
                            is_error=err is not None,
                            error_message=err
                        )
                        context.add_tool_result(t_result)
                        
                        # In a fully real implementation, the agent might inspect the tool result
                        # and set `agent_accepted = False` to retry. We mock it as True.
                        t_result.agent_accepted = True 
                        
                if task.status != "completed":
                    logger.warning(f"Task {task.id} did not complete after {max_agent_turns} turns.")
                    task.status = "completed" # Force complete for pipeline to continue
                    
        return context
