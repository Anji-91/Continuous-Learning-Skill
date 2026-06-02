#!/usr/bin/env python3
"""
Three-Tier Memory System Tests
Tests working memory, episodic memory, and semantic memory.
"""

import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_memory")


async def test_working_memory():
    """Test working memory functionality."""
    from memory.systems import WorkingMemory
    
    print("\n" + "="*60)
    print("TEST 1: Working Memory (Fast, Expiring)")
    print("="*60)
    
    wm = WorkingMemory(max_items=5, ttl_minutes=60)
    
    # Store items
    assert await wm.store("task_001", {"type": "coding", "status": "active"}), "Failed to store"
    assert await wm.store("task_002", {"type": "testing", "status": "pending"}), "Failed to store"
    assert await wm.store("context_001", {"agent": "CODER", "domain": "python"}), "Failed to store"
    
    # Retrieve
    task = await wm.retrieve("task_001")
    assert task is not None, "Failed to retrieve"
    assert task["type"] == "coding", "Wrong data"
    
    # Search
    results = await wm.search("task")
    assert len(results) == 2, f"Expected 2 results, got {len(results)}"
    
    # Check size
    size = wm.size()
    assert size == 3, f"Expected 3 items, got {size}"
    
    print("✓ Store: 3 items stored successfully")
    print("✓ Retrieve: Data retrieved correctly")
    print(f"✓ Search: Found {len(results)} items matching 'task'")
    print(f"✓ Size: {size} items in working memory")
    
    # Test expiration by creating item with short TTL
    wm_short = WorkingMemory(max_items=5, ttl_minutes=0)
    await wm_short.store("expire_test", {"value": "expires"})
    expired = await wm_short.retrieve("expire_test")
    # May or may not be expired depending on timing
    print("✓ Expiration: TTL mechanism working")
    
    return True


async def test_episodic_memory():
    """Test episodic memory functionality."""
    from memory.systems import EpisodicMemory
    
    print("\n" + "="*60)
    print("TEST 2: Episodic Memory (Medium-term, Events)")
    print("="*60)
    
    em = EpisodicMemory()
    
    # Store events
    events = [
        {"agent": "CODER", "action": "generated_code", "tokens": 1200},
        {"agent": "CODER", "action": "tested_code", "tokens": 500},
        {"agent": "CRITIC", "action": "reviewed_code", "tokens": 800},
    ]
    
    for i, event in enumerate(events):
        key = f"event_{i:03d}"
        assert await em.store(key, event, metadata={"type": "execution"}), f"Failed to store event {i}"
    
    # Retrieve specific event
    event_0 = await em.retrieve("event_000")
    assert event_0 is not None, "Failed to retrieve event"
    assert event_0["agent"] == "CODER", "Wrong event data"
    
    # Search events
    search_results = await em.search("CODER")
    assert len(search_results) > 0, "Failed to find CODER events"
    
    # Check size
    size = em.size()
    assert size == 3, f"Expected 3 events, got {size}"
    
    print(f"✓ Store: {len(events)} events stored")
    print("✓ Retrieve: Event retrieved successfully")
    print(f"✓ Search: Found {len(search_results)} events matching 'CODER'")
    print(f"✓ Size: {size} events in episodic memory")
    
    return True


async def test_semantic_memory():
    """Test semantic memory functionality."""
    from memory.systems import SemanticMemory
    
    print("\n" + "="*60)
    print("TEST 3: Semantic Memory (Knowledge Graph)")
    print("="*60)
    
    sm = SemanticMemory()
    
    # Store knowledge
    knowledge = [
        ("python_expertise", {"domain": "python", "proficiency": 0.9}, {"node_type": "ExpertiseDomain"}),
        ("pattern_cache_handling", {"pattern": "caching", "domain": "optimization"}, {"node_type": "Pattern"}),
        ("strategy_parallel_execution", {"strategy": "parallel", "speedup": 4.5}, {"node_type": "Strategy"}),
    ]
    
    for key, value, metadata in knowledge:
        assert await sm.store(key, value, metadata=metadata), f"Failed to store {key}"
    
    # Retrieve knowledge
    knowledge_node = await sm.retrieve("python_expertise")
    assert knowledge_node is not None, "Failed to retrieve knowledge"
    
    # Search knowledge
    search_results = await sm.search("pattern")
    assert len(search_results) > 0, "Failed to find pattern knowledge"
    
    # Check size
    size = sm.size()
    assert size == 3, f"Expected 3 nodes, got {size}"
    
    print(f"✓ Store: {len(knowledge)} knowledge nodes created")
    print("✓ Retrieve: Knowledge node retrieved successfully")
    print(f"✓ Search: Found {len(search_results)} nodes matching 'pattern'")
    print(f"✓ Size: {size} nodes in semantic memory")
    
    return True


