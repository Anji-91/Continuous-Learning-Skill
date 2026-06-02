import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger("cos.engine.context")

class ContextEngine:
    """
    Manages the active context window, user focus states, and goal tracking.
    Prepares payloads before they are dispatched to agents.
    Enhanced with trust and expertise enrichment (Phase 1).
    """
    def __init__(self, memory_manager=None):
        self.active_session: Dict[str, Any] = {
            "focus_mode": "EXPLORING",
            "stress_level": 0.0,
            "working_memory": []
        }
        self.memory_manager = memory_manager
        
        logger.info("ContextEngine initialized")

    def update_focus(self, focus_mode: str):
        self.active_session["focus_mode"] = focus_mode
        logger.info(f"User focus state transitioned to: {focus_mode}")

    async def ingest_intent(self, intent_text: str, agent_registry: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Parses raw user intent and enriches it with the current cognitive state,
        plus agent expertise and trust information (Phase 1).
        
        Args:
            intent_text: Raw user intent
            agent_registry: Dict[agent_id -> agent_object] for enrichment
        
        Returns:
            Enriched payload with intent, state, agent suggestions, etc.
        """
        payload = {
            "intent": intent_text,
            "state": self.active_session.copy(),
            "timestamp": "now",  # In real implementation, use proper time metrics
            "agent_suggestions": []
        }
        
        self.active_session["working_memory"].append(intent_text)
        
        # Phase 1: Enrich with agent expertise
        if agent_registry:
            suggestions = await self._suggest_agents(intent_text, agent_registry)
            payload["agent_suggestions"] = suggestions
        
        logger.debug(f"Ingested intent: {intent_text[:50]}... with {len(payload['agent_suggestions'])} agent suggestions")
        return payload
    
    async def _suggest_agents(self, intent: str, agent_registry: Dict[str, Any]) -> List[Dict]:
        """
        Suggest which agents might be good for this intent based on their expertise.
        
        Args:
            intent: User intent text
            agent_registry: Dict of agents
        
        Returns:
            List of agent suggestions with relevance scores
        """
        suggestions = []
        
        # Simple heuristic: match keywords in intent to agent types
        intent_lower = intent.lower()
        
        for agent_id, agent in agent_registry.items():
            if not hasattr(agent, 'profile'):
                continue
            
            relevance_score = 0.0
            matched_domains = []
            
            # Check domain match
            for domain_name, domain in agent.profile.expertise_domains.items():
                if domain_name.lower() in intent_lower and domain.proficiency > 0.5:
                    relevance_score += domain.proficiency * 0.4
                    matched_domains.append((domain_name, domain.proficiency))
            
            # Check agent type match
            if agent.agent_type.lower() in intent_lower:
                relevance_score += 0.3
            
            # Factor in trust
            relevance_score += agent.profile.trust_score * 0.3
            
            if relevance_score > 0.3:  # Only suggest if reasonably relevant
                suggestions.append({
                    'agent_id': agent_id,
                    'agent_type': agent.agent_type,
                    'relevance_score': relevance_score,
                    'trust_score': agent.profile.trust_score,
                    'matched_domains': matched_domains
                })
        
        # Sort by relevance
        suggestions.sort(key=lambda x: x['relevance_score'], reverse=True)
        return suggestions[:3]  # Top 3 suggestions

context_engine = ContextEngine()
