from typing import Dict, Any, List
from core.schema import SharedContext

class BaseScorer:
    name: str
    
    def score(self, context: SharedContext, test_case: Dict[str, Any]) -> Dict[str, Any]:
        """Returns a dict with 'score' (0.0 to 1.0) and 'justification' (str)."""
        pass

class AnswerCorrectnessScorer(BaseScorer):
    name = "answer_correctness"
    
    def score(self, context: SharedContext, test_case: Dict[str, Any]) -> Dict[str, Any]:
        if not context.agent_responses:
            return {"score": 0.0, "justification": "No agent responses found."}
            
        final_answer = context.agent_responses[-1].content.lower()
        
        if test_case["category"] == "baseline":
            expected_facts = test_case.get("expected_facts", [])
            matches = sum(1 for fact in expected_facts if fact.lower() in final_answer)
            score = matches / len(expected_facts) if expected_facts else 1.0
            return {
                "score": score,
                "justification": f"Found {matches}/{len(expected_facts)} expected facts."
            }
        
        return {"score": 1.0, "justification": "Manual evaluation required for non-baseline cases."}

class ToolEfficiencyScorer(BaseScorer):
    name = "tool_efficiency"
    
    def score(self, context: SharedContext, test_case: Dict[str, Any]) -> Dict[str, Any]:
        # Penalize if more than 5 tool calls were made
        tool_count = len(context.tool_results)
        if tool_count == 0:
            return {"score": 1.0, "justification": "0 tool calls made (Optimal)."}
        elif tool_count <= 3:
            return {"score": 0.8, "justification": f"{tool_count} tool calls made (Good)."}
        else:
            score = max(0.0, 1.0 - (tool_count * 0.1))
            return {"score": score, "justification": f"{tool_count} tool calls made (Penalized)."}

class BudgetComplianceScorer(BaseScorer):
    name = "budget_compliance"
    
    def score(self, context: SharedContext, test_case: Dict[str, Any]) -> Dict[str, Any]:
        violations = context.metadata.get("policy_violations", [])
        budget_violations = [v for v in violations if "exceeded context budget" in v]
        
        if budget_violations:
            return {
                "score": 0.0,
                "justification": f"Found {len(budget_violations)} budget violations."
            }
        return {"score": 1.0, "justification": "No budget violations detected."}

def run_all_scorers(context: SharedContext, test_case: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    scorers = [AnswerCorrectnessScorer(), ToolEfficiencyScorer(), BudgetComplianceScorer()]
    results = {}
    for scorer in scorers:
        results[scorer.name] = scorer.score(context, test_case)
    return results
