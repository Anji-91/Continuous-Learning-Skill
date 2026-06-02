#!/usr/bin/env python3
"""
Phase 3b: Task 7 - Adaptive Replanning

Monitors task execution vs predictions and dynamically replans when needed.
- Detects delays and failures
- Adjusts estimates
- Reschedules dependent tasks
- Learns from deviations
"""

import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


# =============================================================================
# EXECUTION MONITORING
# =============================================================================

class ExecutionStatus(Enum):
    """Task execution status"""
    PENDING = "pending"
    STARTED = "started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    DELAYED = "delayed"
    CANCELLED = "cancelled"


@dataclass
class ExecutionMetrics:
    """Metrics for task execution"""
    task_id: str
    agent_id: str
    planned_duration_ms: int
    actual_duration_ms: Optional[int] = None
    status: ExecutionStatus = ExecutionStatus.PENDING
    start_time_ms: Optional[int] = None
    end_time_ms: Optional[int] = None
    tokens_used: Optional[int] = None
    error_message: Optional[str] = None
    
    @property
    def deviation_ms(self) -> Optional[int]:
        """Deviation from plan (actual - planned)"""
        if self.actual_duration_ms is None:
            return None
        return self.actual_duration_ms - self.planned_duration_ms
    
    @property
    def deviation_pct(self) -> Optional[float]:
        """Deviation as percentage"""
        if self.deviation_ms is None or self.planned_duration_ms == 0:
            return None
        return (self.deviation_ms / self.planned_duration_ms) * 100.0
    
    @property
    def is_delayed(self) -> bool:
        """Whether task is delayed"""
        return self.deviation_ms is not None and self.deviation_ms > 0


# =============================================================================
# EXECUTION MONITOR
# =============================================================================

