"""
ProjectManager Agent
Manages multi-task workflows, tracks progress, handles dependencies, and assigns tasks.
Implements hybrid project management: Neo4j storage + agent orchestration.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid
from core.orchestrator.dependency_graph import DependencyGraph, Task

logger = logging.getLogger("cos.agents.project_manager")


class Project:
    """Represents a project with multiple tasks and dependencies."""
    
    def __init__(self, project_id: str, name: str, description: str):
        """
        Initialize a project.
        
        Args:
            project_id: Unique project identifier
            name: Project name
            description: Project description
        """
        self.project_id = project_id
        self.name = name
        self.description = description
        self.created_at = datetime.now().isoformat()
        
        self.tasks: Dict[str, Task] = {}
        self.status = "pending"  # pending, active, paused, completed, failed
        self.priority = 5  # 1-10
        self.progress_pct = 0
        
        self.dependency_graph = DependencyGraph()
        self.assigned_agents: Dict[str, str] = {}  # task_id -> agent_id
        self.task_results: Dict[str, Dict] = {}  # task_id -> result
        
        logger.info(f"Created project {project_id}: {name}")
    
    def add_task(self, task: Task) -> bool:
        """Add a task to the project."""
        if task.task_id in self.tasks:
            return False
        
        self.tasks[task.task_id] = task
        return self.dependency_graph.add_task(task)
    
    def add_task_dependency(self, task_id: str, depends_on: str) -> bool:
        """Add dependency between tasks."""
        return self.dependency_graph.add_dependency(task_id, depends_on)
    
    def get_progress(self) -> Dict:
        """Get project progress."""
        if not self.tasks:
            return {'total': 0, 'completed': 0, 'progress_pct': 0}
        
        completed = sum(1 for t in self.tasks.values() if t.status == 'completed')
        failed = sum(1 for t in self.tasks.values() if t.status == 'failed')
        total = len(self.tasks)
        
        self.progress_pct = (completed / total * 100) if total > 0 else 0
        
        # Determine overall status
        if failed > 0 and completed == 0:
            self.status = 'failed'
        elif completed == total:
            self.status = 'completed'
        elif completed > 0:
            self.status = 'active'
        
        return {
            'total': total,
            'completed': completed,
            'failed': failed,
            'pending': total - completed - failed,
            'progress_pct': self.progress_pct,
            'status': self.status
        }


class ProjectManager:
    """
    Manages project execution lifecycle.
    Responsible for: decomposition, task assignment, progress tracking, adaptation.
    """
    
    def __init__(self, meta_orchestrator=None, memory_manager=None):
        """
        Initialize ProjectManager.
        
        Args:
            meta_orchestrator: Reference to MetaOrchestrator for task routing
            memory_manager: Reference to MemoryManager for persistence
        """
        self.meta_orchestrator = meta_orchestrator
        self.memory_manager = memory_manager
        
        self.projects: Dict[str, Project] = {}
        self.project_history: List[Dict] = []
        
        logger.info("ProjectManager initialized")
    
    async def create_project(self, name: str, description: str,
                            intent: str) -> Optional[Project]:
        """
        Create a new project and decompose intent into tasks.
        
        Args:
            name: Project name
            description: Project description
            intent: User intent describing what to build
        
        Returns:
            Project object or None if creation failed
        """
        try:
            project_id = f"proj_{uuid.uuid4().hex[:8]}"
            project = Project(project_id, name, description)
            
            # Decompose intent into tasks (would use PLANNER agent in real system)
            tasks = await self._decompose_intent(intent)
            
            # Add tasks to project
            for task in tasks:
                project.add_task(task)
            
            # Add dependencies (would come from PLANNER decomposition)
            await self._add_dependencies(project, tasks)
            
            # Store project
            self.projects[project_id] = project
            
            logger.info(f"Created project {project_id} with {len(tasks)} tasks")
            return project
        
        except Exception as e:
            logger.error(f"Failed to create project: {e}")
            return None
    
    async def assign_tasks_to_agents(self, project_id: str,
                                    agent_registry: Dict[str, Any]) -> Dict[str, str]:
        """
        Assign all tasks in a project to suitable agents.
        Uses task bidding system for fair assignment.
        
        Args:
            project_id: Project identifier
            agent_registry: Dict[agent_id -> agent_object]
        
        Returns:
            Dict[task_id -> agent_id] assignments
        """
        if project_id not in self.projects:
            logger.error(f"Project not found: {project_id}")
            return {}
        
        project = self.projects[project_id]
        assignments = {}
        
        # Get executable tasks (dependencies met)
        executable_tasks = project.dependency_graph.get_executable_tasks()
        
        logger.info(f"Assigning {len(executable_tasks)} tasks for project {project_id}")
        
        for task_id in executable_tasks:
            task = project.tasks[task_id]
            
            # Use task bidding to assign
            if self.meta_orchestrator:
                winning_agent = await self._bid_for_task(task, agent_registry)
                
                if winning_agent:
                    assignments[task_id] = winning_agent
                    project.assigned_agents[task_id] = winning_agent
                    task.assigned_agent_id = winning_agent
                    task.status = 'assigned'
                    
                    logger.debug(f"Assigned {task_id} to agent {winning_agent}")
        
        return assignments
    
    async def track_progress(self, project_id: str) -> Dict:
        """
        Track and report project progress.
        
        Args:
            project_id: Project identifier
        
        Returns:
            Progress report
        """
        if project_id not in self.projects:
            return {'error': 'project_not_found'}
        
        project = self.projects[project_id]
        progress = project.get_progress()
        
        # Check for blockers
        blockers = []
        for task_id, task in project.tasks.items():
            if task.status == 'failed':
                blockers.append({
                    'task_id': task_id,
                    'task_type': task.task_type,
                    'assigned_agent': project.assigned_agents.get(task_id),
                    'reason': 'task_failed'
                })
        
        report = {
            'project_id': project_id,
            'project_name': project.name,
            'progress': progress,
            'blockers': blockers,
            'critical_path': project.dependency_graph.get_critical_path(),
            'estimated_completion_ms': project.dependency_graph.get_estimated_execution_time(),
            'bottlenecks': project.dependency_graph.get_bottlenecks()[:3]
        }
        
        return report
    
    async def adapt_workflow(self, project_id: str, failed_task_id: str) -> bool:
        """
        Adapt workflow when a task fails (replan, reassign, etc.).
        
        Args:
            project_id: Project identifier
            failed_task_id: Task that failed
        
        Returns:
            True if adaptation successful
        """
        if project_id not in self.projects:
            return False
        
        project = self.projects[project_id]
        
        if failed_task_id not in project.tasks:
            return False
        
        task = project.tasks[failed_task_id]
        task.status = 'failed'
        
        logger.warning(f"Task {failed_task_id} failed in project {project_id}, adapting workflow")
        
        # Get dependent tasks
        dependent_tasks = project.dependency_graph.reverse_adjacency.get(failed_task_id, [])
        
        # Mark dependents as blocked
        for dep_id in dependent_tasks:
            project.tasks[dep_id].status = 'blocked'
        
        # Attempt to reassign failed task
        # In real system: escalate to human or retry with different agent
        
        return True
    
    async def complete_project(self, project_id: str) -> bool:
        """Mark project as completed."""
        if project_id not in self.projects:
            return False
        
        project = self.projects[project_id]
        progress = project.get_progress()
        
        if progress['failed'] == 0 and progress['completed'] == progress['total']:
            project.status = 'completed'
            
            # Record in history
            self.project_history.append({
                'project_id': project_id,
                'project_name': project.name,
                'completed_at': datetime.now().isoformat(),
                'status': 'completed',
                'task_count': progress['total']
            })
            
            logger.info(f"Project {project_id} completed successfully")
            return True
        
        return False
    
    def get_projects_summary(self) -> List[Dict]:
        """Get summary of all projects."""
        summaries = []
        
        for project_id, project in self.projects.items():
            progress = project.get_progress()
            summaries.append({
                'project_id': project_id,
                'project_name': project.name,
                'status': project.status,
                'progress_pct': progress['progress_pct'],
                'tasks_completed': progress['completed'],
                'tasks_total': progress['total'],
                'created_at': project.created_at
            })
        
        return summaries
    
    # ============ Private Methods ============
    
    async def _decompose_intent(self, intent: str) -> List[Task]:
        """
        Decompose user intent into tasks.
        (Would use PLANNER agent in real system)
        """
        # Mock: return 3 generic tasks
        tasks = [
            Task(
                task_id=f"task_{uuid.uuid4().hex[:4]}",
                task_type="planning",
                description="Plan the approach",
                required_domains=["planning"],
                estimated_tokens=1000,
                estimated_duration_ms=2000
            ),
            Task(
                task_id=f"task_{uuid.uuid4().hex[:4]}",
                task_type="execution",
                description="Execute the plan",
                required_domains=["coding"],
                estimated_tokens=3000,
                estimated_duration_ms=5000
            ),
            Task(
                task_id=f"task_{uuid.uuid4().hex[:4]}",
                task_type="verification",
                description="Verify the result",
                required_domains=["testing"],
                estimated_tokens=1500,
                estimated_duration_ms=2000
            )
        ]
        
        return tasks
    
    async def _add_dependencies(self, project: Project, tasks: List[Task]):
        """
        Add task dependencies based on task types.
        (Simplified; real system would infer from decomposition)
        """
        if len(tasks) >= 2:
            # Execution depends on planning
            project.add_task_dependency(tasks[1].task_id, tasks[0].task_id)
        
        if len(tasks) >= 3:
            # Verification depends on execution
            project.add_task_dependency(tasks[2].task_id, tasks[1].task_id)
    
    async def _bid_for_task(self, task: Task,
                           agent_registry: Dict[str, Any]) -> Optional[str]:
        """
        Use task bidding to assign task to best agent.
        """
        from core.orchestrator.task_bidder import get_task_bidder
        
        bidder = get_task_bidder()
        bids = []
        
        task_intent = {
            'task_type': task.task_type,
            'domain': task.required_domains[0] if task.required_domains else 'general',
            'complexity': (task.estimated_tokens // 500)  # Rough estimate
        }
        
        # Collect bids
        for agent_id, agent in agent_registry.items():
            if not hasattr(agent, 'profile'):
                continue
            
            bid = bidder.calculate_bid(agent_id, agent.profile, task_intent)
            bids.append(bid)
        
        if not bids:
            return None
        
        # Select winner
        winning_agent_id, _ = bidder.select_winning_agent(bids)
        return winning_agent_id


# Global singleton
_project_manager_instance: Optional[ProjectManager] = None


def get_project_manager(meta_orchestrator=None,
                       memory_manager=None) -> ProjectManager:
    """Get or create global ProjectManager instance."""
    global _project_manager_instance
    if _project_manager_instance is None:
        _project_manager_instance = ProjectManager(meta_orchestrator, memory_manager)
    return _project_manager_instance
