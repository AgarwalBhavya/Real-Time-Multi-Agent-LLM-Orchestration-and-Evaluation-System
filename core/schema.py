from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import uuid

class ToolCall(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tool_name: str
    input_data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class ToolResult(BaseModel):
    call_id: str
    tool_name: str
    result: Any
    is_error: bool = False
    error_message: Optional[str] = None
    latency_ms: float = 0.0
    agent_accepted: Optional[bool] = None  # Agent can explicitly reject and retry
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class SubTask(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    description: str
    task_type: str # e.g., 'retrieval', 'reasoning', 'execution'
    dependencies: List[str] = [] # IDs of tasks that must complete first
    status: str = "pending" # pending, running, completed, failed
    result: Optional[str] = None

class TaskGraph(BaseModel):
    tasks: List[SubTask]
    
    def get_ready_tasks(self) -> List[SubTask]:
        completed_ids = {t.id for t in self.tasks if t.status == 'completed'}
        ready = []
        for t in self.tasks:
            if t.status == 'pending' and all(dep in completed_ids for dep in t.dependencies):
                ready.append(t)
        return ready

class AgentResponse(BaseModel):
    agent_name: str
    content: str
    tool_calls: List[ToolCall] = []
    citations: List[Dict[str, Any]] = [] # provenance: source chunk -> claim
    confidence_scores: Dict[str, float] = {} # For critique agent
    tokens_used: int = 0
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class SharedContext(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    original_query: str
    task_graph: Optional[TaskGraph] = None
    agent_responses: List[AgentResponse] = []
    tool_results: List[ToolResult] = []
    metadata: Dict[str, Any] = {} # budgets, policy violations, etc.
    
    def add_response(self, response: AgentResponse):
        self.agent_responses.append(response)
        
    def add_tool_result(self, result: ToolResult):
        self.tool_results.append(result)
