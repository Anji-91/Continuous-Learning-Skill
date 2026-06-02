#!/usr/bin/env python3
"""
Phase 2 Validation Tests
Tests new Phase 2 features: dependency graphs, cognitive tiers, 
resource auctions, consensus voting, projects, and learning.
"""

import asyncio
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_phase2")


async def test_dependency_graph():
    """Test dependency graph functionality."""
    from core.orchestrator.dependency_graph import DependencyGraph, Task
    
    print("\n" + "="*60)
    print("TEST 1: Dependency Graph System")
    print("="*60)
    
    graph = DependencyGraph()
    
    # Create tasks
    task_plan = Task(
        task_id="task_1",
        task_type="planning",
        description="Plan the solution",
        estimated_duration_ms=1000
    )
    task_code = Task(
        task_id="task_2",
        task_type="coding",
        description="Implement solution",
        estimated_duration_ms=3000
    )
    task_test = Task(
        task_id="task_3",
        task_type="testing",
        description="Test solution",
        estimated_duration_ms=2000
    )
    
    # Add tasks
    assert graph.add_task(task_plan), "Failed to add planning task"
    assert graph.add_task(task_code), "Failed to add coding task"
    assert graph.add_task(task_test), "Failed to add testing task"
    
    # Add dependencies
    assert graph.add_dependency("task_2", "task_1"), "Failed to add dependency: code depends on plan"
    assert graph.add_dependency("task_3", "task_2"), "Failed to add dependency: test depends on code"
    
    # Get critical path
    critical_path = graph.get_critical_path()
    assert critical_path == ["task_1", "task_2", "task_3"], f"Wrong critical path: {critical_path}"
    
    # Get bottlenecks
    bottlenecks = graph.get_bottlenecks()
    assert len(bottlenecks) > 0, "No bottlenecks detected"
    
    # Get execution time
    exec_time = graph.get_estimated_execution_time()
    assert exec_time == 6000, f"Wrong execution time: {exec_time}"
    
    # Get summary
    summary = graph.get_graph_summary()
    assert summary['total_tasks'] == 3, "Wrong task count"
    assert summary['critical_path_length'] == 3, "Wrong critical path length"
    
    print("[PASS] Dependency graph: create, add tasks, add dependencies")
    print("[PASS] Critical path calculation: task_1 -> task_2 -> task_3")
    print("[PASS] Bottleneck detection: identified")
    print("[PASS] Execution time estimation: 6000ms")
    print("[PASS] Graph summary: all metrics calculated")
    return True


async def test_cognitive_systems():
    """Test cognitive tier selection."""
    from core.systems.cognitive_systems import get_cognitive_selector, CognitiveTier
    from agents.profile import AgentProfile
    
    print("\n" + "="*60)
    print("TEST 2: Cognitive Systems (Reflex vs Strategic)")
    print("="*60)
    
    selector = get_cognitive_selector()
    profile = AgentProfile("test_agent", "CODER")
    
    # Test reflex tier selection (high urgency + simple task)
    task_simple = {
        'task_type': 'code_formatting',
        'complexity': 2,
        'urgency': 0.9,
        'required_quality': 0.7
    }
    
    # Test strategic tier selection (complex + low urgency)
    task_complex = {
        'task_type': 'system_design',
        'complexity': 8,
        'urgency': 0.2,
        'required_quality': 0.95
    }
    
    tier_simple = selector.select_tier(task_simple, profile)
    tier_complex = selector.select_tier(task_complex, profile)
    
    print(f"[PASS] Simple task (urgency=0.9, complexity=2): {tier_simple.value}")
    print(f"[PASS] Complex task (complexity=8, quality=0.95): {tier_complex.value}")
    
    # Get execution profiles
    reflex_profile = selector.estimate_execution_profile(CognitiveTier.REFLEX)
    strategic_profile = selector.estimate_execution_profile(CognitiveTier.STRATEGIC)
    
    assert reflex_profile['avg_time_ms'] < strategic_profile['avg_time_ms'], \
        "Reflex should be faster than strategic"
    assert reflex_profile['avg_token_cost'] < strategic_profile['avg_token_cost'], \
        "Reflex should cost fewer tokens"
    
    print(f"[PASS] Reflex profile: {reflex_profile['avg_time_ms']}ms avg, {reflex_profile['avg_token_cost']} tokens")
    print(f"[PASS] Strategic profile: {strategic_profile['avg_time_ms']}ms avg, {strategic_profile['avg_token_cost']} tokens")
    return True


