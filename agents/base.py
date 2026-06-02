import uuid
import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from agents.profile import AgentProfile

logger = logging.getLogger("cos.agents.base")

class BaseAgent(ABC):
    """
    The foundation of the Dynamic Agent Ecology.
    Every agent in the COS must inherit from this class.
    Enhanced with dynamic profiles, trust evolution, and expertise tracking.
    """
    def __init__(self, agent_type: str, trust_score: float = 0.5, token_budget: int = 4096):
        self.id = str(uuid.uuid4())
        self.agent_type = agent_type
        self.trust_score = trust_score
        self.token_budget = token_budget
        self.created_at = time.time()
        self.state = "IDLE"
        self.memory_context = []
        
        # Phase 1: Initialize dynamic profile
        self.profile = AgentProfile(
            agent_id=self.id,
            agent_type=agent_type
        )
        self.profile.trust_score = trust_score
        
        # Phase 2: Extended lifecycle states
        # States: IDLE → BIDDING → EVALUATING → EXECUTING → REFLECTING → LEARNED
        self.lifecycle_state = "IDLE"
        self.current_task_id = None
        self.cognitive_tier = None  # Will be set by CognitiveSystemSelector
        
        # Phase 2: Cognitive system wrappers
        self.reflex_executor = None
        self.strategic_executor = None
        
        logger.info(f"Agent {self.id} ({agent_type}) initialized with Phase 2 capabilities")

    def update_state(self, new_state: str):
        self.state = new_state
        self.profile.last_updated = time.time()
        # In a full implementation, this emits an event to the EventBus
        logger.debug(f"Agent {self.id} ({self.agent_type}) changed state to: {new_state}")

    @abstractmethod
    async def execute_task(self, task_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the primary logic of the agent. Must be implemented by subclasses.
        """
        pass

    def evaluate_confidence(self, task_payload: Dict[str, Any]) -> float:
        """
        Estimate confidence in completing the task before execution.
        Enhanced with domain expertise and recent success rate.
        """
        # Baseline: trust score
        if self.trust_score < 0.3:
            confidence = 0.1
        else:
            confidence = 0.8
        
        # Boost by domain expertise if available
        domain = task_payload.get('domain')
        if domain:
            domain_prof = self.profile.get_domain_proficiency(domain)
            confidence = min(1.0, confidence + (domain_prof * 0.2))
        
        # Boost by recent success rate
        recent_success = self.profile.get_recent_success_rate(last_n=5)
        confidence = min(1.0, confidence + (recent_success * 0.1))
        
        return confidence
    
    def record_task_outcome(self, task_id: str, task_type: str, domain: str, 
                           success: bool, token_cost: int = 0):
        """
        Record task outcome in profile for learning and expertise tracking.
        """
        self.profile.add_task_to_history(task_id, task_type, domain, success, token_cost)
        logger.debug(f"Agent {self.id} recorded task outcome: {task_type} in {domain} - {'SUCCESS' if success else 'FAIL'}")
    
    def update_trust_from_result(self, result: Dict[str, Any]):
        """
        Update trust score based on task result. Called after task execution.
        """
        from agents.trust_evolution import get_trust_evaluator
        evaluator = get_trust_evaluator()
        new_trust, details = evaluator.update_trust(self.id, result, self.profile)
        self.profile.trust_score = new_trust
        self.trust_score = new_trust  # Keep in sync
        logger.info(f"Agent {self.id} trust updated: {details['previous_trust']:.3f} → {new_trust:.3f}")
    
    # ============ Phase 2: Extended Lifecycle Hooks ============
    
    async def on_bid_requested(self, task: Dict[str, Any]) -> float:
        """
        Hook: Called when agent is requested to bid for a task.
        Returns bid score (0.0-1.0).
        
        Args:
            task: Task description
        
        Returns:
            Bid score
        """
        self.lifecycle_state = "BIDDING"
        
        # Use task bidding to calculate score
        from core.orchestrator.task_bidder import get_task_bidder
        bidder = get_task_bidder()
        
        bid = bidder.calculate_bid(
            agent_id=self.id,
            agent_profile=self.profile,
            task_intent=task
        )
        
        return bid.bid_score
    
    async def on_evaluation_requested(self) -> Dict[str, Any]:
        """
        Hook: Called before task execution to self-check.
        Returns evaluation of readiness.
        
        Args:
            None
        
        Returns:
            Dict with: ready (bool), confidence (float), concerns (list)
        """
        self.lifecycle_state = "EVALUATING"
        
        return {
            'ready': self.trust_score > 0.3,
            'confidence': self.evaluate_confidence({}),
            'concerns': [] if self.trust_score > 0.5 else ['low_trust_score']
        }
    
    async def on_reflection(self, task_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Hook: Called after task execution for reflection.
        Analyzes outcome and extracts lessons.
        
        Args:
            task_result: Result from task execution
        
        Returns:
            Dict with: insights (list), patterns_identified (list), improvements (list)
        """
        self.lifecycle_state = "REFLECTING"
        
        from agents.pattern_mining import PatternExtractor
        extractor = PatternExtractor()
        
        insights = []
        patterns = []
        improvements = []
        
        if task_result.get('success'):
            # Extract success pattern
            pattern = extractor.extract_success_pattern(self.profile, task_result)
            if pattern:
                patterns.append(pattern.pattern_id)
                insights.append(f"Stored success pattern for {task_result.get('task_type')}")
                improvements.append("Can reuse this solution in future")
        else:
            # Extract failure pattern
            pattern = extractor.extract_failure_pattern(
                self.profile,
                task_result,
                recovery_strategy=task_result.get('recovery_strategy')
            )
            if pattern:
                patterns.append(pattern.pattern_id)
                insights.append(f"Learned failure mode: {task_result.get('error_type')}")
                improvements.append(f"Next time, try: {task_result.get('recovery_strategy')}")
        
        return {
            'insights': insights,
            'patterns_identified': patterns,
            'improvements': improvements
        }
    
    async def on_learning(self, task_id: str, domain: str, success: bool) -> bool:
        """
        Hook: Called to persist learning after reflection.
        Updates expertise domains and stores patterns.
        
        Args:
            task_id: Task identifier
            domain: Expertise domain
            success: Whether task succeeded
        
        Returns:
            True if learning persisted
        """
        self.lifecycle_state = "LEARNED"
        
        try:
            # Update domain proficiency
            self.profile.update_domain_proficiency(domain, success)
            
            # Record in task history
            self.record_task_outcome(task_id, "unknown", domain, success)
            
            logger.info(f"Agent {self.id} learning persisted: {domain} {'SUCCESS' if success else 'FAILURE'}")
            
            return True
        except Exception as e:
            logger.error(f"Failed to persist learning: {e}")
            return False
    
    async def select_cognitive_tier(self, task: Dict[str, Any]) -> str:
        """
        Select cognitive tier (Reflex vs Strategic) for this task.
        
        Args:
            task: Task description
        
        Returns:
            Tier name: 'reflex', 'strategic', or 'coupled'
        """
        from core.systems.cognitive_systems import get_cognitive_selector, CognitiveTier
        
        selector = get_cognitive_selector()
        tier = selector.select_tier(task, self.profile)
        self.cognitive_tier = tier.value
        
        return self.cognitive_tier
