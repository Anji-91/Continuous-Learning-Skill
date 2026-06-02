"""
Cognitive Systems: Reflex vs Strategic Tiers
Implements fast reflexive execution vs. slow deliberative reasoning.
Mimics human brain: instinct vs. analytical thinking.
"""

import logging
from typing import Dict, Optional, List, Any
from enum import Enum
from datetime import datetime
import asyncio

logger = logging.getLogger("cos.systems.cognitive_systems")


class CognitiveTier(Enum):
    """Cognitive processing tier."""
    REFLEX = "reflex"          # Fast, cached, <100ms
    STRATEGIC = "strategic"    # Slow, deliberative, >1s
    COUPLED = "coupled"        # Both in parallel, humans choose


class ReflexAgent:
    """
    Fast, cached-pattern-based agent.
    Executes in <100ms using pre-computed solutions.
    Ideal for repeated tasks, simple operations, time-sensitive work.
    """
    
    def __init__(self, agent_id: str, agent_profile):
        """
        Initialize reflex agent wrapper.
        
        Args:
            agent_id: Parent agent ID
            agent_profile: Agent profile with cached patterns
        """
        self.agent_id = agent_id
        self.agent_profile = agent_profile
        self.start_time = datetime.now()
    
    async def execute_reflex(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute task using cached pattern (reflex response).
        
        Args:
            task: Task description
        
        Returns:
            Dict with: solution, confidence, execution_time_ms, token_savings
        """
        from agents.pattern_mining import PatternExtractor
        
        start_ms = int((datetime.now() - self.start_time).total_seconds() * 1000)
        
        try:
            extractor = PatternExtractor()
            
            # Look for applicable pattern
            strategy = extractor.recommend_reflex_strategy(self.agent_profile, task)
            
            if not strategy:
                return {
                    'success': False,
                    'reason': 'no_pattern_match',
                    'execution_time_ms': int((datetime.now() - self.start_time).total_seconds() * 1000) - start_ms,
                    'tier': 'reflex'
                }
            
            # Use cached solution
            result = {
                'success': True,
                'solution': strategy.get('cached_solution'),
                'confidence': strategy['confidence'],
                'source_pattern_id': strategy['source_pattern_id'],
                'execution_time_ms': strategy.get('execution_time_estimate_ms', 10),
                'token_savings': strategy.get('token_savings', 500),
                'execution_time_actual_ms': int((datetime.now() - self.start_time).total_seconds() * 1000) - start_ms,
                'tier': 'reflex'
            }
            
            logger.info(f"Reflex execution for {self.agent_id}: {result['execution_time_actual_ms']}ms "
                       f"({result['token_savings']} tokens saved)")
            
            return result
        
        except Exception as e:
            logger.error(f"Reflex execution failed: {e}")
            return {
                'success': False,
                'reason': 'execution_error',
                'error': str(e),
                'execution_time_ms': int((datetime.now() - self.start_time).total_seconds() * 1000) - start_ms,
                'tier': 'reflex'
            }


class StrategicAgent:
    """
    Slow, deliberative reasoning agent.
    Executes in >1s using full LLM reasoning, exploration, and self-correction.
    Ideal for novel tasks, high-stakes decisions, complex multi-step reasoning.
    """
    
    def __init__(self, agent_id: str, agent_profile, llm_executor=None):
        """
        Initialize strategic agent wrapper.
        
        Args:
            agent_id: Parent agent ID
            agent_profile: Agent profile
            llm_executor: Optional LLM execution function
        """
        self.agent_id = agent_id
        self.agent_profile = agent_profile
        self.llm_executor = llm_executor  # Would be actual LLM in production
        self.start_time = datetime.now()
    
    async def execute_strategic(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute task using full deliberative reasoning (strategic response).
        
        Args:
            task: Task description
        
        Returns:
            Dict with: solution, reasoning, options_explored, chosen_option, confidence
        """
        start_ms = int((datetime.now() - self.start_time).total_seconds() * 1000)
        
        try:
            # In a real system, this would:
            # 1. Call LLM for reasoning
            # 2. Explore multiple options
            # 3. Self-correct and validate
            # 4. Return best solution with trace
            
            # Mock implementation for now
            reasoning_steps = [
                "Step 1: Analyze task requirements",
                "Step 2: Explore solution space",
                "Step 3: Evaluate trade-offs",
                "Step 4: Validate solution",
                "Step 5: Return best option"
            ]
            
            # Simulate LLM execution time
            await asyncio.sleep(0.1)  # Min 100ms
            
            result = {
                'success': True,
                'solution': f"Strategic solution for {task.get('task_type', 'unknown')}",
                'reasoning_steps': reasoning_steps,
                'options_explored': 3,
                'chosen_option': 'best_trade_off',
                'confidence': 0.92,
                'token_cost': 1500,
                'execution_time_ms': int((datetime.now() - self.start_time).total_seconds() * 1000) - start_ms,
                'tier': 'strategic'
            }
            
            logger.info(f"Strategic execution for {self.agent_id}: {result['execution_time_ms']}ms "
                       f"({result['token_cost']} tokens used, confidence={result['confidence']:.2f})")
            
            return result
        
        except Exception as e:
            logger.error(f"Strategic execution failed: {e}")
            return {
                'success': False,
                'reason': 'execution_error',
                'error': str(e),
                'execution_time_ms': int((datetime.now() - self.start_time).total_seconds() * 1000) - start_ms,
                'tier': 'strategic'
            }


class CognitiveSystemSelector:
    """
    Selects between Reflex and Strategic tiers based on task characteristics,
    resource availability, and urgency.
    """
    
    def __init__(self):
        """Initialize selector."""
        logger.info("CognitiveSystemSelector initialized")
    
    def select_tier(self, task: Dict[str, Any], agent_profile, 
                   resource_constraint: Optional[str] = None) -> CognitiveTier:
        """
        Select cognitive tier (Reflex, Strategic, or Coupled) for a task.
        
        Args:
            task: Task description with:
                - task_type: Category
                - complexity: 1-10
                - urgency: 0.0-1.0
                - required_quality: 0.0-1.0 (default 0.8)
            agent_profile: Agent profile for pattern matching
            resource_constraint: Resource limitation (e.g., 'token_budget_low')
        
        Returns:
            CognitiveTier enum value
        """
        complexity = task.get('complexity', 5)
        urgency = task.get('urgency', 0.5)
        required_quality = task.get('required_quality', 0.8)
        task_type = task.get('task_type')
        
        # Check for applicable patterns (reflex viability)
        from agents.pattern_mining import PatternExtractor
        extractor = PatternExtractor()
        applicable_patterns = extractor.find_applicable_patterns(
            agent_profile, task, success_only=True, min_confidence=0.8
        )
        
        has_high_confidence_pattern = len(applicable_patterns) > 0
        
        # Decision logic
        if has_high_confidence_pattern and urgency > 0.7:
            # High urgency + confident pattern = REFLEX
            return CognitiveTier.REFLEX
        
        elif has_high_confidence_pattern and complexity <= 3 and resource_constraint == 'token_budget_low':
            # Simple task + resource constraint + pattern available = REFLEX
            return CognitiveTier.REFLEX
        
        elif complexity >= 7 or required_quality >= 0.95:
            # Complex task or high-quality requirement = STRATEGIC
            return CognitiveTier.STRATEGIC
        
        elif not has_high_confidence_pattern and urgency < 0.4:
            # Novel task, not urgent = STRATEGIC (take time to think)
            return CognitiveTier.STRATEGIC
        
        else:
            # Mixed indicators = explore both in parallel
            return CognitiveTier.COUPLED
    
    def estimate_execution_profile(self, tier: CognitiveTier) -> Dict[str, Any]:
        """
        Estimate execution characteristics for a tier.
        
        Args:
            tier: Cognitive tier
        
        Returns:
            Dict with: min_time_ms, max_time_ms, avg_token_cost, success_rate
        """
        profiles = {
            CognitiveTier.REFLEX: {
                'min_time_ms': 10,
                'max_time_ms': 100,
                'avg_time_ms': 30,
                'avg_token_cost': 50,
                'success_rate': 0.92,
                'confidence_range': (0.75, 1.0)
            },
            CognitiveTier.STRATEGIC: {
                'min_time_ms': 500,
                'max_time_ms': 5000,
                'avg_time_ms': 1500,
                'avg_token_cost': 1200,
                'success_rate': 0.96,
                'confidence_range': (0.85, 1.0)
            },
            CognitiveTier.COUPLED: {
                'min_time_ms': 10,  # Fastest of reflex
                'max_time_ms': 5000,  # Slowest of strategic
                'avg_time_ms': 1000,
                'avg_token_cost': 700,
                'success_rate': 0.98,
                'confidence_range': (0.80, 1.0)
            }
        }
        
        return profiles.get(tier, profiles[CognitiveTier.STRATEGIC])


# Global singleton
_selector_instance: Optional[CognitiveSystemSelector] = None


def get_cognitive_selector() -> CognitiveSystemSelector:
    """Get or create global CognitiveSystemSelector instance."""
    global _selector_instance
    if _selector_instance is None:
        _selector_instance = CognitiveSystemSelector()
    return _selector_instance