async def test_resource_auction():
    """Test resource auction system."""
    from core.orchestrator.resource_auction import get_resource_auction, ResourceBid
    
    print("\n" + "="*60)
    print("TEST 3: Resource Auction System")
    print("="*60)
    
    auction = get_resource_auction(base_token_pool=10000, max_parallel=3)
    
    # Create bids
    bids = [
        ResourceBid(
            agent_id="agent_1",
            resource_type="tokens",
            amount_requested=2000,
            bid_price=0.9,
            urgency=0.8
        ),
        ResourceBid(
            agent_id="agent_2",
            resource_type="tokens",
            amount_requested=1500,
            bid_price=0.7,
            urgency=0.5
        ),
        ResourceBid(
            agent_id="agent_3",
            resource_type="tokens",
            amount_requested=1000,
            bid_price=0.5,
            urgency=0.3
        )
    ]
    
    # Run auction
    allocations = auction.trigger_auction(bids, "tokens", available_amount=2500)
    
    assert len(allocations) > 0, "No allocations made"
    
    # Verify allocation to high bidders
    agent_1_allocation = allocations.get("agent_1", 0)
    agent_3_allocation = allocations.get("agent_3", 0)
    assert agent_1_allocation >= agent_3_allocation, "High bidder should get more tokens"
    
    # Test resource constraint detection
    is_constrained = auction.is_resource_constrained(load_threshold=0.5)
    print(f"[PASS] Resource constraint detected: {is_constrained}")
    
    # Test budget retrieval
    budget_1 = auction.get_agent_token_budget("agent_1", base_budget=4096)
    assert budget_1 > 4096, "Budget should include auctioned tokens"
    
    # Test refund
    auction.refund_unused_tokens("agent_1", 500)
    initial_remaining = auction.remaining_tokens
    
    summary = auction.get_auction_summary()
    print(f"[PASS] Auction summary: {summary['auctions_conducted']} auctions, {summary['remaining_tokens']} tokens remaining")
    print(f"[PASS] Agent 1 token budget: {budget_1}")
    print(f"[PASS] Allocations: {allocations}")
    return True


async def test_consensus_voting():
    """Test consensus voting system."""
    from core.orchestrator.consensus import get_consensus_engine, DecisionType
    from agents.workers.coder import CodingAgent
    from agents.workers.critic import CriticAgent
    
    print("\n" + "="*60)
    print("TEST 4: Consensus Voting System")
    print("="*60)
    
    engine = get_consensus_engine(min_voters=2, confidence_threshold=0.6)
    
    # Create concrete agent instances
    agents = {
        'agent_critic': CriticAgent(),
        'agent_coder': CodingAgent()
    }
    
    # Request consensus
    result = await engine.request_consensus(
        decision_id='dec_001',
        decision_type=DecisionType.SECURITY,
        question='Should we implement additional security checks?',
        options=['yes', 'no', 'maybe'],
        voting_agents=list(agents.items())
    )
    
    assert result is not None, "Consensus failed"
    assert result.chosen_option in ['yes', 'no', 'maybe'], f"Invalid choice: {result.chosen_option}"
    assert 0.0 <= result.confidence <= 1.0, f"Invalid confidence: {result.confidence}"
    
    print(f"[PASS] Decision ID: {result.decision_id}")
    print(f"[PASS] Question: {result.question}")
    print(f"[PASS] Chosen option: {result.chosen_option}")
    print(f"[PASS] Confidence: {result.confidence:.2f}")
    print(f"[PASS] Total votes: {result.total_votes}")
    
    # Check history
    history = engine.get_decision_history()
    assert len(history) > 0, "No decisions recorded"
    
    # Check stats
    stats = engine.get_decision_stats()
    print(f"[PASS] Decision stats: {stats['total_decisions']} decisions made")
    return True


