#!/usr/bin/env python3
"""
Phase 3b: Task 6 - Estimator & Predictor

Predicts task duration and agent availability using:
- Historical execution data from Neo4j
- Agent expertise levels
- Task complexity
- Machine learning models (if available)
"""

import logging
import math
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


# =============================================================================
# ESTIMATION MODELS
# =============================================================================

@dataclass
class DurationEstimate:
    """Estimated duration for a task"""
    min_ms: int          # Optimistic
    expected_ms: int     # Most likely
    max_ms: int          # Pessimistic
    confidence: float    # 0-1, based on historical data
    reason: str          # Why this estimate
    
    @property
    def duration_range(self) -> Tuple[int, int]:
        """Return (min, max) range"""
        return (self.min_ms, self.max_ms)
    
    @property
    def std_dev(self) -> float:
        """Estimate standard deviation using PERT formula"""
        # SD = (max - min) / 6
        return (self.max_ms - self.min_ms) / 6.0


@dataclass
class AvailabilityPrediction:
    """Predicted agent availability"""
    agent_id: str
    available_now: bool
    next_available_ms: int  # When agent will be free
    load_level: float       # 0-1, current workload
    confidence: float       # 0-1


# =============================================================================
# ESTIMATOR
# =============================================================================

class TaskDurationEstimator:
    """
    Estimates task duration using:
    1. Historical data (if available)
    2. Task complexity heuristics
    3. Agent expertise level
    4. Learning curve (expert vs novice)
    """
    
    def __init__(self, neo4j_client=None):
        """
        Initialize estimator
        
        Args:
            neo4j_client: Optional Neo4j client for historical data
        """
        self.neo4j_client = neo4j_client
        
        # Historical data cache
        self.execution_history: Dict[str, List[int]] = {}
        
        # Complexity heuristics (task_type -> base duration)
        self.task_complexity = {
            'simple_api_call': 50,
            'simple_query': 100,
            'data_transformation': 300,
            'algorithm_implementation': 1000,
            'system_design': 3000,
            'integration': 2000,
            'testing': 500,
            'documentation': 400,
            'deployment': 1500,
            'debugging': 800,
        }
        
        # Agent expertise modifiers (proficiency -> time multiplier)
        self.expertise_modifiers = {
            0.2: 3.0,   # Very low: 3x base time
            0.4: 2.0,
            0.6: 1.2,   # Medium: 1.2x base time
            0.8: 0.7,   # High: 0.7x base time
            1.0: 0.5,   # Expert: 0.5x base time
        }
        
        logger.info("Task Duration Estimator initialized")
    
    def estimate_duration(self, task_id: str,
                         task_type: str,
                         complexity: int = 5,  # 1-10
                         agent_proficiency: float = 0.5,
                         use_historical: bool = True) -> DurationEstimate:
        """
        Estimate task duration
        
        Args:
            task_id: Task identifier
            task_type: Type of task (api_call, algorithm, etc.)
            complexity: Task complexity (1-10)
            agent_proficiency: Agent expertise in relevant domain (0-1)
            use_historical: Use historical data if available
            
        Returns:
            DurationEstimate with min/expected/max
        """
        
        # Step 1: Get base duration
        base_duration = self._get_base_duration(task_type, complexity)
        
        # Step 2: Apply expertise modifier
        expertise_factor = self._get_expertise_modifier(agent_proficiency)
        expected_duration = int(base_duration * expertise_factor)
        
        # Step 3: Use historical data if available
        if use_historical and task_id in self.execution_history:
            historical_avg = sum(self.execution_history[task_id]) / len(
                self.execution_history[task_id]
            )
            # Weight: 70% historical, 30% calculated
            expected_duration = int(historical_avg * 0.7 + expected_duration * 0.3)
            confidence = min(1.0, len(self.execution_history[task_id]) / 10.0)
        else:
            confidence = max(0.3, agent_proficiency)
        
        # Step 4: Calculate pessimistic/optimistic estimates (PERT)
        # Pessimistic = expected + std_dev
        # Optimistic = expected - std_dev
        pessimistic_factor = 1.3  # 30% buffer for complex tasks
        optimistic_factor = 0.7   # Baseline for efficient execution
        
        min_duration = int(expected_duration * optimistic_factor)
        max_duration = int(expected_duration * pessimistic_factor)
        
        logger.debug(
            f"Estimated {task_id}: {expected_duration}ms "
            f"(range {min_duration}-{max_duration}ms, confidence {confidence:.1%})"
        )
        
        return DurationEstimate(
            min_ms=min_duration,
            expected_ms=expected_duration,
            max_ms=max_duration,
            confidence=confidence,
            reason=f"task_type={task_type}, complexity={complexity}, expertise={agent_proficiency:.1f}"
        )
    
    def _get_base_duration(self, task_type: str, complexity: int) -> int:
        """Get base duration for task type"""
        
        base = self.task_complexity.get(task_type, 500)
        
        # Adjust for complexity level
        # Complexity 5 = base, <5 = faster, >5 = slower
        if complexity < 5:
            complexity_factor = 0.5 + (complexity / 10.0)
        else:
            complexity_factor = 1.0 + ((complexity - 5) / 5.0)
        
        return int(base * complexity_factor)
    
    def _get_expertise_modifier(self, proficiency: float) -> float:
        """Get time multiplier based on expertise"""
        
        # Find closest proficiency level
        sorted_keys = sorted(self.expertise_modifiers.keys())
        
        for i, key in enumerate(sorted_keys):
            if proficiency <= key:
                return self.expertise_modifiers[key]
        
        # If proficiency > 1.0 (unusual), extrapolate
        return 0.3
    
    async def estimate_from_history(self, task_type: str) -> Optional[DurationEstimate]:
        """
        Estimate duration from historical Neo4j data
        
        Queries: similar tasks in graph + their execution times
        """
        
        if not self.neo4j_client:
            return None
        
        # Query similar tasks from Neo4j
        # MATCH (t:Task {task_type: 'api_implementation'})
        # WHERE t.status = 'completed'
        # RETURN AVG(t.actual_duration_ms), MIN(...), MAX(...)
        
        query = f"""
        MATCH (t:Task {{task_type: '{task_type}'}})
        WHERE t.status = 'completed' AND t.actual_duration_ms IS NOT NULL
        RETURN AVG(t.actual_duration_ms) as avg_duration,
               MIN(t.actual_duration_ms) as min_duration,
               MAX(t.actual_duration_ms) as max_duration,
               COUNT(t) as num_samples
        """
        
        try:
            results = await self.neo4j_client.execute_query(query)
            
            if results and results[0]:
                result = results[0]
                return DurationEstimate(
                    min_ms=int(result.get('min_duration', 50)),
                    expected_ms=int(result.get('avg_duration', 500)),
                    max_ms=int(result.get('max_duration', 1000)),
                    confidence=min(1.0, result.get('num_samples', 1) / 10.0),
                    reason=f"Historical data ({result.get('num_samples', 0)} samples)"
                )
        except Exception as e:
            logger.error(f"Failed to get historical estimate: {e}")
        
        return None
    
    def record_execution(self, task_id: str, actual_duration_ms: int):
        """Record actual execution time for learning"""
        
        if task_id not in self.execution_history:
            self.execution_history[task_id] = []
        
        self.execution_history[task_id].append(actual_duration_ms)
        logger.debug(f"Recorded execution: {task_id} = {actual_duration_ms}ms")


