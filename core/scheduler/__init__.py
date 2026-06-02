#!/usr/bin/env python3
"""
Phase 3b: Advanced Task Scheduler Module

Sophisticated scheduling system with:
- Constraint satisfaction (CSP)
- Critical path analysis
- Duration estimation
- Agent availability prediction
- Adaptive replanning

Modules:
- advanced_scheduler.py: CSP-based scheduler
- estimators.py: Duration & availability estimation
- replanner.py: Adaptive execution-based replanning

Usage:
    from core.scheduler import AdvancedTaskScheduler, get_advanced_scheduler
    
    scheduler = get_advanced_scheduler(neo4j_client)
    
    # Add constraints
    scheduler.add_deadline_constraint("task_001", deadline_ms)
    scheduler.add_dependency_constraint("task_001", "task_002")
    scheduler.add_expertise_constraint("task_001", "Python")
    
    # Generate schedule
    schedule = await scheduler.generate_schedule(
        project_id="proj_001",
        tasks={...},
        agents=[...],
        start_time_ms=0
    )
    
    # Optimize
    schedule = scheduler.optimize_schedule(schedule, objective="minimize_duration")
    
    # Get statistics
    stats = scheduler.get_schedule_stats(schedule)
"""

from .advanced_scheduler import (
    AdvancedTaskScheduler,
    get_advanced_scheduler,
    ConstraintType,
    SchedulingConstraint,
    TaskScheduleEntry,
    Schedule,
    ExecutionStatus,
)

from .estimators import (
    TaskDurationEstimator,
    AgentAvailabilityPredictor,
    ConfidenceCalculator,
    DurationEstimate,
    AvailabilityPrediction,
    get_estimator,
    get_availability_predictor,
)

from .replanner import (
    AdaptiveReplanner,
    ExecutionMonitor,
    ExecutionMetrics,
    get_replanner,
)

__all__ = [
    # Advanced Scheduler
    'AdvancedTaskScheduler',
    'get_advanced_scheduler',
    'ConstraintType',
    'SchedulingConstraint',
    'TaskScheduleEntry',
    'Schedule',
    
    # Estimators
    'TaskDurationEstimator',
    'AgentAvailabilityPredictor',
    'ConfidenceCalculator',
    'DurationEstimate',
    'AvailabilityPrediction',
    'get_estimator',
    'get_availability_predictor',
    
    # Replanner
    'AdaptiveReplanner',
    'ExecutionMonitor',
    'ExecutionMetrics',
    'ExecutionStatus',
    'get_replanner',
]

__version__ = "3.1.0"
__description__ = "Advanced Task Scheduling System for COS Phase 3b"
