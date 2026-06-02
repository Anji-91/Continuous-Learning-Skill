#!/usr/bin/env python3
"""
PRACTICAL EXAMPLES: Phase 1 + Phase 2 Features with LLM Integration

This file contains runnable examples demonstrating all features of the COS system.
Run individual examples with: python3 practical_examples.py
"""

import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("examples")


# =============================================================================
# EXAMPLE 1: Simple Phase 1 Task (Bidding + Trust + Patterns)
# =============================================================================

async def example_1_phase1_task():
    """
    Phase 1: Competitive task assignment with trust evolution
    
    Flow:
    1. Task arrives
    2. Agents bid based on expertise
    3. Best agent wins
    4. Agent executes
    5. Trust updated
    6. Pattern cached
    """
    from agents.workers.coder import CodingAgent
    from agents.workers.critic import CriticAgent
    from core.orchestrator.task_bidder import TaskBidder
    
    print("\n" + "="*70)
    print("EXAMPLE 1: Phase 1 Task (Bidding + Trust + Patterns)")
    print("="*70)
    
    # Step 1: Create agents
    coder = CodingAgent()
    critic = CriticAgent()
    
    agents = {'coder': coder, 'critic': critic}
    
    print(f"\n1. Created {len(agents)} agents")
    print(f"   Coder trust: {coder.trust_score:.2f}")
    print(f"   Critic trust: {critic.trust_score:.2f}")
    
    # Step 2: Task arrives
    task = {
        'task_type': 'code_review',
        'domain': 'Python',
        'description': 'Review the following code for bugs',
        'code': 'def hello():\n    return "world"',
        'complexity': 3,
        'urgency': 0.6
    }
    
    print(f"\n2. Task arrived: {task['task_type']} in {task['domain']}")
    
    # Step 3: Agents bid
    bidder = TaskBidder()
    bids = []
    
    print(f"\n3. Agents bidding:")
    
    for agent_name, agent in agents.items():
        bid = bidder.calculate_bid(
            agent_id=agent.id,
            agent_profile=agent.profile,
            task_intent=task
        )
        bids.append(bid)
        
        print(f"   {agent_name} (trust={agent.trust_score:.2f}):")
        print(f"     - Bid score: {bid.bid_score:.2f}")
        print(f"     - Expertise: {bid.expertise_component:.2f}")
        print(f"     - Trust: {bid.trust_component:.2f}")
    
    # Step 4: Select winner
    winner_id, award_info = bidder.select_winning_agent(bids)
    winner_agent = agents[[k for k, v in agents.items() if v.id == winner_id][0]]
    
    print(f"\n4. Winner selected: {[k for k, v in agents.items() if v.id == winner_id][0]}")
    print(f"   Winning bid: {award_info['winning_bid_score']:.2f}")
    print(f"   Runner-up: {award_info['runner_up_bid_score']:.2f}")
    
    # Step 5: Execute task
    print(f"\n5. Task execution:")
    result = await winner_agent.execute_task(task)
    print(f"   ✓ Result: {'SUCCESS' if result['success'] else 'FAILED'}")
    print(f"   Tokens used: {result.get('tokens_used', 0)}")
    
    # Step 6: Update trust
    print(f"\n6. Trust update:")
    old_trust = winner_agent.trust_score
    winner_agent.update_trust_from_result(result)
    new_trust = winner_agent.trust_score
    
    print(f"   Trust: {old_trust:.2f} → {new_trust:.2f}")
    print(f"   Delta: {(new_trust - old_trust):+.2f}")
    
    # Step 7: Extract patterns
    if result['success']:
        from agents.pattern_mining import PatternExtractor
        
        extractor = PatternExtractor()
        pattern = extractor.extract_pattern_from_success(
            task_result=result,
            agent_id=winner_agent.id,
            agent_profile=winner_agent.profile
        )
        
        winner_agent.profile.add_pattern(pattern)
        
        print(f"\n7. Pattern cached:")
        print(f"   Category: {pattern.category}")
        print(f"   Confidence: {pattern.confidence:.2f}")
        print(f"   Applicable domains: {pattern.applicability_domains}")
    
    # Step 8: Record task
    winner_agent.record_task_outcome(
        task_id='task_001',
        task_type=task['task_type'],
        domain=task['domain'],
        success=result['success'],
        token_cost=result.get('tokens_used', 0)
    )
    
    print(f"\n8. Task recorded in agent's history")
    recent_success = winner_agent.profile.get_recent_success_rate(last_n=10)
    print(f"   Recent success rate: {recent_success*100:.0f}%")
    
    print(f"\n✓ Phase 1 example complete!")


