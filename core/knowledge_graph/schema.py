#!/usr/bin/env python3
"""
Phase 3: Task 1 - Neo4j Knowledge Graph Schema

Defines the complete knowledge graph structure:
- Node types (Agent, ExpertiseDomain, Pattern, Strategy, Task, Project)
- Relationship types with properties
- Constraints and indexes
- Schema initialization
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from enum import Enum

logger = logging.getLogger(__name__)


# =============================================================================
# NODE TYPE DEFINITIONS
# =============================================================================

class NodeType(Enum):
    """Graph node types"""
    AGENT = "Agent"
    EXPERTISE_DOMAIN = "ExpertiseDomain"
    PATTERN = "Pattern"
    STRATEGY = "Strategy"
    TASK = "Task"
    PROJECT = "Project"
    TEAM = "Team"


class RelationType(Enum):
    """Graph relationship types"""
    # Agent relationships
    SPECIALIZES_IN = "SPECIALIZES_IN"
    LEARNED = "LEARNED"
    PREFERS = "PREFERS"
    COLLABORATED_WITH = "COLLABORATED_WITH"
    TEACHES = "TEACHES"
    MEMBER_OF = "MEMBER_OF"
    
    # Task relationships
    REQUIRES = "REQUIRES"
    DEPENDS_ON = "DEPENDS_ON"
    COMPLEMENTS = "COMPLEMENTS"
    
    # Work relationships
    CREATED = "CREATED"
    WORKED_ON = "WORKED_ON"
    COMPLETED = "COMPLETED"
    SOLVED_WITH = "SOLVED_WITH"


# =============================================================================
# NODE DEFINITIONS
# =============================================================================

@dataclass
class AgentNode:
    """Agent node in knowledge graph"""
    agent_id: str
    agent_type: str  # coder, critic, observer, etc.
    trust_score: float = 0.5
    created_at: str = None
    current_load: float = 0.0  # 0-1
    success_rate: float = 0.5
    token_budget: int = 4096
    total_tasks: int = 0
    total_successes: int = 0
    total_failures: int = 0
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        """Convert to Cypher property dict"""
        return {
            'agent_id': self.agent_id,
            'agent_type': self.agent_type,
            'trust_score': self.trust_score,
            'created_at': self.created_at,
            'current_load': self.current_load,
            'success_rate': self.success_rate,
            'token_budget': self.token_budget,
            'total_tasks': self.total_tasks,
            'total_successes': self.total_successes,
            'total_failures': self.total_failures
        }


@dataclass
class ExpertiseDomainNode:
    """Expertise domain node"""
    domain_id: str
    domain_name: str
    description: str = ""
    created_at: str = None
    avg_proficiency: float = 0.5  # Average across agents
    success_rate: float = 0.5
    num_agents_specializing: int = 0
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'domain_id': self.domain_id,
            'domain_name': self.domain_name,
            'description': self.description,
            'created_at': self.created_at,
            'avg_proficiency': self.avg_proficiency,
            'success_rate': self.success_rate,
            'num_agents_specializing': self.num_agents_specializing
        }


@dataclass
class PatternNode:
    """Pattern node (cached successful solution)"""
    pattern_id: str
    category: str
    confidence: float  # 0-1, how confident is this pattern
    success_rate: float  # How often does it work
    applicability_domains: List[str]  # Which domains
    extraction_date: str = None
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    average_tokens: int = 50
    average_duration_ms: int = 100
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'pattern_id': self.pattern_id,
            'category': self.category,
            'confidence': self.confidence,
            'success_rate': self.success_rate,
            'applicability_domains': self.applicability_domains,
            'extraction_date': self.extraction_date,
            'usage_count': self.usage_count,
            'success_count': self.success_count,
            'failure_count': self.failure_count,
            'average_tokens': self.average_tokens,
            'average_duration_ms': self.average_duration_ms
        }


@dataclass
class StrategyNode:
    """Execution strategy node"""
    strategy_id: str
    strategy_name: str  # reflex, strategic, coupled, hybrid
    description: str = ""
    domain_applicable: List[str] = None
    success_rate: float = 0.5
    avg_duration_ms: int = 1000
    token_cost: int = 600
    created_at: str = None
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'strategy_id': self.strategy_id,
            'strategy_name': self.strategy_name,
            'description': self.description,
            'domain_applicable': self.domain_applicable or [],
            'success_rate': self.success_rate,
            'avg_duration_ms': self.avg_duration_ms,
            'token_cost': self.token_cost,
            'created_at': self.created_at
        }


@dataclass
class TaskNode:
    """Task node"""
    task_id: str
    task_type: str
    description: str = ""
    priority: int = 5  # 1-10
    status: str = "pending"  # pending, assigned, executing, completed, failed
    estimated_duration_ms: int = 1000
    deadline_at: str = None
    created_at: str = None
    assigned_agent: str = None
    actual_duration_ms: int = None
    tokens_used: int = None
    result: str = None  # success, failure, partial
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'task_id': self.task_id,
            'task_type': self.task_type,
            'description': self.description,
            'priority': self.priority,
            'status': self.status,
            'estimated_duration_ms': self.estimated_duration_ms,
            'deadline_at': self.deadline_at,
            'created_at': self.created_at,
            'assigned_agent': self.assigned_agent,
            'actual_duration_ms': self.actual_duration_ms,
            'tokens_used': self.tokens_used,
            'result': self.result
        }


@dataclass
class ProjectNode:
    """Project node"""
    project_id: str
    project_name: str
    description: str = ""
    status: str = "pending"  # pending, active, paused, completed, failed
    created_at: str = None
    completed_at: str = None
    priority: int = 5
    deadline_at: str = None
    num_tasks: int = 0
    tasks_completed: int = 0
    success_rate: float = 0.0
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'project_id': self.project_id,
            'project_name': self.project_name,
            'description': self.description,
            'status': self.status,
            'created_at': self.created_at,
            'completed_at': self.completed_at,
            'priority': self.priority,
            'deadline_at': self.deadline_at,
            'num_tasks': self.num_tasks,
            'tasks_completed': self.tasks_completed,
            'success_rate': self.success_rate
        }


@dataclass
class TeamNode:
    """Team node (group of agents)"""
    team_id: str
    team_name: str
    description: str = ""
    created_at: str = None
    num_agents: int = 0
    avg_trust_score: float = 0.5
    specialties: List[str] = None
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'team_id': self.team_id,
            'team_name': self.team_name,
            'description': self.description,
            'created_at': self.created_at,
            'num_agents': self.num_agents,
            'avg_trust_score': self.avg_trust_score,
            'specialties': self.specialties or []
        }


# =============================================================================
# RELATIONSHIP DEFINITIONS
# =============================================================================

@dataclass
class SpecializesInRelation:
    """Agent SPECIALIZES_IN ExpertiseDomain"""
    agent_id: str
    domain_name: str
    proficiency: float  # 0-1
    success_count: int = 0
    failure_count: int = 0
    last_updated: str = None
    confidence: float = 0.5
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'proficiency': self.proficiency,
            'success_count': self.success_count,
            'failure_count': self.failure_count,
            'last_updated': self.last_updated,
            'confidence': self.confidence
        }


@dataclass
class LearnedRelation:
    """Agent LEARNED Pattern"""
    agent_id: str
    pattern_id: str
    extraction_date: str = None
    confidence: float = 0.5
    success_count: int = 0
    application_count: int = 0
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'extraction_date': self.extraction_date,
            'confidence': self.confidence,
            'success_count': self.success_count,
            'application_count': self.application_count
        }


@dataclass
class PrefersRelation:
    """Agent PREFERS Strategy"""
    agent_id: str
    strategy_id: str
    success_rate: float = 0.5
    usage_count: int = 0
    last_used: str = None
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'success_rate': self.success_rate,
            'usage_count': self.usage_count,
            'last_used': self.last_used
        }


@dataclass
class CollaboratedWithRelation:
    """Agent COLLABORATED_WITH Agent"""
    agent_id_1: str
    agent_id_2: str
    collaboration_type: str  # peer_review, teaching, committee
    success_rate: float = 0.5
    collaboration_count: int = 0
    last_collaboration: str = None
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'collaboration_type': self.collaboration_type,
            'success_rate': self.success_rate,
            'collaboration_count': self.collaboration_count,
            'last_collaboration': self.last_collaboration
        }


@dataclass
class RequiresRelation:
    """Task REQUIRES ExpertiseDomain"""
    task_id: str
    domain_name: str
    required_proficiency: float = 0.5
    critical: bool = False
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'required_proficiency': self.required_proficiency,
            'critical': self.critical
        }


@dataclass
class DependsOnRelation:
    """Task DEPENDS_ON Task"""
    task_id_1: str
    task_id_2: str
    dependency_type: str = "blocking"  # blocking or helping
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'dependency_type': self.dependency_type
        }


@dataclass
class ComplementsRelation:
    """Pattern COMPLEMENTS Pattern"""
    pattern_id_1: str
    pattern_id_2: str
    success_rate: float = 0.5
    combined_usage_count: int = 0
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'success_rate': self.success_rate,
            'combined_usage_count': self.combined_usage_count
        }


@dataclass
class WorkedOnRelation:
    """Agent WORKED_ON Task"""
    agent_id: str
    task_id: str
    result: str = "pending"  # success, failure, partial
    duration_ms: int = None
    tokens_used: int = None
    completed_at: str = None
    
    def to_cypher_properties(self) -> Dict[str, Any]:
        return {
            'result': self.result,
            'duration_ms': self.duration_ms,
            'tokens_used': self.tokens_used,
            'completed_at': self.completed_at
        }


# =============================================================================
# SCHEMA DEFINITION
# =============================================================================

class GraphSchema:
    """Defines the complete Neo4j graph schema"""
    
    @staticmethod
    def get_create_constraints_cypher() -> List[str]:
        """
        Generate Cypher queries to create constraints
        Constraints ensure data integrity
        """
        queries = [
            # Unique constraints (primary keys)
            "CREATE CONSTRAINT agent_id_unique IF NOT EXISTS FOR (a:Agent) REQUIRE a.agent_id IS UNIQUE",
            "CREATE CONSTRAINT domain_id_unique IF NOT EXISTS FOR (d:ExpertiseDomain) REQUIRE d.domain_id IS UNIQUE",
            "CREATE CONSTRAINT pattern_id_unique IF NOT EXISTS FOR (p:Pattern) REQUIRE p.pattern_id IS UNIQUE",
            "CREATE CONSTRAINT strategy_id_unique IF NOT EXISTS FOR (s:Strategy) REQUIRE s.strategy_id IS UNIQUE",
            "CREATE CONSTRAINT task_id_unique IF NOT EXISTS FOR (t:Task) REQUIRE t.task_id IS UNIQUE",
            "CREATE CONSTRAINT project_id_unique IF NOT EXISTS FOR (p:Project) REQUIRE p.project_id IS UNIQUE",
            "CREATE CONSTRAINT team_id_unique IF NOT EXISTS FOR (t:Team) REQUIRE t.team_id IS UNIQUE",
            
            # Property existence constraints
            "CREATE CONSTRAINT agent_trust_exists IF NOT EXISTS FOR (a:Agent) REQUIRE a.trust_score IS NOT NULL",
            "CREATE CONSTRAINT pattern_confidence_exists IF NOT EXISTS FOR (p:Pattern) REQUIRE p.confidence IS NOT NULL",
            "CREATE CONSTRAINT task_status_exists IF NOT EXISTS FOR (t:Task) REQUIRE t.status IS NOT NULL",
        ]
        return queries
    
    @staticmethod
    def get_create_indexes_cypher() -> List[str]:
        """
        Generate Cypher queries to create indexes
        Indexes improve query performance
        """
        queries = [
            # Agent indexes
            "CREATE INDEX agent_type IF NOT EXISTS FOR (a:Agent) ON (a.agent_type)",
            "CREATE INDEX agent_trust IF NOT EXISTS FOR (a:Agent) ON (a.trust_score)",
            "CREATE INDEX agent_created IF NOT EXISTS FOR (a:Agent) ON (a.created_at)",
            
            # ExpertiseDomain indexes
            "CREATE INDEX domain_name IF NOT EXISTS FOR (d:ExpertiseDomain) ON (d.domain_name)",
            "CREATE INDEX domain_proficiency IF NOT EXISTS FOR (d:ExpertiseDomain) ON (d.avg_proficiency)",
            
            # Pattern indexes
            "CREATE INDEX pattern_category IF NOT EXISTS FOR (p:Pattern) ON (p.category)",
            "CREATE INDEX pattern_confidence IF NOT EXISTS FOR (p:Pattern) ON (p.confidence)",
            "CREATE INDEX pattern_success IF NOT EXISTS FOR (p:Pattern) ON (p.success_rate)",
            
            # Strategy indexes
            "CREATE INDEX strategy_name IF NOT EXISTS FOR (s:Strategy) ON (s.strategy_name)",
            
            # Task indexes
            "CREATE INDEX task_type IF NOT EXISTS FOR (t:Task) ON (t.task_type)",
            "CREATE INDEX task_status IF NOT EXISTS FOR (t:Task) ON (t.status)",
            "CREATE INDEX task_priority IF NOT EXISTS FOR (t:Task) ON (t.priority)",
            "CREATE INDEX task_deadline IF NOT EXISTS FOR (t:Task) ON (t.deadline_at)",
            
            # Project indexes
            "CREATE INDEX project_status IF NOT EXISTS FOR (p:Project) ON (p.status)",
            "CREATE INDEX project_priority IF NOT EXISTS FOR (p:Project) ON (p.priority)",
        ]
        return queries
    
    @staticmethod
    def get_create_nodes_cypher() -> List[tuple]:
        """
        Generate Cypher queries to create standard nodes
        Returns list of (query, description) tuples
        """
        queries = [
            # Create standard strategies
            (
                """
                CREATE (reflex:Strategy {
                    strategy_id: 'strategy_reflex',
                    strategy_name: 'reflex',
                    description: 'Fast execution using cached patterns',
                    domain_applicable: [],
                    success_rate: 0.88,
                    avg_duration_ms: 50,
                    token_cost: 50
                })
                """,
                "Create REFLEX strategy"
            ),
            (
                """
                CREATE (strategic:Strategy {
                    strategy_id: 'strategy_strategic',
                    strategy_name: 'strategic',
                    description: 'Thorough execution with full LLM reasoning',
                    domain_applicable: [],
                    success_rate: 0.95,
                    avg_duration_ms: 1500,
                    token_cost: 1200
                })
                """,
                "Create STRATEGIC strategy"
            ),
            (
                """
                CREATE (coupled:Strategy {
                    strategy_id: 'strategy_coupled',
                    strategy_name: 'coupled',
                    description: 'Hybrid approach - pattern match first, LLM if needed',
                    domain_applicable: [],
                    success_rate: 0.92,
                    avg_duration_ms: 600,
                    token_cost: 600
                })
                """,
                "Create COUPLED strategy"
            ),
        ]
        return queries
    
    @staticmethod
    def get_schema_description() -> str:
        """Get human-readable schema description"""
        return """
        ========================================
        COS Neo4j Knowledge Graph Schema
        ========================================
        
        NODES:
        ------
        Agent:
          - agent_id (unique)
          - agent_type (coder, critic, observer)
          - trust_score (0-1)
          - success_rate
          - token_budget
          
        ExpertiseDomain:
          - domain_id (unique)
          - domain_name (e.g., "Python", "DevOps")
          - avg_proficiency (0-1)
          - success_rate
          
        Pattern:
          - pattern_id (unique)
          - category (e.g., "backend_python_oop")
          - confidence (0-1)
          - success_rate
          - applicability_domains
          
        Strategy:
          - strategy_id (unique)
          - strategy_name (reflex, strategic, coupled)
          - success_rate
          - avg_duration_ms
          - token_cost
          
        Task:
          - task_id (unique)
          - task_type
          - status (pending, assigned, executing, completed, failed)
          - priority (1-10)
          - deadline_at
          
        Project:
          - project_id (unique)
          - project_name
          - status
          - num_tasks / tasks_completed
          
        Team:
          - team_id (unique)
          - team_name
          - num_agents
          - specialties
        
        RELATIONSHIPS:
        ---------------
        Agent -[SPECIALIZES_IN]-> ExpertiseDomain
          Properties: proficiency, success_count, failure_count
          
        Agent -[LEARNED]-> Pattern
          Properties: extraction_date, confidence, success_count
          
        Agent -[PREFERS]-> Strategy
          Properties: success_rate, usage_count
          
        Agent -[COLLABORATED_WITH]-> Agent
          Properties: collaboration_type, success_rate, collaboration_count
          
        Agent -[TEACHES]-> Agent
          
        Agent -[MEMBER_OF]-> Team
          
        Task -[REQUIRES]-> ExpertiseDomain
          Properties: required_proficiency, critical
          
        Task -[DEPENDS_ON]-> Task
          Properties: dependency_type
          
        Pattern -[COMPLEMENTS]-> Pattern
          Properties: success_rate, combined_usage_count
          
        Agent -[WORKED_ON]-> Task
          Properties: result, duration_ms, tokens_used
          
        Agent -[CREATED]-> Pattern
          
        Agent -[COMPLETED]-> Project
          
        Task -[PART_OF]-> Project
        
        ========================================
        """


def log_schema_info():
    """Log schema information"""
    logger.info(GraphSchema.get_schema_description())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print(GraphSchema.get_schema_description())
    
    print("\n" + "="*50)
    print("CONSTRAINTS:")
    print("="*50)
    for query in GraphSchema.get_create_constraints_cypher():
        print(f"  {query[:80]}...")
    
    print("\n" + "="*50)
    print("INDEXES:")
    print("="*50)
    for query in GraphSchema.get_create_indexes_cypher():
        print(f"  {query[:80]}...")
    
    print("\n✓ Schema definition complete")
    print("Next step: Create Neo4j client to execute these queries")