# =============================================================================
# AVAILABILITY PREDICTOR
# =============================================================================

class AgentAvailabilityPredictor:
    """
    Predicts agent availability using:
    1. Current workload
    2. Scheduled tasks
    3. Historical patterns
    4. Resource allocation
    """
    
    def __init__(self, neo4j_client=None):
        """Initialize predictor"""
        self.neo4j_client = neo4j_client
        
        # Track agent workload
        self.agent_workload: Dict[str, int] = {}
        self.scheduled_tasks: Dict[str, List[Tuple[int, int]]] = {}  # (start, end) tuples
        
        # Capacity limits
        self.agent_capacity = 10  # Max concurrent tasks
        self.task_slots = {
            'reflex': 5,      # Can do many reflex tasks
            'strategic': 2,   # Few strategic tasks
            'coupled': 3      # Medium load
        }
        
        logger.info("Agent Availability Predictor initialized")
    
    def predict_availability(self, agent_id: str,
                            current_time_ms: int = 0,
                            look_ahead_ms: int = 3600000) -> AvailabilityPrediction:
        """
        Predict when agent will be available
        
        Args:
            agent_id: Agent identifier
            current_time_ms: Current time (ms)
            look_ahead_ms: How far to look ahead (default: 1 hour)
            
        Returns:
            AvailabilityPrediction
        """
        
        # Get current load
        current_load = self.agent_workload.get(agent_id, 0)
        load_level = min(1.0, current_load / self.agent_capacity)
        
        # Check if available now
        available_now = current_load < self.agent_capacity
        
        # Find when next slot opens
        next_available_ms = current_time_ms
        
        if agent_id in self.scheduled_tasks:
            scheduled = sorted(self.scheduled_tasks[agent_id])
            if scheduled:
                # Next available is after last task
                last_end_ms = scheduled[-1][1]
                next_available_ms = max(current_time_ms, last_end_ms)
        
        # Confidence based on accuracy of prediction
        confidence = 0.8 if available_now else 0.6
        
        prediction = AvailabilityPrediction(
            agent_id=agent_id,
            available_now=available_now,
            next_available_ms=next_available_ms,
            load_level=load_level,
            confidence=confidence
        )
        
        logger.debug(
            f"Availability {agent_id}: "
            f"available_now={available_now}, "
            f"next_available_ms={next_available_ms}, "
            f"load={load_level:.1%}"
        )
        
        return prediction
    
    def add_task_to_schedule(self, agent_id: str, 
                            start_ms: int, end_ms: int):
        """Add task to agent's schedule"""
        
        if agent_id not in self.scheduled_tasks:
            self.scheduled_tasks[agent_id] = []
        
        self.scheduled_tasks[agent_id].append((start_ms, end_ms))
        self.agent_workload[agent_id] = self.agent_workload.get(agent_id, 0) + 1
    
    def remove_task_from_schedule(self, agent_id: str,
                                 start_ms: int, end_ms: int):
        """Remove task from agent's schedule"""
        
        if agent_id in self.scheduled_tasks:
            self.scheduled_tasks[agent_id].remove((start_ms, end_ms))
            self.agent_workload[agent_id] = max(0, self.agent_workload.get(agent_id, 1) - 1)
    
    def get_least_busy_agent(self, agents: List[str],
                            required_capacity: int = 1) -> Optional[str]:
        """Find least busy agent that has capacity"""
        
        best_agent = None
        min_load = float('inf')
        
        for agent_id in agents:
            load = self.agent_workload.get(agent_id, 0)
            
            # Check if has capacity
            if load + required_capacity <= self.agent_capacity:
                if load < min_load:
                    min_load = load
                    best_agent = agent_id
        
        return best_agent
    
    async def predict_from_neo4j(self, agent_id: str) -> Optional[AvailabilityPrediction]:
        """Predict availability from Neo4j task history"""
        
        if not self.neo4j_client:
            return None
        
        # Query: count completed tasks in last hour, get avg duration
        query = f"""
        MATCH (a:Agent {{agent_id: '{agent_id}'}})-[worked:WORKED_ON]->(t:Task)
        WHERE t.status = 'completed'
        RETURN COUNT(t) as completed_tasks,
               AVG(t.actual_duration_ms) as avg_duration
        """
        
        try:
            results = await self.neo4j_client.execute_query(query)
            
            if results and results[0]:
                result = results[0]
                # If agent completes quickly, they're more available
                avg_duration = result.get('avg_duration', 1000)
                confidence = min(1.0, avg_duration / 10000.0)
                
                return AvailabilityPrediction(
                    agent_id=agent_id,
                    available_now=True,  # Completed indicates not busy
                    next_available_ms=0,
                    load_level=0.5,
                    confidence=confidence
                )
        except Exception as e:
            logger.error(f"Failed to predict availability from Neo4j: {e}")
        
        return None


