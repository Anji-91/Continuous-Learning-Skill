from ..base import BaseAgent
from memory.manager import memory_manager
import logging

class SkillExtractorAgent(BaseAgent):
    def __init__(self):
        super().__init__(agent_type="SKILL_EXTRACTOR")
        self.logger = logging.getLogger(f"cos.agent.{self.agent_type}")

    async def execute_task(self, task_payload: dict) -> dict:
        self.update_state("EXTRACTING_SKILLS")
        self.logger.info("Executing self-improvement loop...")
        await memory_manager.extract_and_store_skill(task_payload)
        self.update_state("IDLE")
        return {"status": "skill_extracted", "task": task_payload.get("task_name")}