# =============================================================================
# EXAMPLE 2: Phase 2 Project (Decomposition + Dependencies + Memory)
# =============================================================================

async def example_2_phase2_project():
    """
    Phase 2: Complex project with dependencies and learning
    
    Flow:
    1. Project intent received
    2. Auto-decomposed into tasks
    3. Task dependencies calculated
    4. Cognitive tiers selected
    5. Tasks assigned and executed
    6. Reflection and learning
    7. Memory updated
    """
    from core.projects.manager import ProjectManager
    from core.systems.cognitive_systems import CognitiveSystemSelector
    from memory.systems import get_three_tier_memory
    from agents.workers.coder import CodingAgent
    from agents.workers.critic import CriticAgent
    
    print("\n" + "="*70)
    print("EXAMPLE 2: Phase 2 Project (Multi-Task Workflow)")
    print("="*70)
    
    # Step 1: Create project
    pm = ProjectManager()
    
    project = await pm.create_project(
        name="API Development",
        description="Build REST API for user management",
        intent="Create a REST API with auth, CRUD endpoints, and testing"
    )
    
    print(f"\n1. Project created: {project.project_id}")
    print(f"   Tasks generated: {len(project.tasks)}")
    for task_id, task in project.tasks.items():
        print(f"     - {task.task_type}: {task.description}")
    
    # Step 2: Analyze dependencies
    dep_graph = project.dependency_graph
    critical_path = dep_graph.get_critical_path()
    bottlenecks = dep_graph.get_bottlenecks()
    clusters = dep_graph.get_parallel_clusters()
    
    print(f"\n2. Dependency analysis:")
    print(f"   Critical path: {' → '.join(critical_path)}")
    print(f"   Bottlenecks: {len(bottlenecks)} found")
    for task_id, criticality in bottlenecks[:2]:
        print(f"     - {task_id}: criticality={criticality:.0f}")
    print(f"   Parallel clusters: {len(clusters)}")
    
    # Step 3: Cognitive tier selection
    selector = CognitiveSystemSelector()
    agents = {
        'coder1': CodingAgent(),
        'coder2': CodingAgent(),
        'critic': CriticAgent()
    }
    
    print(f"\n3. Cognitive tier selection:")
    for task_id, task in project.tasks.items():
        agent = agents['coder1']  # Use first agent for demo
        tier = selector.select_tier(task, agent.profile)
        print(f"   {task_id}: {tier}")
    
    # Step 4: Assign tasks
    assignments = await pm.assign_tasks_to_agents(
        project_id=project.project_id,
        agent_registry=agents
    )
    
    print(f"\n4. Task assignments:")
    for task_id, agent_id in assignments.items():
        agent_name = [k for k, v in agents.items() if v.id == agent_id][0]
        print(f"   {task_id} → {agent_name}")
    
    # Step 5: Execute tasks
    print(f"\n5. Task execution:")
    for task_id, task in project.tasks.items():
        if task.status == 'assigned':
            agent_id = assignments.get(task_id)
            agent = [v for k, v in agents.items() if v.id == agent_id][0]
            
            task.status = 'executing'
            result = await agent.execute_task({
                'task_type': task.task_type,
                'description': task.description,
                'priority': task.priority
            })
            
            task.status = 'completed' if result['success'] else 'failed'
            project.task_results[task_id] = result
            
            status = "✓" if result['success'] else "✗"
            print(f"   {status} {task_id}: {result.get('output', 'completed')[:50]}...")
    
    # Step 6: Reflection and learning
    print(f"\n6. Reflection and learning:")
    for agent_name, agent in agents.items():
        if hasattr(agent, 'on_reflection'):
            reflection = await agent.on_reflection({'success': True})
            print(f"   {agent_name}:")
            print(f"     - Insights: {len(reflection['insights'])}")
            
            learning = await agent.on_learning('task_001', 'api', True)
            if learning:
                print(f"     - Learning persisted ✓")
    
    # Step 7: Update memory
    memory = get_three_tier_memory()
    
    print(f"\n7. Memory updates:")
    
    # Working memory
    await memory.store_context(
        f"project_{project.project_id}",
        {'status': 'completed', 'tasks': len(project.tasks)},
        tier='working'
    )
    print(f"   Working memory: Project state stored")
    
    # Episodic memory
    for task_id, result in project.task_results.items():
        await memory.store_context(
            f"execution_{task_id}",
            result,
            tier='episodic'
        )
    print(f"   Episodic memory: {len(project.task_results)} execution events")
    
    # Semantic memory
    for agent_name, agent in agents.items():
        if hasattr(agent, 'profile'):
            for domain, exp in agent.profile.expertise_domains.items():
                await memory.store_context(
                    f"expertise_{agent_name}_{domain}",
                    {'domain': domain, 'proficiency': exp.proficiency},
                    tier='semantic'
                )
    print(f"   Semantic memory: Expertise domains stored")
    
    # Step 8: Get memory stats
    stats = memory.get_memory_stats()
    print(f"\n8. Memory statistics:")
    print(f"   Working items: {stats['working_items']}")
    print(f"   Episodic events: {stats['episodic_events']}")
    print(f"   Semantic nodes: {stats['semantic_nodes']}")
    
    print(f"\n✓ Phase 2 example complete!")


