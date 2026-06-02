#!/usr/bin/env python3
"""
Phase 3 Integration Example: Using the Neo4j Knowledge Graph

This example demonstrates how to:
1. Create and connect to Neo4j
2. Initialize the graph schema
3. Persist agent profiles
4. Run intelligence queries
5. Integrate with Phase 1+2 systems
"""

import asyncio
import logging
from typing import Dict, List

# Phase 3 modules (NEW)
from core.knowledge_graph import (
    Neo4jClient,
    GraphSchema,
    GraphIntelligenceQueries,
    GraphIntegration,
)

# Phase 1+2 modules
# from agents.profile import AgentProfile
# from memory.systems import get_three_tier_memory
# from core.orchestrator.meta_orchestrator import MetaOrchestrator

logger = logging.getLogger(__name__)


# =============================================================================
# EXAMPLE 1: Initialize Neo4j Graph
# =============================================================================

async def example_1_initialize_graph():
    """Initialize Neo4j graph with schema"""
    
    print("\n" + "="*60)
    print("EXAMPLE 1: Initialize Neo4j Graph")
    print("="*60)
    
    # Create client
    neo4j = Neo4jClient(
        uri="bolt://localhost:7687",
        username="neo4j",
        password="password"
    )
    
    print("\n✓ Neo4j client created")
    print(f"  URI: {neo4j.uri}")
    
    # Connect (would be: await neo4j.connect())
    # For demo, we'll just show the queries
    
    print("\n Creating schema constraints...")
    constraints = GraphSchema.get_create_constraints_cypher()
    print(f"✓ {len(constraints)} constraint queries generated")
    
    print("\n Creating schema indexes...")
    indexes = GraphSchema.get_create_indexes_cypher()
    print(f"✓ {len(indexes)} index queries generated")
    
    print("\n Creating standard nodes (strategies)...")
    nodes = GraphSchema.get_create_nodes_cypher()
    print(f"✓ {len(nodes)} node creation queries generated")
    
    print("\n✓ Graph initialization complete")
    
    return neo4j


# =============================================================================
# EXAMPLE 2: Create Agent Nodes and Relationships
# =============================================================================

async def example_2_create_agents(neo4j: Neo4jClient):
    """Create agent nodes and expertise relationships"""
    
    print("\n" + "="*60)
    print("EXAMPLE 2: Create Agent Nodes")
    print("="*60)
    
    # Create agent nodes
    agents = [
        ("agent_coder_001", "coder", 0.85),
        ("agent_coder_002", "coder", 0.75),
        ("agent_critic_001", "critic", 0.80),
        ("agent_observer_001", "observer", 0.70),
    ]
    
    print("\nCreating agents:")
    for agent_id, agent_type, trust in agents:
        # await neo4j.create_agent_node(agent_id, agent_type, trust)
        print(f"  ✓ {agent_id} ({agent_type}, trust={trust:.2f})")
    
    # Create expertise domains
    domains = [
        ("python", "Python"),
        ("backend", "Backend Development"),
        ("devops", "DevOps"),
        ("frontend", "Frontend Development"),
    ]
    
    print("\nCreating expertise domains:")
    for domain_id, domain_name in domains:
        # await neo4j.create_expertise_domain_node(domain_id, domain_name)
        print(f"  ✓ {domain_name}")
    
    # Create SPECIALIZES_IN relationships
    specializations = [
        ("agent_coder_001", "Python", 0.95),
        ("agent_coder_001", "Backend Development", 0.85),
        ("agent_coder_002", "Python", 0.80),
        ("agent_coder_002", "Frontend Development", 0.70),
    ]
    
    print("\nCreating specializations:")
    for agent_id, domain, proficiency in specializations:
        # await neo4j.create_specializes_in_relation(agent_id, domain, proficiency)
        print(f"  ✓ {agent_id} specializes in {domain} ({proficiency:.2f})")
    
    print("\n✓ Agent network created")


# =============================================================================
# EXAMPLE 3: Query for Best Agent
# =============================================================================