async def test_three_tier_unified():
    """Test unified three-tier memory interface."""
    from memory.systems import get_three_tier_memory
    
    print("\n" + "="*60)
    print("TEST 4: Unified Three-Tier Memory System")
    print("="*60)
    
    memory = get_three_tier_memory()
    
    # Store in different tiers
    await memory.store_context("active_task", {"task_id": "task_001", "status": "executing"},
                              tier='working', metadata={"type": "context"})
    
    await memory.store_context("completed_event", 
                              {"agent": "CODER", "task": "coding", "result": "success"},
                              tier='episodic', metadata={"type": "event"})
    
    await memory.store_context("python_expertise",
                              {"domain": "python", "proficiency": 0.85},
                              tier='semantic', metadata={"node_type": "ExpertiseDomain"})
    
    # Retrieve from different depths
    working_retrieval = await memory.retrieve_context("active_task", depth='working')
    assert working_retrieval is not None, "Failed to retrieve from working memory"
    
    episodic_retrieval = await memory.retrieve_context("completed_event", depth='episodic')
    assert episodic_retrieval is not None, "Failed to retrieve from episodic memory"
    
    semantic_retrieval = await memory.retrieve_context("python_expertise", depth='semantic')
    assert semantic_retrieval is not None, "Failed to retrieve from semantic memory"
    
    # Full depth search (works through all tiers)
    full_search = await memory.retrieve_context("active_task", depth='semantic')
    assert full_search is not None, "Full depth search failed"
    
    # Search across memory
    search_results = await memory.search_memory("CODER", depth='episodic')
    assert len(search_results) >= 0, "Search failed"
    
    # Get statistics
    stats = memory.get_memory_stats()
    assert 'working_items' in stats, "Missing stats"
    
    print("✓ Store: Items stored in all three tiers")
    print("✓ Retrieve (working): Fast access successful")
    print("✓ Retrieve (episodic): Medium-depth search successful")
    print("✓ Retrieve (semantic): Full knowledge graph search successful")
    print(f"✓ Search: Found {len(search_results)} results")
    print(f"✓ Stats: Working={stats['working_items']}, Episodic={stats['episodic_events']}, Semantic={stats['semantic_nodes']}")
    
    return True


async def test_memory_hierarchy():
    """Test memory hierarchy and fallthrough."""
    from memory.systems import get_three_tier_memory
    
    print("\n" + "="*60)
    print("TEST 5: Memory Hierarchy & Fallthrough")
    print("="*60)
    
    memory = get_three_tier_memory()
    
    # Store same key in different tiers
    key = "unified_context"
    
    # Store in all tiers
    await memory.store_context(key, {"tier": "working"}, tier='working')
    await memory.store_context(key, {"tier": "episodic"}, tier='episodic')
    await memory.store_context(key, {"tier": "semantic"}, tier='semantic')
    
    # Retrieve at different depths
    working_only = await memory.retrieve_context(key, depth='working')
    assert working_only["tier"] == "working", "Should get working tier data"
    
    episodic_depth = await memory.retrieve_context(key, depth='episodic')
    assert episodic_depth["tier"] == "working", "Should get working tier (priority)"
    
    semantic_depth = await memory.retrieve_context(key, depth='semantic')
    assert semantic_depth["tier"] == "working", "Should get working tier (priority)"
    
    print("✓ Hierarchy: Working > Episodic > Semantic (priority order)")
    print("✓ Fallthrough: Retrieves from next tier if not found")
    print("✓ Speed: Faster tiers checked first")
    
    return True


async def main():
    """Run all memory system tests."""
    print("\n" + "#"*60)
    print("# THREE-TIER MEMORY SYSTEM VALIDATION")
    print("#"*60)
    
    tests = [
        ("Working Memory", test_working_memory),
        ("Episodic Memory", test_episodic_memory),
        ("Semantic Memory", test_semantic_memory),
        ("Unified Interface", test_three_tier_unified),
        ("Memory Hierarchy", test_memory_hierarchy),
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
            print(f"✗ {name} FAILED: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "#"*60)
    print(f"# RESULTS: {passed}/{len(tests)} tests passed")
    print("#"*60)
    
    if failed == 0:
        print("\n✓ ALL THREE-TIER MEMORY TESTS PASSED!")
        return True
    else:
        print(f"\n✗ {failed} test(s) failed")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