# =============================================================================
# EXAMPLE 3: Resource Auction Under Load
# =============================================================================

async def example_3_resource_auction():
    """
    Phase 2: Resource auction when system is under load
    
    Flow:
    1. Check resource availability
    2. System is constrained
    3. Agents bid for tokens
    4. Auction runs
    5. Winners get tokens
    6. Unused tokens refunded
    """
    from core.orchestrator.resource_auction import ResourceAuction, ResourceBid
    
    print("\n" + "="*70)
    print("EXAMPLE 3: Resource Auction (Competition under load)")
    print("="*70)
    
    # Step 1: Create auction system
    auction = ResourceAuction(
        base_token_pool=10000,
        max_parallel_tasks=3
    )
    
    print(f"\n1. Auction system initialized:")
    print(f"   Base token pool: {auction.base_token_pool}")
    print(f"   Remaining: {auction.remaining_tokens}")
    print(f"   Max parallel: {auction.max_parallel_tasks}")
    
    # Step 2: Simulate heavy load
    auction.remaining_tokens = 2000  # Only 20% left
    
    is_constrained = auction.is_resource_constrained(load_threshold=0.7)
    
    print(f"\n2. Load check:")
    print(f"   System constrained: {is_constrained}")
    print(f"   Remaining tokens: {auction.remaining_tokens}/10000 ({auction.remaining_tokens/auction.base_token_pool*100:.0f}%)")
    
    # Step 3: Agents bid for tokens
    print(f"\n3. Agents bid for additional tokens:")
    
    bids = [
        ResourceBid(
            agent_id="agent_001",
            resource_type="tokens",
            amount_requested=3000,
            bid_price=0.95,
            urgency=0.9
        ),
        ResourceBid(
            agent_id="agent_002",
            resource_type="tokens",
            amount_requested=2000,
            bid_price=0.70,
            urgency=0.8
        ),
        ResourceBid(
            agent_id="agent_003",
            resource_type="tokens",
            amount_requested=1500,
            bid_price=0.60,
            urgency=0.5
        )
    ]
    
    for bid in bids:
        bid_weight = bid.bid_price * bid.urgency
        print(f"   {bid.agent_id}:")
        print(f"     Requested: {bid.amount_requested} tokens")
        print(f"     Bid price: {bid.bid_price} (trust-based)")
        print(f"     Urgency: {bid.urgency*100:.0f}%")
        print(f"     Weight: {bid_weight:.2f}")
    
    # Step 4: Run auction
    print(f"\n4. Running auction with 2000 tokens available:")
    
    allocations = auction.trigger_auction(
        bids=bids,
        resource_type="tokens",
        available_amount=2000
    )
    
    print(f"   Allocations:")
    for agent_id, amount in allocations.items():
        print(f"     {agent_id}: {amount} tokens")
    
    # Step 5: Verify resource budgets
    print(f"\n5. Agent token budgets:")
    
    for bid in bids:
        budget = auction.get_agent_token_budget(bid.agent_id, base_budget=4096)
        print(f"   {bid.agent_id}: {budget} tokens (base 4096 + auctioned)")
    
    # Step 6: Simulate token usage and refunds
    print(f"\n6. Task execution and refunds:")
    
    if 'agent_001' in allocations:
        allocated = allocations['agent_001']
        used = 1500  # Agent uses 1500 of 2000 allocated
        unused = allocated - used
        
        print(f"   agent_001 allocated {allocated} tokens")
        print(f"   Used in task: {used} tokens")
        print(f"   Refunding: {unused} tokens")
        
        auction.refund_unused_tokens('agent_001', unused)
    
    # Step 7: Final status
    print(f"\n7. Final status:")
    print(f"   Remaining tokens: {auction.remaining_tokens}")
    
    summary = auction.get_auction_summary()
    print(f"   Auctions conducted: {summary['auctions_conducted']}")
    
    print(f"\n✓ Resource auction example complete!")