# =============================================================================
# CONFIDENCE CALCULATOR
# =============================================================================

class ConfidenceCalculator:
    """
    Calculate confidence levels for estimates
    
    Factors:
    - Historical data availability
    - Agent expertise
    - Task complexity
    - Environmental factors
    """
    
    @staticmethod
    def calculate_estimate_confidence(
        has_historical_data: bool,
        num_historical_samples: int,
        agent_proficiency: float,
        task_complexity: int) -> float:
        """
        Calculate confidence (0-1) for estimate
        
        Args:
            has_historical_data: Whether historical data exists
            num_historical_samples: Number of historical samples
            agent_proficiency: Agent expertise (0-1)
            task_complexity: Task complexity (1-10)
            
        Returns:
            Confidence score (0-1)
        """
        
        confidence = 0.5  # Base
        
        # Boost from historical data
        if has_historical_data:
            confidence += 0.2
            # More samples = higher confidence
            confidence += min(0.2, num_historical_samples / 50.0)
        
        # Boost from expertise
        confidence += agent_proficiency * 0.2
        
        # Reduce for high complexity
        if task_complexity > 8:
            confidence *= 0.8
        
        return min(1.0, confidence)
    
    @staticmethod
    def calculate_availability_confidence(
        current_workload_pct: float,
        has_scheduled_tasks: bool,
        agent_reliability: float) -> float:
        """
        Calculate confidence for availability prediction
        
        Args:
            current_workload_pct: Current workload (0-1)
            has_scheduled_tasks: Whether tasks are scheduled
            agent_reliability: Historical completion rate (0-1)
            
        Returns:
            Confidence score (0-1)
        """
        
        confidence = 0.7  # Base
        
        # High load = less confidence in prediction
        confidence -= current_workload_pct * 0.2
        
        # Scheduled tasks = more confidence
        if has_scheduled_tasks:
            confidence += 0.1
        
        # Agent reliability = more confidence
        confidence += agent_reliability * 0.2
        
        return max(0.2, min(1.0, confidence))


def get_estimator(neo4j_client=None) -> TaskDurationEstimator:
    """Factory for duration estimator"""
    return TaskDurationEstimator(neo4j_client)


def get_availability_predictor(neo4j_client=None) -> AgentAvailabilityPredictor:
    """Factory for availability predictor"""
    return AgentAvailabilityPredictor(neo4j_client)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("Task Estimator & Agent Predictor - Phase 3b Task 6")
    print("="*60)
    
    print("\nFeatures:")
    print("  ✓ Duration estimation (PERT method)")
    print("  ✓ Complexity heuristics")
    print("  ✓ Expertise-based adjustments")
    print("  ✓ Historical data learning")
    print("  ✓ Availability prediction")
    print("  ✓ Workload tracking")
    print("  ✓ Confidence calculation")
    
    print("\n✓ Estimator & Predictor module loaded")