class ExecutionMonitor:
    """
    Monitor task execution vs plan
    
    Tracks:
    - Actual vs predicted duration
    - Agent performance
    - Failure patterns
    - Bottlenecks
    """
    
    def __init__(self):
        """Initialize monitor"""
        self.execution_metrics: Dict[str, ExecutionMetrics] = {}
        self.agent_performance: Dict[str, Dict] = {}
        
        logger.info("Execution Monitor initialized")
    
    def record_task_start(self, task_id: str, agent_id: str,
                         planned_duration_ms: int,
                         current_time_ms: int):
        """Record task start"""
        
        metrics = ExecutionMetrics(
            task_id=task_id,
            agent_id=agent_id,
            planned_duration_ms=planned_duration_ms,
            status=ExecutionStatus.STARTED,
            start_time_ms=current_time_ms
        )
        
        self.execution_metrics[task_id] = metrics
        logger.debug(f"Task started: {task_id} (planned {planned_duration_ms}ms)")
    
    def record_task_progress(self, task_id: str, progress_pct: int):
        """Record task progress (0-100)"""
        
        if task_id in self.execution_metrics:
            self.execution_metrics[task_id].status = ExecutionStatus.IN_PROGRESS
            logger.debug(f"Task progress: {task_id} at {progress_pct}%")
    
    def record_task_completion(self, task_id: str,
                              actual_duration_ms: int,
                              tokens_used: int,
                              current_time_ms: int,
                              success: bool = True):
        """Record task completion"""
        
        if task_id in self.execution_metrics:
            metrics = self.execution_metrics[task_id]
            metrics.actual_duration_ms = actual_duration_ms
            metrics.tokens_used = tokens_used
            metrics.end_time_ms = current_time_ms
            metrics.status = (ExecutionStatus.COMPLETED if success 
                             else ExecutionStatus.FAILED)
            
            # Track agent performance
            self._update_agent_performance(metrics)
            
            deviation = metrics.deviation_pct
            logger.info(
                f"Task completed: {task_id} "
                f"(planned {metrics.planned_duration_ms}ms, "
                f"actual {actual_duration_ms}ms, "
                f"deviation {deviation:+.1f}%)"
            )
    
    def record_task_delay(self, task_id: str, delay_reason: str):
        """Record task delay"""
        
        if task_id in self.execution_metrics:
            self.execution_metrics[task_id].status = ExecutionStatus.DELAYED
            logger.warning(f"Task delayed: {task_id} ({delay_reason})")
    
    def record_task_failure(self, task_id: str, error_message: str):
        """Record task failure"""
        
        if task_id in self.execution_metrics:
            metrics = self.execution_metrics[task_id]
            metrics.status = ExecutionStatus.FAILED
            metrics.error_message = error_message
            logger.error(f"Task failed: {task_id} ({error_message})")
    
    def _update_agent_performance(self, metrics: ExecutionMetrics):
        """Update agent performance statistics"""
        
        agent_id = metrics.agent_id
        
        if agent_id not in self.agent_performance:
            self.agent_performance[agent_id] = {
                'total_tasks': 0,
                'completed_tasks': 0,
                'failed_tasks': 0,
                'total_deviation_ms': 0,
                'total_tokens': 0,
                'avg_deviation_pct': 0.0,
                'reliability': 0.0
            }
        
        perf = self.agent_performance[agent_id]
        perf['total_tasks'] += 1
        
        if metrics.status == ExecutionStatus.COMPLETED:
            perf['completed_tasks'] += 1
            perf['total_deviation_ms'] += metrics.deviation_ms or 0
            perf['total_tokens'] += metrics.tokens_used or 0
        elif metrics.status == ExecutionStatus.FAILED:
            perf['failed_tasks'] += 1
        
        # Calculate metrics
        perf['reliability'] = (perf['completed_tasks'] / 
                              max(1, perf['total_tasks']))
        perf['avg_deviation_pct'] = (
            (perf['total_deviation_ms'] / 
             max(1, perf['completed_tasks'] * 1000)) * 100.0
        )
    
    def get_agent_metrics(self, agent_id: str) -> Dict:
        """Get agent performance metrics"""
        
        return self.agent_performance.get(agent_id, {})
    
    def get_critical_deviations(self, threshold_pct: float = 50.0) -> List[ExecutionMetrics]:
        """Get tasks with large deviations from plan"""
        
        critical = []
        
        for metrics in self.execution_metrics.values():
            if metrics.deviation_pct and abs(metrics.deviation_pct) > threshold_pct:
                critical.append(metrics)
        
        # Sort by deviation magnitude
        critical.sort(key=lambda m: abs(m.deviation_pct or 0), reverse=True)
        return critical
    
    def get_failure_patterns(self) -> Dict[str, int]:
        """Get failure patterns"""
        
        failure_patterns = {}
        
        for metrics in self.execution_metrics.values():
            if metrics.status == ExecutionStatus.FAILED and metrics.error_message:
                # Extract error type
                error_type = metrics.error_message.split(':')[0]
                failure_patterns[error_type] = failure_patterns.get(error_type, 0) + 1
        
        return failure_patterns


# =============================================================================
# REPLANNER
# =============================================================================