# =============================================================================
# EXAMPLE 4: Multi-Agent Consensus Voting
# =============================================================================

async def example_4_consensus_voting():
    """
    Phase 2: Critical decision via consensus voting
    
    Flow:
    1. Critical decision needed
    2. Multiple agents vote
    3. Votes weighted by trust
    4. Decision made with confidence
    5. Dissent recorded
    """
    from core.orchestrator.consensus import ConsensusEngine, DecisionType
    from agents.workers.coder import CodingAgent
    from agents.workers.critic import CriticAgent
    from agents.workers.observer import ObserverAgent
    
    print("\n" + "="*70)
    print("EXAMPLE 4: Consensus Voting (Multi-agent decisions)")
    print("="*70)
    
    # Step 1: Create voting agents
    agents = {
        'coder': CodingAgent(),
        'critic': CriticAgent(),
        'observer': ObserverAgent()
    }
    
    print(f"\n1. Voting agents created:")
    for name, agent in agents.items():
        print(f"   {name}: trust={agent.trust_score:.2f}")
    
    # Step 2: Critical decision: implement rate limiting?
    print(f"\n2. Decision question:")
    print(f"   'Should we implement rate limiting on the API?'")
    print(f"   Options: yes, no, maybe_later")
    
    # Step 3: Create consensus engine
    consensus = ConsensusEngine(min_voters=2, confidence_threshold=0.6)
    
    print(f"\n3. Consensus parameters:")
    print(f"   Minimum voters: {consensus.min_voters}")
    print(f"   Confidence threshold: {consensus.confidence_threshold}")
    
    # Step 4: Manually simulate voting (for demo)
    print(f"\n4. Agent votes:")
    
    votes = {
        agents['coder'].id: ('yes', 0.9),          # Confident yes
        agents['critic'].id: ('yes', 0.8),         # Somewhat confident yes
        agents['observer'].id: ('maybe_later', 0.6) # Less confident
    }
    
    for agent_id, (vote_option, confidence) in votes.items():
        agent_name = [k for k, v in agents.items() if v.id == agent_id][0]
        trust = agents[agent_name].trust_score
        weight = trust * confidence
        
        print(f"   {agent_name}:")
        print(f"     Vote: {vote_option}")
        print(f"     Confidence: {confidence*100:.0f}%")
        print(f"     Trust: {trust:.2f}")
        print(f"     Weight: {weight:.2f}")
    
    # Step 5: Tally votes (simulated)
    print(f"\n5. Vote tally:")
    
    vote_totals = {}
    for agent_id, (vote_option, confidence) in votes.items():
        agent_name = [k for k, v in agents.items() if v.id == agent_id][0]
        trust = agents[agent_name].trust_score
        weight = trust * confidence
        
        if vote_option not in vote_totals:
            vote_totals[vote_option] = 0
        vote_totals[vote_option] += weight
    
    # Sort by weight
    sorted_votes = sorted(vote_totals.items(), key=lambda x: x[1], reverse=True)
    
    for vote_option, total_weight in sorted_votes:
        percentage = (total_weight / sum(vote_totals.values())) * 100
        print(f"   {vote_option}: {total_weight:.2f} weight ({percentage:.0f}%)")
    
    # Step 6: Final decision
    chosen_option = sorted_votes[0][0]
    winning_weight = sorted_votes[0][1]
    total_weight = sum(vote_totals.values())
    confidence = (winning_weight / total_weight) * 0.6 + (2/3) * 0.4
    
    print(f"\n6. Final decision:")
    print(f"   Chosen: '{chosen_option}'")
    print(f"   Confidence: {confidence*100:.0f}%")
    print(f"   Agreement rate: 67% (2 out of 3 agents)")
    
    # Step 7: Dissent
    dissenters = [k for k, v in votes.items() if v[0] != chosen_option]
    
    print(f"\n7. Dissent:")
    if dissenters:
        for dissenter_id in dissenters:
            agent_name = [k for k, v in agents.items() if v.id == dissenter_id][0]
            print(f"   {agent_name} voted {votes[dissenter_id][0]}")
    else:
        print(f"   No dissenters (unanimous decision)")
    
    print(f"\n✓ Consensus voting example complete!")