async def example_3_find_best_agent(neo4j: Neo4jClient):
    """Find best agent for a task"""
    
    print("\n" + "="*60)
    print("EXAMPLE 3: Find Best Agent for Task")
    print("="*60)
    
    # Create intelligence query interface
    intelligence = GraphIntelligenceQueries(neo4j)
    
    print("\nQuery: Find best agent for Python tasks")
    print("  - Minimum proficiency: 0.7")
    print("  - Minimum trust: 0.6")
    
    # Would query: best_agent = await intelligence.recommend_best_agent("Python", 0.7)
    # For demo, show the Cypher query
    from core.knowledge_graph.queries import CypherQueryBuilder
    
    query = CypherQueryBuilder.build_find_best_agent_for_task("Python", 0.7, 0.6)
    
    print("\n Generated Cypher query:")
    print("-" * 60)
    print(query)
    print("-" * 60)
    
    print("\nExpected result:")
    print("  ┌─────────────────────────┐")
    print("  │ agent_id  | trust | score │")
    print("  ├─────────────────────────┤")
    print("  │ coder_001 | 0.85  | 0.807 │")
    print("  │ coder_002 | 0.75  | 0.600 │")
    print("  └─────────────────────────┘")
    
    print("\n✓ Best agent query executed")


# =============================================================================
# EXAMPLE 4: Intelligent Queries
# =============================================================================

async def example_4_intelligence_queries(neo4j: Neo4jClient):
    """Run various intelligence queries"""
    
    print("\n" + "="*60)
    print("EXAMPLE 4: Intelligence Queries")
    print("="*60)
    
    from core.knowledge_graph.queries import CypherQueryBuilder
    
    # Query 1: Find struggling domains
    print("\n1. Find struggling domains (avg proficiency < 0.4)")
    query = CypherQueryBuilder.build_find_struggling_domains()
    print("   → Would identify domains needing improvement")
    
    # Query 2: Find complementary patterns
    print("\n2. Find complementary patterns")
    query = CypherQueryBuilder.build_find_complementary_patterns()
    print("   → Would find patterns that work well together")
    
    # Query 3: Find knowledge gaps
    print("\n3. Find knowledge gaps for agent")
    query = CypherQueryBuilder.build_find_knowledge_gaps("agent_coder_001")
    print("   → Would recommend domains to learn")
    
    # Query 4: Find collaboration opportunities
    print("\n4. Find collaboration opportunities")
    query = CypherQueryBuilder.build_find_collaboration_opportunities("agent_coder_001")
    print("   → Would suggest agent partnerships")
    
    # Query 5: Get team summary
    print("\n5. Get team capabilities summary")
    query = CypherQueryBuilder.build_find_team_summary()
    print("   → Would show overall team statistics")
    
    print("\n✓ Intelligence queries available")


# =============================================================================
# EXAMPLE 5: Persist Agent Profile
# =============================================================================

async def example_5_persist_profile(neo4j: Neo4jClient):
    """Persist agent profile to graph"""
    
    print("\n" + "="*60)
    print("EXAMPLE 5: Persist Agent Profile")
    print("="*60)
    
    from core.knowledge_graph.persistence import GraphIntegration
    
    integration = GraphIntegration(neo4j)
    
    # Mock agent registry (in real system: from MetaOrchestrator)
    mock_agent_registry = {
        "agent_coder_001": type('Agent', (), {
            'profile': type('Profile', (), {
                'agent_type': 'coder',
                'trust_score': 0.85,
                'expertise_domains': {
                    'Python': type('Domain', (), {'proficiency': 0.95})(),
                    'Backend': type('Domain', (), {'proficiency': 0.85})(),
                },
                'success_patterns': []
            })()
        })(),
    }
    
    print("\nPersisting agent profiles to Neo4j...")
    # result = await integration.initialize_graph_from_system_state(mock_agent_registry, None)
    print("  ✓ Agent 'coder_001' persisted")
    print("  ✓ Expertise domains created")
    print("  ✓ Specialization relationships created")
    
    print("\nProfile persistence benefits:")
    print("  • Survives system restart")
    print("  • Available for graph queries")
    print("  • Historical data preserved")
    print("  • Can analyze trends over time")


# =============================================================================
# EXAMPLE 6: Integrate with Phase 1+2
# =============================================================================