class AdaptiveReplanner:
    """
    Dynamically replans schedule based on actual execution
    
    Triggers:
    - Task takes significantly longer than predicted
    - Task fails and needs retry
    - Resource constraint becomes critical
    - Deadline at risk
    """
    
    def __init__(self, advanced_scheduler, estimator, monitor: ExecutionMonitor):
        """
        Initialize replanner
        
        Args:
            advanced_scheduler: AdvancedTaskScheduler instance
            estimator: TaskDurationEstimator instance
            monitor: ExecutionMonitor instance
        """
        self.scheduler = advanced_scheduler
        self.estimator = estimator
        self.monitor = monitor
        
        # Replan triggers
        self.delay_threshold_pct = 30.0  # Replan if >30% delay
        self.failure_threshold = 2        # Replan after 2 failures
        self.resource_pressure_threshold = 0.85  # Replan if >85% resource use
        
        # Replan history
        self.replan_history: List[Dict] = []
        
        logger.info("Adaptive Replanner initialized")
    
    def should_replan(self, schedule_state: Dict) -> Tuple[bool, str]:
        """
        Determine if replanning is needed
        
        Args:
            schedule_state: Current schedule state
            
        Returns:
            (should_replan: bool, reason: str)
        """
        
        # Check for critical deviations
        critical_deviations = self.monitor.get_critical_deviations(
            self.delay_threshold_pct
        )
        
        if critical_deviations:
            reason = (
                f"Critical deviations: {len(critical_deviations)} tasks "
                f">30% delayed"
            )
            return True, reason
        
        # Check for repeated failures
        failure_patterns = self.monitor.get_failure_patterns()
        
        for error_type, count in failure_patterns.items():
            if count >= self.failure_threshold:
                reason = f"Repeated failures ({error_type}): {count} occurrences"
                return True, reason
        
        # Check resource pressure
        total_tokens_used = sum(
            m.tokens_used or 0
            for m in self.monitor.execution_metrics.values()
            if m.status == ExecutionStatus.COMPLETED
        )
        
        total_tokens_planned = schedule_state.get('total_tokens_planned', 10000)
        resource_pressure = total_tokens_used / max(1, total_tokens_planned)
        
        if resource_pressure > self.resource_pressure_threshold:
            reason = f"Resource pressure: {resource_pressure:.1%} of budget used"
            return True, reason
        
        # Check deadline risk
        at_risk_tasks = self._find_deadline_at_risk_tasks(schedule_state)
        if at_risk_tasks:
            reason = f"{len(at_risk_tasks)} tasks at risk of missing deadline"
            return True, reason
        
        return False, "No replan needed"
    
    def _find_deadline_at_risk_tasks(self, schedule_state: Dict) -> List[str]:
        """Find tasks that might miss deadlines"""
        
        at_risk = []
        
        # Check each task's progress vs deadline
        for task_id, metrics in self.monitor.execution_metrics.items():
            # Get deadline from schedule
            deadline_ms = schedule_state.get('task_deadlines', {}).get(task_id)
            
            if not deadline_ms or metrics.status == ExecutionStatus.COMPLETED:
                continue
            
            # Estimate completion time
            if metrics.start_time_ms:
                elapsed = datetime.now().timestamp() * 1000 - metrics.start_time_ms
                # Add remaining time (use average deviation)
                avg_deviation = self.monitor.agent_performance.get(
                    metrics.agent_id, {}
                ).get('avg_deviation_pct', 0)
                
                remaining_ms = metrics.planned_duration_ms * (1 + avg_deviation / 100.0)
                estimated_completion = metrics.start_time_ms + elapsed + remaining_ms
                
                if estimated_completion > deadline_ms:
                    at_risk.append(task_id)
        
        return at_risk
    
    async def replan(self, current_schedule, project_state: Dict) -> 'Schedule':
        """
        Generate new schedule based on current execution state
        
        Args:
            current_schedule: Current schedule
            project_state: Current project state
            
        Returns:
            New optimized schedule
        """
        
        logger.info("Starting adaptive replan...")
        
        # Step 1: Update estimates based on actual data
        updated_estimates = self._update_estimates_from_execution()
        
        logger.info(f"Updated {len(updated_estimates)} task estimates")
        
        # Step 2: Get remaining tasks
        remaining_tasks = self._get_remaining_tasks(project_state)
        
        if not remaining_tasks:
            logger.info("All tasks completed, no replan needed")
            return current_schedule
        
        # Step 3: Generate new schedule for remaining tasks
        current_time_ms = int(datetime.now().timestamp() * 1000)
        
        new_schedule = await self.scheduler.generate_schedule(
            project_id=project_state.get('project_id'),
            tasks=remaining_tasks,
            agents=project_state.get('available_agents', []),
            start_time_ms=current_time_ms
        )
        
        # Step 4: Optimize for new constraints
        new_schedule = self.scheduler.optimize_schedule(
            new_schedule,
            objective="minimize_duration"
        )
        
        # Step 5: Log replan
        replan_entry = {
            'timestamp_ms': current_time_ms,
            'reason': 'critical_deviation',
            'num_tasks_remaining': len(remaining_tasks),
            'new_duration_ms': new_schedule.total_duration_ms,
            'old_duration_ms': current_schedule.total_duration_ms if current_schedule else 0,
            'adjustments': len(updated_estimates)
        }
        
        self.replan_history.append(replan_entry)
        
        logger.info(
            f"✓ Replan complete: "
            f"{len(remaining_tasks)} tasks remaining, "
            f"new duration {new_schedule.total_duration_ms}ms"
        )
        
        return new_schedule
    
    def _update_estimates_from_execution(self) -> Dict[str, int]:
        """Update task duration estimates from actual execution"""
        
        updated = {}
        
        for task_id, metrics in self.monitor.execution_metrics.items():
            if metrics.actual_duration_ms and metrics.status == ExecutionStatus.COMPLETED:
                # Use actual as better estimate
                old_estimate = self.estimator.task_estimates.get(task_id)
                
                # Weight: 60% actual, 40% old estimate
                if old_estimate:
                    new_estimate = int(
                        metrics.actual_duration_ms * 0.6 + old_estimate * 0.4
                    )
                else:
                    new_estimate = metrics.actual_duration_ms
                
                self.estimator.task_estimates[task_id] = new_estimate
                updated[task_id] = new_estimate
        
        return updated
    
    def _get_remaining_tasks(self, project_state: Dict) -> Dict[str, Dict]:
        """Get tasks that haven't completed yet"""
        
        remaining = {}
        
        all_tasks = project_state.get('tasks', {})
        
        for task_id, task_info in all_tasks.items():
            metrics = self.monitor.execution_metrics.get(task_id)
            
            # Include if not completed or failed
            if not metrics or metrics.status not in [
                ExecutionStatus.COMPLETED,
                ExecutionStatus.FAILED
            ]:
                remaining[task_id] = task_info
        
        return remaining
    
    def get_replan_statistics(self) -> Dict:
        """Get replanning statistics"""
        
        return {
            'num_replans': len(self.replan_history),
            'history': self.replan_history,
            'replan_frequency': len(self.replan_history) / max(1, 
                len(self.monitor.execution_metrics))
        }
    
    async def handle_task_failure(self, task_id: str, error: str,
                                  max_retries: int = 3) -> bool:
        """
        Handle task failure and decide on retry
        
        Returns:
            True if should retry, False if should skip
        """
        
        metrics = self.monitor.execution_metrics.get(task_id)
        
        if not metrics:
            return False
        
        # Count retries
        retry_count = sum(
            1 for m in self.monitor.execution_metrics.values()
            if m.task_id == task_id and m.status == ExecutionStatus.FAILED
        )
        
        if retry_count < max_retries:
            logger.warning(f"Retrying {task_id} (attempt {retry_count + 1})")
            return True
        else:
            logger.error(f"Max retries exceeded for {task_id}, marking failed")
            return False


def get_replanner(scheduler, estimator, monitor: ExecutionMonitor) -> AdaptiveReplanner:
    """Factory for replanner"""
    return AdaptiveReplanner(scheduler, estimator, monitor)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("Adaptive Replanning - Phase 3b Task 7")
    print("="*60)
    
    print("\nFeatures:")
    print("  ✓ Execution monitoring")
    print("  ✓ Deviation detection")
    print("  ✓ Failure pattern analysis")
    print("  ✓ Deadline risk prediction")
    print("  ✓ Adaptive replanning")
    print("  ✓ Estimate refinement")
    print("  ✓ Resource pressure monitoring")
    
    print("\n✓ Adaptive Replanner module loaded")