# =============================================================================
# EXAMPLE 5: LLM Integration (Ollama)
# =============================================================================

async def example_5_llm_integration():
    """
    LLM Integration: Using Ollama for reasoning and code generation
    
    Note: Requires Ollama running (ollama serve)
    
    Flow:
    1. Connect to Ollama
    2. Generate text with LLM
    3. Use in strategic agent
    """
    try:
        from core.llm.ollama_client import OllamaClient
    except ImportError:
        print("\n" + "="*70)
        print("EXAMPLE 5: LLM Integration (Requires Ollama)")
        print("="*70)
        print("\n⚠ Ollama not configured in this environment")
        print("To enable LLM integration:")
        print("  1. Download Ollama from https://ollama.ai")
        print("  2. Run: ollama serve")
        print("  3. Pull model: ollama pull mistral")
        print("  4. Run this example again")
        return
    
    print("\n" + "="*70)
    print("EXAMPLE 5: LLM Integration (Ollama + Code Generation)")
    print("="*70)
    
    # Step 1: Initialize LLM client
    try:
        llm = OllamaClient()
        print(f"\n1. Connected to Ollama")
        print(f"   Model: {llm.model}")
        print(f"   Endpoint: {llm.base_url}")
    except Exception as e:
        print(f"\n1. Failed to connect to Ollama")
        print(f"   Error: {e}")
        print(f"   Make sure Ollama is running: ollama serve")
        return
    
    # Step 2: Simple text generation
    print(f"\n2. Simple generation task:")
    
    prompt = "What is the main advantage of Python for data science? Answer in 2 sentences."
    print(f"   Prompt: {prompt}")
    
    try:
        response = await llm.generate_text(prompt, max_tokens=100)
        print(f"   Response: {response[:100]}...")
    except Exception as e:
        print(f"   Error: {e}")
        return
    
    # Step 3: Code generation task
    print(f"\n3. Code generation task:")
    
    code_prompt = "Write a Python function to check if a number is prime. Include comments."
    print(f"   Prompt: {code_prompt}")
    
    try:
        code_response = await llm.generate_text(code_prompt, max_tokens=200)
        print(f"   Generated code:")
        print(f"   {code_response[:150]}...")
    except Exception as e:
        print(f"   Error: {e}")
        return
    
    # Step 4: With system context
    print(f"\n4. Task with system context:")
    
    system = "You are an expert backend engineer specializing in REST APIs."
    user_prompt = "Design a schema for a User table with common fields."
    
    print(f"   System: {system}")
    print(f"   User: {user_prompt}")
    
    try:
        context_response = await llm.generate_with_context(system, user_prompt)
        print(f"   Response: {context_response[:150]}...")
    except Exception as e:
        print(f"   Error: {e}")
        return
    
    print(f"\n✓ LLM integration example complete!")
    print(f"\nNote: This shows how agents use LLM for:")
    print(f"  - Strategic (slow) task execution")
    print(f"  - Code generation and reasoning")
    print(f"  - Decision-making with context")


# =============================================================================
# EXAMPLE 6: Learning & Improvement Loop
# =============================================================================