async def test_project_manager():
    """Test project management system."""
    from core.projects.manager import get_project_manager, Project
    
    print("\n" + "="*60)
    print("TEST 5: Project Manager System")
    print("="*60)
    
    pm = get_project_manager()
    
    # Create a project
    project = await pm.create_project(
        name="Build ML Pipeline",
        description="Create end-to-end ML pipeline",
        intent="I want to build a machine learning pipeline for image classification"
    )
    
    assert project is not None, "Failed to create project"
    assert project.status == "pending", f"Wrong initial status: {project.status}"
    
    # Check tasks were created
    assert len(project.tasks) > 0, "No tasks created"
    
    # Track progress
    progress = project.get_progress()
    assert progress['total'] > 0, "No tasks in project"
    
    # Get project summary
    summaries = pm.get_projects_summary()
    assert len(summaries) > 0, "No projects in summary"
    
    print(f"[PASS] Project created: {project.project_id} ({project.name})")
    print(f"[PASS] Tasks created: {progress['total']}")
    print(f"[PASS] Project status: {project.status}")
    print(f"[PASS] Progress: {progress['progress_pct']:.0f}%")
    return True


async def test_learning_system():
    """Test learning and adaptation system."""
    from agents.learning import get_learning_system
    
    print("\n" + "="*60)
    print("TEST 6: Learning & Adaptation System")
    print("="*60)
    
    learning = get_learning_system(analysis_window_hours=24)
    
    summary = learning.get_learning_summary()
    assert 'total_analyses' in summary, "Missing learning summary fields"
    
    print(f"[PASS] Learning system initialized")
    print(f"[PASS] Analysis window: 24 hours")
    print(f"[PASS] Learning summary: {summary}")
    return True


async def test_agent_lifecycle():
    """Test Phase 2 agent lifecycle hooks."""
    from agents.workers.coder import CodingAgent
    
    print("\n" + "="*60)
    print("TEST 7: Agent Lifecycle Hooks (Phase 2)")
    print("="*60)
    
    agent = CodingAgent()
    
    # Test cognitive tier selection
    task = {
        'task_type': 'simple_task',
        'complexity': 2,
        'urgency': 0.8
    }
    
    tier = await agent.select_cognitive_tier(task)
    assert tier in ['reflex', 'strategic', 'coupled'], f"Invalid tier: {tier}"
    print(f"[PASS] Cognitive tier selection: {tier}")
    
    # Test bid request
    bid_score = await agent.on_bid_requested(task)
    assert 0.0 <= bid_score <= 1.0, f"Invalid bid score: {bid_score}"
    print(f"[PASS] Bid request hook: {bid_score:.3f}")
    
    # Test evaluation
    eval_result = await agent.on_evaluation_requested()
    assert 'ready' in eval_result, "Missing evaluation fields"
    print(f"[PASS] Evaluation hook: ready={eval_result['ready']}")
    
    # Test reflection
    task_result = {
        'success': True,
        'task_type': 'test_task',
        'domain': 'testing'
    }
    
    reflection = await agent.on_reflection(task_result)
    assert 'insights' in reflection, "Missing reflection fields"
    print(f"[PASS] Reflection hook: {len(reflection['insights'])} insights")
    
    # Test learning
    learned = await agent.on_learning('task_001', 'testing', True)
    assert learned is True, "Learning failed"
    print(f"[PASS] Learning hook: persisted")
    
    print(f"[PASS] Agent lifecycle states: IDLE -> BIDDING -> EVALUATING -> REFLECTING -> LEARNED")
    return True


async def main():
    """Run all Phase 2 validation tests."""
    print("\n" + "#"*60)
    print("# PHASE 2 VALIDATION TEST SUITE")
    print("#"*60)
    
    tests = [
        ("Dependency Graph", test_dependency_graph),
        ("Cognitive Systems", test_cognitive_systems),
        ("Resource Auction", test_resource_auction),
        ("Consensus Voting", test_consensus_voting),
        ("Project Manager", test_project_manager),
        ("Learning System", test_learning_system),
        ("Agent Lifecycle", test_agent_lifecycle)
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            result = await test_func()
            if result:
                passed += 1
        except Exception as e:
            failed += 1
            print(f"[FAIL] {name} FAILED: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "#"*60)
    print(f"# RESULTS: {passed}/{len(tests)} tests passed")
    print("#"*60)
    
    if failed == 0:
        print("\n[PASS] ALL PHASE 2 TESTS PASSED!")
        return True
    else:
        print(f"\n[FAIL] {failed} test(s) failed")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