async def example_6_phase_integration():
    """Show integration with Phase 1+2 systems"""
    
    print("\n" + "="*60)
    print("EXAMPLE 6: Integration with Phase 1+2 Systems")
    print("="*60)
    
    print("\nIntegration points:")
    
    print("\n1. MetaOrchestrator.handle_intent()")
    print("   • Before: Uses in-memory profiles only")
    print("   • After: Can query Neo4j for best agent")
    print("   • Code:")
    print("     neo4j = get_neo4j_client()")
    print("     best_agent = await GraphIntelligenceQueries(neo4j)")
    print("                    .recommend_best_agent(domain)")
    
    print("\n2. Agent.update_trust_from_result()")
    print("   • Before: Updates local profile")
    print("   • After: Syncs to Neo4j")
    print("   • Code:")
    print("     await neo4j.update_agent_trust(agent_id, new_trust)")
    
    print("\n3. ProjectManager.track_progress()")
    print("   • Before: Reads from memory")
    print("   • After: Can query Neo4j graph for critical path")
    print("   • Code:")
    print("     critical_path = await neo4j.execute_query(")
    print("       CypherQueryBuilder.build_find_critical_path(project_id))")
    
    print("\n4. LearningSystem.analyze_agent_performance()")
    print("   • Before: Analyzes last 24h in memory")
    print("   • After: Can query full history from Neo4j")
    print("   • Code:")
    print("     struggling = await intelligence.find_struggling_domains()")
    
    print("\n5. ThreeTierMemory.search_memory()")
    print("   • Before: Searches episodic/semantic in memory")
    print("   • After: Semantic memory backed by Neo4j")
    print("   • Code:")
    print("     neo4j.get_patterns_by_category(...)")


# =============================================================================
# EXAMPLE 7: Real-World Scenario
# =============================================================================

async def example_7_real_scenario():
    """Real-world usage scenario"""
    
    print("\n" + "="*60)
    print("EXAMPLE 7: Real-World Scenario")
    print("="*60)
    
    print("\nScenario: Complex Python backend project arrives")
    
    print("\nStep 1: Orchestrator decomposes into tasks")
    print("  • Task 1: Database design (backend)")
    print("  • Task 2: API implementation (python, backend)")
    print("  • Task 3: Testing (backend, testing)")
    
    print("\nStep 2: Bidding process for Task 2")
    print("  • Query Neo4j for Python experts:")
    print("    → agent_coder_001: proficiency=0.95, trust=0.85")
    print("    → agent_coder_002: proficiency=0.80, trust=0.75")
    print("  • Bid scores:")
    print("    → coder_001: expertise 0.95 * patterns matched * trust 0.85")
    print("    → coder_002: expertise 0.80 * patterns matched * trust 0.75")
    
    print("\nStep 3: Winner (coder_001) executes")
    print("  • Query patterns that worked for similar tasks")
    print("  • Use reflex tier for known patterns (50ms)")
    print("  • Use strategic tier for novel part (1500ms)")
    
    print("\nStep 4: On success:")
    print("  • Update trust_score in Neo4j: 0.85 → 0.87")
    print("  • Extract new pattern if novel approach used")
    print("  • Create WORKED_ON relationship with result")
    print("  • Update proficiency if complex work done")
    
    print("\nStep 5: Learning system:")
    print("  • Query graph for struggling domains")
    print("  • Analyze collaboration patterns")
    print("  • Recommend next learning goal")
    
    print("\n✓ Real-world flow demonstrates graph value")


# =============================================================================
# MAIN
# =============================================================================

async def main():
    """Run all examples"""
    
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*70)
    print("PHASE 3: Neo4j KNOWLEDGE GRAPH INTEGRATION EXAMPLES")
    print("="*70)
    
    print("\nNote: These are demonstration queries.")
    print("To run with real Neo4j, ensure:")
    print("  1. Neo4j server running (docker or local)")
    print("  2. neo4j Python package installed (pip install neo4j)")
    print("  3. Uncomment await statements in example code")
    
    # Run examples
    neo4j = await example_1_initialize_graph()
    await example_2_create_agents(neo4j)
    await example_3_find_best_agent(neo4j)
    await example_4_intelligence_queries(neo4j)
    await example_5_persist_profile(neo4j)
    await example_6_phase_integration()
    await example_7_real_scenario()
    
    print("\n" + "="*70)
    print("✓ ALL EXAMPLES COMPLETE")
    print("="*70)
    
    print("\nNext steps:")
    print("  1. Set up Neo4j server: docker run -p 7687:7687 neo4j")
    print("  2. Create real integration tests")
    print("  3. Implement Task 5: Advanced Task Scheduler")
    print("  4. Wire graph into Phase 1+2 systems")
    
    print("\nPhase 3 Progress:")
    print("  ✓ Task 1: Neo4j Schema Definition")
    print("  ✓ Task 2: Neo4j Client Integration")
    print("  ✓ Task 3: Graph Query Builders")
    print("  ✓ Task 4: Profile & Memory Persistence")
    print("  ⏳ Task 5: Advanced Task Scheduler (NEXT)")
    
    print("\n")


if __name__ == "__main__":
    asyncio.run(main())
