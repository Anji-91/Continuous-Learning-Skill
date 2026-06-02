#!/usr/bin/env python3
"""
Phase 3: Neo4j Knowledge Graph Integration

Core module for enterprise knowledge graph capabilities.

Modules:
- schema.py: Neo4j graph schema definition
- neo4j_client.py: Client for Neo4j operations (CRUD, transactions)
- queries.py: Pre-built Cypher query builders and intelligence queries
- persistence.py: Sync profiles and memory with Neo4j

Usage:
    from core.knowledge_graph import Neo4jClient, GraphSchema
    
    # Initialize client
    client = Neo4jClient("bolt://localhost:7687")
    await client.connect()
    
    # Create schema
    for query in GraphSchema.get_create_constraints_cypher():
        await client.execute_query(query)
    
    # Create nodes and relationships
    await client.create_agent_node("agent_001", "coder", trust_score=0.85)
    
    # Run intelligence queries
    from core.knowledge_graph.queries import GraphIntelligenceQueries
    intelligence = GraphIntelligenceQueries(client)
    best_agent = await intelligence.recommend_best_agent("Python", 0.6)
"""

from .schema import (
    GraphSchema,
    NodeType,
    RelationType,
    AgentNode,
    ExpertiseDomainNode,
    PatternNode,
    StrategyNode,
    TaskNode,
    ProjectNode,
    TeamNode,
)

from .neo4j_client import (
    Neo4jClient,
    get_neo4j_client,
)

from .queries import (
    CypherQueryBuilder,
    QueryResultMapper,
    GraphIntelligenceQueries,
)

from .persistence import (
    ProfileGraphPersistence,
    MemoryGraphPersistence,
    GraphMemorySyncManager,
    GraphIntegration,
    get_graph_integration,
)

__all__ = [
    # Schema
    'GraphSchema',
    'NodeType',
    'RelationType',
    'AgentNode',
    'ExpertiseDomainNode',
    'PatternNode',
    'StrategyNode',
    'TaskNode',
    'ProjectNode',
    'TeamNode',
    
    # Client
    'Neo4jClient',
    'get_neo4j_client',
    
    # Queries
    'CypherQueryBuilder',
    'QueryResultMapper',
    'GraphIntelligenceQueries',
    
    # Persistence
    'ProfileGraphPersistence',
    'MemoryGraphPersistence',
    'GraphMemorySyncManager',
    'GraphIntegration',
    'get_graph_integration',
]

__version__ = "3.0.0"
__description__ = "Enterprise Neo4j Knowledge Graph Integration for COS"