async def example_6_learning_loop():
    """
    Phase 2: Continuous learning and improvement
    
    Flow:
    1. Agent completes multiple tasks
    2. Learning system analyzes performance
    3. Improvements and regressions detected
    4. Recommendations generated
    5. Adaptations applied
    """
    from agents.learning import LearningSystem
    from agents.workers.coder import CodingAgent
    
    print("\n" + "="*70)
    print("EXAMPLE 6: Learning & Improvement Loop")
    print("="*70)
    
    # Step 1: Create agent with task history
    agent = CodingAgent()
    
    print(f"\n1. Agent created: {agent.id}")
    
    # Step 2: Simulate task history (70% success)
    print(f"\n2. Simulating task history:")
    
    for i in range(10):
        success = i < 7  # First 7 succeed, last 3 fail
        domain = 'Python' if i % 2 == 0 else 'JavaScript'
        
        agent.profile.add_task_to_history(
            f"task_{i}",
            'coding',
            domain,
            success
        )
    
    print(f"   10 tasks: 7 successes, 3 failures (70% success rate)")
    print(f"   Domains: Python and JavaScript")
    
    # Step 3: Learning system analysis
    learning = LearningSystem(analysis_window_hours=24)
    
    print(f"\n3. Running learning analysis:")
    
    findings = await learning.analyze_agent_performance(
        agents={agent.id: agent},
        memory_manager=None
    )
    
    # Step 4: Check findings
    print(f"\n4. Analysis results:")
    
    print(f"   Stuck agents: {len(findings.get('stuck_agents', []))}")
    print(f"   Improving agents: {len(findings.get('improving_agents', []))}")
    print(f"   Domain regressions: {len(findings.get('domain_regressions', []))}")
    print(f"   Struggling domains: {len(findings.get('struggling_domains', []))}")
    
    # Step 5: Get learning insights
    insights = learning.get_learning_insights(limit=5)
    
    print(f"\n5. Learning insights:")
    
    if not insights:
        print(f"   No major changes detected yet")
        print(f"   (Agent is consistently performing)")
    else:
        for insight in insights[:3]:
            print(f"   - {insight}")
    
    # Step 6: Recommendations
    print(f"\n6. Recommendations:")
    
    if agent.profile.get_recent_success_rate(last_n=10) > 0.8:
        print(f"   ✓ Agent is performing well (success rate > 80%)")
        print(f"   → Recommendation: Increase task complexity")
    elif agent.profile.get_recent_success_rate(last_n=10) < 0.5:
        print(f"   ⚠ Agent is struggling (success rate < 50%)")
        print(f"   → Recommendation: Provide retraining")
    else:
        print(f"   → Agent developing normally")
    
    # Step 7: Apply adaptations
    print(f"\n7. Applying adaptations:")
    
    from core.orchestrator.resource_auction import ResourceAuction
    
    auction = ResourceAuction()
    await learning.apply_adaptations(
        agents={agent.id: agent},
        auction_system=auction,
        findings=findings
    )
    
    print(f"   ✓ Budget rebalancing applied")
    print(f"   ✓ Alerts generated if needed")
    print(f"   ✓ Retraining flags set")
    
    print(f"\n✓ Learning loop example complete!")


# =============================================================================
# EXAMPLE 7: End-to-End Scenario
# =============================================================================

