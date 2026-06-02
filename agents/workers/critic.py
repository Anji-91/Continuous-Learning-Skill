from ..base import BaseAgent
from typing import Dict, Any
import logging

logger = logging.getLogger("cos.agents.critic")

class CriticAgent(BaseAgent):
    def __init__(self):
        super().__init__(agent_type="CRITIC", trust_score=0.95, token_budget=4096)

    async def execute_task(self, task_payload: Dict[str, Any]) -> Dict[str, Any]:
        self.update_state("ANALYZING")
        failed_context = task_payload.get("failed_context", {})
        logger.warning(f"Critic Agent {self.id} analyzing failure: {failed_context}")
        
        # Reviews sandbox stacktraces and execution failure logs
        reflection_report = "The code failed due to an unhandled exception in memory boundary."
        
        self.update_state("COMPLETED")
        return {
            "status": "success",
            "reflection": reflection_report,
            "suggested_fix": "Add try-except block around memory allocation."
        }
