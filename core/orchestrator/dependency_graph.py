"""
Dependency Graph System
Manages task decomposition, prerequisites, and critical path analysis.
Enables parallel execution optimization and bottleneck detection.
"""

import logging
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime
import asyncio

logger = logging.getLogger("cos.orchestrator.dependency_graph")


@dataclass
class Task:
    """Represents a task in the dependency graph."""
    task_id: str
    task_type: str
    description: str
    required_domains: List[str] = field(default_factory=list)
    estimated_tokens: int = 500
    estimated_duration_ms: int = 1000
    priority: int = 5  # 1-10, higher = more critical
    blocking_tasks: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    assigned_agent_id: Optional[str] = None
    status: str = "pending"  # pending, blocked, assigned, executing, completed, failed
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: Optional[str] = None


class DependencyGraph:
    """
    Manages task decomposition into DAG (Directed Acyclic Graph).
    Tracks prerequisites, criticality paths, and execution optimization.
    """
    
    def __init__(self):
        """Initialize dependency graph."""
        self.tasks: Dict[str, Task] = {}
        self.adjacency_list: Dict[str, List[str]] = {}  # task_id -> list of dependent task_ids
        self.reverse_adjacency: Dict[str, List[str]] = {}  # task_id -> list of prerequisite task_ids
        logger.info("DependencyGraph initialized")
    
    def add_task(self, task: Task) -> bool:
        """
        Add a task to the graph.
        
        Args:
            task: Task object
        
        Returns:
            True if successful
        """
        if task.task_id in self.tasks:
            logger.warning(f"Task {task.task_id} already exists")
            return False
        
        self.tasks[task.task_id] = task
        self.adjacency_list[task.task_id] = []
        self.reverse_adjacency[task.task_id] = []
        
        logger.debug(f"Added task: {task.task_id} ({task.task_type})")
        return True
    
    def add_dependency(self, task_id: str, depends_on: str) -> bool:
        """
        Add a dependency relationship: task_id depends on depends_on.
        
        Args:
            task_id: Task that has the dependency
            depends_on: Task that must complete first
        
        Returns:
            True if successful, False if would create cycle
        """
        if task_id not in self.tasks or depends_on not in self.tasks:
            logger.error(f"Task not found: {task_id} or {depends_on}")
            return False
        
        # Check for cycles
        if self._would_create_cycle(task_id, depends_on):
            logger.error(f"Adding dependency {task_id} -> {depends_on} would create cycle")
            return False
        
        # Add dependency
        if depends_on not in self.adjacency_list[task_id]:
            self.adjacency_list[task_id].append(depends_on)
        
        if task_id not in self.reverse_adjacency[depends_on]:
            self.reverse_adjacency[depends_on].append(task_id)
        
        # Update task metadata
        if depends_on not in self.tasks[task_id].dependencies:
            self.tasks[task_id].dependencies.append(depends_on)
        
        if task_id not in self.tasks[depends_on].blocking_tasks:
            self.tasks[depends_on].blocking_tasks.append(task_id)
        
        logger.debug(f"Added dependency: {task_id} depends on {depends_on}")
        return True
    
    def get_critical_path(self) -> List[str]:
        """
        Calculate and return the critical path (longest path through graph).
        
        Returns:
            List of task IDs in critical path
        """
        # Find all source nodes (tasks with no dependencies)
        sources = [tid for tid, task in self.tasks.items() if not task.dependencies]
        
        if not sources:
            logger.warning("No source tasks found in graph")
            return []
        
        # Calculate longest path using DFS with memoization
        memo = {}
        max_path = []
        
        for source in sources:
            path = self._longest_path(source, memo)
            if len(path) > len(max_path):
                max_path = path
        
        logger.debug(f"Critical path: {' -> '.join(max_path)} (length={len(max_path)})")
        return max_path
    
    def get_bottlenecks(self) -> List[Tuple[str, int]]:
        """
        Identify bottleneck tasks (high criticality, many dependents).
        
        Returns:
            List of (task_id, criticality_score) tuples, sorted by criticality
        """
        bottlenecks = []
        critical_path = self.get_critical_path()
        critical_set = set(critical_path)
        
        for task_id, task in self.tasks.items():
            # Criticality score based on:
            # - Is on critical path (highest weight)
            # - Number of tasks blocked by this
            # - Task priority
            criticality = 0
            
            if task_id in critical_set:
                criticality += 100  # Very high if on critical path
            
            criticality += len(task.blocking_tasks) * 10  # Each dependent adds weight
            criticality += task.priority * 5  # Priority matters
            criticality += task.estimated_duration_ms // 100  # Longer tasks are more critical
            
            if criticality > 0:
                bottlenecks.append((task_id, criticality))
        
        # Sort by criticality
        bottlenecks.sort(key=lambda x: x[1], reverse=True)
        return bottlenecks
    
    def get_executable_tasks(self) -> List[str]:
        """
        Get list of tasks that can be executed now (all dependencies met).
        
        Returns:
            List of task IDs ready for execution
        """
        executable = []
        
        for task_id, task in self.tasks.items():
            if task.status not in ["pending", "blocked"]:
                continue  # Already executing, completed, or failed
            
            # Check if all dependencies are completed
            all_deps_complete = all(
                self.tasks[dep_id].status == "completed"
                for dep_id in task.dependencies
            )
            
            if all_deps_complete and not task.dependencies:
                # No dependencies and pending
                executable.append(task_id)
            elif all_deps_complete:
                # All dependencies met
                executable.append(task_id)
                task.status = "assigned"
        
        return executable
    
    def get_parallel_clusters(self) -> List[List[str]]:
        """
        Identify groups of tasks that can run in parallel.
        
        Returns:
            List of task clusters that don't depend on each other
        """
        clusters = []
        assigned = set()
        
        # Sort tasks by dependency count (fewer dependencies first)
        sorted_tasks = sorted(
            self.tasks.items(),
            key=lambda x: len(x[1].dependencies)
        )
        
        for task_id, task in sorted_tasks:
            if task_id in assigned:
                continue
            
            cluster = [task_id]
            assigned.add(task_id)
            
            # Find other tasks that can run in parallel
            for other_id, other_task in sorted_tasks:
                if other_id in assigned:
                    continue
                
                # Can run in parallel if no dependency relationship
                if not self._has_path(task_id, other_id) and not self._has_path(other_id, task_id):
                    cluster.append(other_id)
                    assigned.add(other_id)
            
            if cluster:
                clusters.append(cluster)
        
        logger.debug(f"Found {len(clusters)} parallel clusters")
        return clusters
    
    def get_estimated_execution_time(self) -> int:
        """
        Estimate total execution time if executed with optimal parallelism.
        
        Returns:
            Estimated time in milliseconds
        """
        clusters = self.get_parallel_clusters()
        total_time = 0
        
        for cluster in clusters:
            # Each cluster executes in parallel, so time = max task in cluster
            cluster_time = max(
                self.tasks[task_id].estimated_duration_ms
                for task_id in cluster
            )
            total_time += cluster_time
        
        return total_time
    
    def update_task_status(self, task_id: str, new_status: str, agent_id: Optional[str] = None) -> bool:
        """
        Update task status (pending -> assigned -> executing -> completed/failed).
        
        Args:
            task_id: Task identifier
            new_status: New status (pending, assigned, executing, completed, failed)
            agent_id: Assigned agent (optional)
        
        Returns:
            True if successful
        """
        if task_id not in self.tasks:
            logger.error(f"Task not found: {task_id}")
            return False
        
        task = self.tasks[task_id]
        old_status = task.status
        task.status = new_status
        
        if agent_id:
            task.assigned_agent_id = agent_id
        
        if new_status == "completed":
            task.completed_at = datetime.now().isoformat()
        
        logger.debug(f"Task {task_id} status: {old_status} -> {new_status}")
        return True
    
    def get_graph_summary(self) -> Dict:
        """
        Get summary statistics about the graph.
        
        Returns:
            Dict with counts, critical path, bottlenecks, etc.
        """
        critical_path = self.get_critical_path()
        bottlenecks = self.get_bottlenecks()
        clusters = self.get_parallel_clusters()
        
        status_counts = {}
        for task in self.tasks.values():
            status_counts[task.status] = status_counts.get(task.status, 0) + 1
        
        return {
            'total_tasks': len(self.tasks),
            'status_breakdown': status_counts,
            'critical_path_length': len(critical_path),
            'critical_path': critical_path,
            'bottleneck_tasks': bottlenecks[:3],  # Top 3
            'parallel_clusters': len(clusters),
            'estimated_execution_ms': self.get_estimated_execution_time(),
            'tasks_ready': len(self.get_executable_tasks())
        }
    
    def to_dict(self) -> Dict:
        """Serialize graph to dictionary."""
        return {
            'tasks': {tid: {
                'task_id': t.task_id,
                'task_type': t.task_type,
                'description': t.description,
                'required_domains': t.required_domains,
                'estimated_tokens': t.estimated_tokens,
                'estimated_duration_ms': t.estimated_duration_ms,
                'priority': t.priority,
                'dependencies': t.dependencies,
                'blocking_tasks': t.blocking_tasks,
                'assigned_agent_id': t.assigned_agent_id,
                'status': t.status
            } for tid, t in self.tasks.items()},
            'summary': self.get_graph_summary()
        }
    
    # ============ Private Helper Methods ============
    
    def _would_create_cycle(self, task_id: str, depends_on: str) -> bool:
        """Check if adding dependency would create a cycle."""
        # DFS from depends_on to see if we reach task_id
        visited = set()
        
        def has_path(current, target):
            if current == target:
                return True
            if current in visited:
                return False
            visited.add(current)
            
            for neighbor in self.adjacency_list.get(current, []):
                if has_path(neighbor, target):
                    return True
            return False
        
        return has_path(depends_on, task_id)
    
    def _has_path(self, start: str, end: str) -> bool:
        """Check if there's a path from start to end."""
        visited = set()
        
        def dfs(current):
            if current == end:
                return True
            if current in visited:
                return False
            visited.add(current)
            
            for neighbor in self.adjacency_list.get(current, []):
                if dfs(neighbor):
                    return True
            return False
        
        return dfs(start)
    
    def _longest_path(self, node: str, memo: Dict) -> List[str]:
        """Calculate longest path from node using memoization."""
        if node in memo:
            return memo[node]
        
        dependents = self.reverse_adjacency.get(node, [])
        
        if not dependents:
            # Leaf node
            longest = [node]
        else:
            # Find longest path through dependents
            longest = [node]
            
            for dependent in dependents:
                path = self._longest_path(dependent, memo)
                if len(path) + 1 > len(longest):
                    longest = [node] + path
        
        memo[node] = longest
        return longest
