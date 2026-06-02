import logging
import asyncio
from typing import Dict, Any, List, Optional
from .temporal import temporal_graph
from .semantic.chroma_store import semantic_store

logger = logging.getLogger("cos.memory.manager")

class MemoryManager:
    """
    Acts as the primary facade for the memory architecture.
    It blends Semantic Retrieval (ChromaDB) with Temporal Relationships (Neo4j)
    to provide a holistic contextual view to the Meta-Orchestrator.
    Enhanced to support Long-Term Memory via Skill Sets and Agent Profiles.
    """
    def __init__(self):
        self.skills = {} # In-memory cache for Skills. In a real DB, this is persisted.
        self.agent_profiles = {}  # In-memory cache for AgentProfiles (Phase 1)
        
        logger.info("MemoryManager initialized with profile support")

    async def ingest_workflow_event(self, agent_id: str, task_id: str, event_type: str, context_payload: str):
        """
        Simultaneously records the causal relationship in Neo4j and the rich
        semantic context in ChromaDB.
        """
        # 1. Store temporal relationship
        await temporal_graph.record_event(agent_id, task_id, event_type)
        
        # 2. Store semantic payload
        doc_id = f"{agent_id}_{task_id}_{event_type}"
        metadata = {"agent": agent_id, "task": task_id, "type": event_type}
        semantic_store.store_memory(doc_id, context_payload, metadata)
        
        logger.info(f"Ingested workflow event into bipartite memory: {doc_id}")

    async def retrieve_holistic_context(self, intent: str) -> Dict[str, Any]:
        """
        Retrieves semantic matches and enriches them with temporal topology.
        """
        semantic_matches = semantic_store.retrieve_context(intent)
        
        # In a full implementation, we would query Neo4j here to find
        # the temporal neighbors of the semantic matches (e.g., what failed after this?)
        
        return {
            "semantic_context": semantic_matches,
            "temporal_topology": "Graph topology integration pending."
        }

    async def extract_and_store_skill(self, task_result: Dict[str, Any]):
        """
        Parses successful executions to extract long-term reusable skills
        for the agent's self-improvement loop.
        """
        task_name = task_result.get("task_name", "Unknown Task")
        learned_patterns = task_result.get("learned_patterns", [])
        
        skill_id = f"skill_{len(self.skills) + 1}"
        self.skills[skill_id] = {
            "task": task_name,
            "patterns": learned_patterns
        }
        logger.info(f"Self-Improvement Loop: Extracted and stored new Skill [{skill_id}] -> {task_name}")

    async def retrieve_skills(self, context: str) -> List[Dict[str, Any]]:
        """Retrieves relevant skills from long-term memory."""
        # Simple mock retrieval for now
        return [skill for skill in self.skills.values() if skill['task'].lower() in context.lower() or "secure" in context.lower()]
    
    # ============ Phase 1: Agent Profile Persistence ============
    
    async def store_agent_profile(self, agent_id: str, profile) -> bool:
        """
        Store agent profile in memory and persist to Neo4j (when ready).
        
        Args:
            agent_id: Agent identifier
            profile: AgentProfile object
        
        Returns:
            True if successful
        """
        try:
            self.agent_profiles[agent_id] = profile
            
            # In Phase 1: store in-memory only
            # In Phase 2: persist to Neo4j with: (Agent)-[:HAS_PROFILE]->(Profile)
            # TODO: await temporal_graph.store_agent_profile(agent_id, profile.to_dict())
            
            logger.debug(f"Stored agent profile: {agent_id} (trust: {profile.trust_score:.3f})")
            return True
        except Exception as e:
            logger.error(f"Failed to store agent profile {agent_id}: {e}")
            return False
    
    async def retrieve_agent_profile(self, agent_id: str):
        """
        Retrieve agent profile from memory.
        
        Args:
            agent_id: Agent identifier
        
        Returns:
            AgentProfile object or None
        """
        return self.agent_profiles.get(agent_id)
    
    async def update_expertise_domains(self, agent_id: str, domain_deltas: Dict[str, Any]) -> bool:
        """
        Update expertise domains for an agent.
        
        Args:
            agent_id: Agent identifier
            domain_deltas: Dict with domain updates:
                - 'new_domains': [domain_name, ...]
                - 'proficiency_updates': {domain_name: proficiency_delta, ...}
        
        Returns:
            True if successful
        """
        profile = await self.retrieve_agent_profile(agent_id)
        if not profile:
            logger.warning(f"Agent profile not found: {agent_id}")
            return False
        
        try:
            # Add new domains
            for domain in domain_deltas.get('new_domains', []):
                profile.add_expertise_domain(domain)
            
            # Update proficiencies
            for domain, delta in domain_deltas.get('proficiency_updates', {}).items():
                if domain in profile.expertise_domains:
                    profile.expertise_domains[domain].proficiency += delta
                    profile.expertise_domains[domain].proficiency = max(0.0, min(1.0, profile.expertise_domains[domain].proficiency))
            
            # Persist
            await self.store_agent_profile(agent_id, profile)
            logger.info(f"Updated expertise domains for {agent_id}: {domain_deltas}")
            return True
        except Exception as e:
            logger.error(f"Failed to update expertise domains: {e}")
            return False
    
    async def store_task_execution(self, agent_id: str, task_result: Dict[str, Any]) -> bool:
        """
        Store task execution result in agent profile and semantic memory.
        
        Args:
            agent_id: Agent identifier
            task_result: Dict with task execution details
        
        Returns:
            True if successful
        """
        profile = await self.retrieve_agent_profile(agent_id)
        if not profile:
            logger.warning(f"Agent profile not found: {agent_id}")
            return False
        
        try:
            # Record in profile
            profile.add_task_to_history(
                task_id=task_result.get('task_id'),
                task_type=task_result.get('task_type'),
                domain=task_result.get('domain', 'unknown'),
                success=task_result.get('success', False),
                token_cost=task_result.get('token_cost', 0)
            )
            
            # Store in semantic memory
            doc_id = f"{agent_id}_{task_result.get('task_id')}_execution"
            metadata = {
                "agent": agent_id,
                "task": task_result.get('task_id'),
                "type": "task_execution",
                "domain": task_result.get('domain', 'unknown'),
                "success": task_result.get('success', False)
            }
            semantic_store.store_memory(
                doc_id,
                str(task_result),
                metadata
            )
            
            await self.store_agent_profile(agent_id, profile)
            logger.debug(f"Stored task execution for {agent_id}: {task_result.get('task_type')}")
            return True
        except Exception as e:
            logger.error(f"Failed to store task execution: {e}")
            return False

memory_manager = MemoryManager()