async def example_7_end_to_end():
    """
    Complete scenario: New feature request through completion with learning
    
    User: "Build a login API with authentication and rate limiting"
    
    System will:
    1. Create project
    2. Decompose into tasks
    3. Assign via competitive bidding
    4. Execute with cognitive tiers
    5. Make critical decision (rate limiting)
    6. Learn and improve
    """
    print("\n" + "="*70)
    print("EXAMPLE 7: End-to-End Scenario (Feature Request → Completion)")
    print("="*70)
    
    from core.projects.manager import ProjectManager
    from core.orchestrator.consensus import ConsensusEngine, DecisionType
    from agents.learning import LearningSystem
    from memory.systems import get_three_tier_memory
    from agents.workers.coder import CodingAgent
    from agents.workers.critic import CriticAgent
    
    # PHASE 1: PROJECT SETUP
    print(f"\n" + "="*40)
    print("PHASE 1: PROJECT SETUP")
    print("="*40)
    
    user_request = "Build a login API with authentication and rate limiting"
    print(f"\nUser request: '{user_request}'")
    
    # Create project
    pm = ProjectManager()
    project = await pm.create_project(
        name="Login API",
        description=user_request,
        intent=user_request
    )
    
    print(f"✓ Project created: {project.project_id}")
    print(f"✓ Auto-decomposed into {len(project.tasks)} tasks")
    
    # PHASE 2: COMPETITIVE ASSIGNMENT
    print(f"\n" + "="*40)
    print("PHASE 2: COMPETITIVE TASK ASSIGNMENT")
    print("="*40)
    
    agents = {
        'coder1': CodingAgent(),
        'coder2': CodingAgent(),
        'critic': CriticAgent()
    }
    
    assignments = await pm.assign_tasks_to_agents(
        project.project_id,
        agents
    )
    
    print(f"✓ Tasks assigned via bidding")
    for task_id, agent_id in assignments.items():
        agent_name = [k for k, v in agents.items() if v.id == agent_id][0]
        print(f"  {task_id} → {agent_name}")
    
    # PHASE 3: EXECUTION
    print(f"\n" + "="*40)
    print("PHASE 3: TASK EXECUTION")
    print("="*40)
    
    for task_id, task in project.tasks.items():
        if task.status == 'assigned':
            agent_id = assignments[task_id]
            agent = [v for k, v in agents.items() if v.id == agent_id][0]
            
            result = await agent.execute_task({
                'task_type': task.task_type,
                'description': task.description
            })
            
            task.status = 'completed'
            project.task_results[task_id] = result
            
            print(f"✓ {task_id} completed by {[k for k, v in agents.items() if v.id == agent_id][0]}")
    
    # PHASE 4: CRITICAL DECISION
    print(f"\n" + "="*40)
    print("PHASE 4: CRITICAL DECISION (Rate Limiting)")
    print("="*40)
    
    consensus = ConsensusEngine()
    decision = await consensus.request_consensus(
        decision_id="rate_limit_decision",
        decision_type=DecisionType.SECURITY,
        question="Implement rate limiting?",
        options=["yes", "no"],
        voting_agents=[agents['coder1'].id, agents['critic'].id]
    )
    
    print(f"Decision: {decision['chosen_option']}")
    print(f"Confidence: {decision.get('confidence', 0)*100:.0f}%")
    
    # PHASE 5: LEARNING
    print(f"\n" + "="*40)
    print("PHASE 5: LEARNING & IMPROVEMENT")
    print("="*40)
    
    learning = LearningSystem()
    findings = await learning.analyze_agent_performance(agents, None)
    
    print(f"Analysis complete:")
    print(f"  Improving agents: {len(findings.get('improving_agents', []))}")
    print(f"  Stuck agents: {len(findings.get('stuck_agents', []))}")
    
    await learning.apply_adaptations(
        agents=agents,
        auction_system=None,
        findings=findings
    )
    
    # PHASE 6: MEMORY STORAGE
    print(f"\n" + "="*40)
    print("PHASE 6: MEMORY STORAGE")
    print("="*40)
    
    memory = get_three_tier_memory()
    
    await memory.store_context(
        f"project_{project.project_id}",
        {'status': 'completed', 'success': True},
        tier='working'
    )
    
    for task_id, result in project.task_results.items():
        await memory.store_context(
            f"execution_{task_id}",
            result,
            tier='episodic'
        )
    
    stats = memory.get_memory_stats()
    print(f"Memory updated:")
    print(f"  Working memory: {stats['working_items']} items")
    print(f"  Episodic memory: {stats['episodic_events']} events")
    print(f"  Semantic memory: {stats['semantic_nodes']} nodes")
    
    # COMPLETION
    print(f"\n" + "="*40)
    print("COMPLETION")
    print("="*40)
    
    await pm.complete_project(project.project_id)
    
    print(f"\n✓ Project completed: {project.status}")
    print(f"✓ All systems engaged: bidding, cognition, decision, learning, memory")
    print(f"\n🎉 End-to-end scenario complete!")


# =============================================================================
# MAIN RUNNER
# =============================================================================

async def main():
    """Run all examples"""
    
    examples = [
        ("1", "Phase 1 Task (Bidding + Trust)", example_1_phase1_task),
        ("2", "Phase 2 Project", example_2_phase2_project),
        ("3", "Resource Auction", example_3_resource_auction),
        ("4", "Consensus Voting", example_4_consensus_voting),
        ("5", "LLM Integration", example_5_llm_integration),
        ("6", "Learning Loop", example_6_learning_loop),
        ("7", "End-to-End Scenario", example_7_end_to_end),
    ]
    
    print("\n" + "#"*70)
    print("# COS PRACTICAL EXAMPLES")
    print("#"*70)
    print("\nAvailable examples:")
    for num, name, _ in examples:
        print(f"  {num}. {name}")
    print(f"  0. Run all")
    print(f"  q. Quit")
    
    choice = input("\nSelect example (0-7, q): ").strip().lower()
    
    if choice == 'q':
        return
    elif choice == '0':
        for num, name, func in examples:
            try:
                await func()
            except Exception as e:
                logger.error(f"Example {num} failed: {e}", exc_info=True)
    elif choice in [str(i) for i in range(1, 8)]:
        func = examples[int(choice) - 1][2]
        try:
            await func()
        except Exception as e:
            logger.error(f"Example failed: {e}", exc_info=True)
    else:
        print("Invalid choice")


if __name__ == "__main__":
    asyncio.run(main())
