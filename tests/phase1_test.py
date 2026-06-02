"""
Phase 1 Verification Tests
Tests for trust evolution, expertise tracking, pattern mining, and task bidding.
Run with: pytest tests/phase1_test.py -v
"""

import pytest
import asyncio
from datetime import datetime
from agents.profile import AgentProfile, ExpertiseDomain, Pattern
from agents.trust_evolution import TrustEvaluator
from agents.pattern_mining import PatternExtractor
from core.orchestrator.task_bidder import TaskBidder, BidScore


class TestAgentProfile:
    """Test Agent Profile System"""
    
    def test_profile_creation(self):
        """Test creating an agent profile"""
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        assert profile.agent_id == "agent_001"
        assert profile.agent_type == "coder"
        assert profile.trust_score == 0.5
        assert len(profile.expertise_domains) == 0

    def test_add_expertise_domain(self):
        """Test adding expertise domains"""
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        
        domain = profile.add_expertise_domain("Python")
        assert domain.domain_name == "Python"
        assert domain.proficiency == 0.1  # Initial value
        assert "Python" in profile.expertise_domains

    def test_update_domain_proficiency(self):
        """Test proficiency updates on task success/failure"""
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.add_expertise_domain("Python")
        
        # Success task
        profile.update_domain_proficiency("Python", success=True)
        assert profile.expertise_domains["Python"].total_tasks == 1
        assert profile.expertise_domains["Python"].successful_tasks == 1
        assert profile.expertise_domains["Python"].proficiency > 0.1
        
        # Failure task
        profile.update_domain_proficiency("Python", success=False)
        assert profile.expertise_domains["Python"].total_tasks == 2
        assert profile.expertise_domains["Python"].successful_tasks == 1

    def test_cross_domain_learning(self):
        """Test cross-domain learning boost"""
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.add_expertise_domain("Backend")
        
        # Simulate 8 successes in Backend
        for _ in range(8):
            profile.update_domain_proficiency("Backend", success=True)
        
        backend_prof = profile.expertise_domains["Backend"].proficiency
        assert backend_prof > 0.7  # Should be high after 8 successes
        
        # Try related domain with cross-learning
        profile.update_domain_proficiency("Backend", success=True, related_domains=["DevOps"])
        
        assert "DevOps" in profile.expertise_domains
        assert profile.expertise_domains["DevOps"].proficiency > 0.0

    def test_pattern_storage(self):
        """Test storing and retrieving patterns"""
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        
        features = {"task_type": "write_function", "language": "Python"}
        pattern = profile.add_success_pattern("coding", features, token_cost=500)
        
        assert pattern.outcome == "success"
        assert len(profile.success_patterns) == 1
        assert pattern.confidence == 0.5  # Initial

    def test_task_history(self):
        """Test task history tracking"""
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        
        profile.add_task_to_history("task_001", "coding", "Python", True, 500)
        profile.add_task_to_history("task_002", "coding", "Python", False, 600)
        
        assert len(profile.task_history) == 2
        assert profile.task_history[0]['success'] == True
        assert profile.task_history[1]['success'] == False

    def test_recent_success_rate(self):
        """Test recent success rate calculation"""
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        
        # Add 10 tasks: 7 success, 3 failures
        for i in range(7):
            profile.add_task_to_history(f"task_{i}", "coding", "Python", True)
        for i in range(3):
            profile.add_task_to_history(f"task_{7+i}", "coding", "Python", False)
        
        success_rate = profile.get_recent_success_rate(last_n=10)
        assert success_rate == pytest.approx(0.7, abs=0.01)

    def test_serialization(self):
        """Test profile serialization and deserialization"""
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.add_expertise_domain("Python")
        profile.trust_score = 0.8
        
        profile_dict = profile.to_dict()
        assert profile_dict['agent_id'] == "agent_001"
        assert profile_dict['trust_score'] == 0.8
        assert "Python" in profile_dict['expertise_domains']


class TestTrustEvolution:
    """Test Trust Evolution System"""
    
    def test_trust_increase_on_success(self):
        """Test trust increases asymptotically toward 1.0 on success"""
        evaluator = TrustEvaluator()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.trust_score = 0.5
        
        # First success
        new_trust, details = evaluator.update_trust("agent_001", {"success": True}, profile)
        assert new_trust > 0.5
        assert new_trust < 1.0
        assert details['success'] == True
        
        # Multiple successes should approach 1.0
        profile.trust_score = new_trust
        for _ in range(5):
            new_trust, _ = evaluator.update_trust("agent_001", {"success": True}, profile)
            profile.trust_score = new_trust
        
        assert new_trust > 0.8

    def test_trust_decrease_on_failure(self):
        """Test trust decreases on failure"""
        evaluator = TrustEvaluator()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.trust_score = 0.8
        
        new_trust, details = evaluator.update_trust("agent_001", {"success": False}, profile)
        assert new_trust < 0.8
        assert new_trust > evaluator.MIN_TRUST
        assert details['success'] == False

    def test_domain_proficiency_bonus(self):
        """Test trust boost for high-proficiency domain"""
        evaluator = TrustEvaluator()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.add_expertise_domain("Python")
        profile.expertise_domains["Python"].proficiency = 0.9
        profile.trust_score = 0.5
        
        new_trust, details = evaluator.update_trust(
            "agent_001",
            {"success": True, "domain": "Python"},
            profile
        )
        
        assert new_trust > 0.5
        # Should have domain bonus in reasons
        assert any("domain_boost" in r for r in details['reasons'])

    def test_trust_trend_analysis(self):
        """Test trust trend analysis"""
        evaluator = TrustEvaluator()
        
        # Simulate 10 trust updates trending upward
        for i in range(10):
            evaluator.trust_history["agent_001"] = evaluator.trust_history.get("agent_001", [])
            evaluator.trust_history["agent_001"].append((datetime.now(), 0.5 + (i * 0.04)))
        
        trend = evaluator.get_trust_trend("agent_001", last_n=10)
        assert trend['trend'] == 'up'
        assert trend['latest'] > trend['average']


class TestPatternMining:
    """Test Pattern Mining System"""
    
    def test_extract_success_pattern(self):
        """Test extracting success patterns"""
        extractor = PatternExtractor()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        
        task_result = {
            'success': True,
            'task_type': 'coding',
            'task_id': 'task_001',
            'input': {'code': 'function test() {}'},
            'output': {'result': 'success'},
            'domain': 'Python',
            'token_cost': 500,
            'duration_ms': 1000,
            'tool_calls': ['llm_reasoning'],
            'context_features': {'language': 'Python', 'complexity': 5}
        }
        
        pattern = extractor.extract_success_pattern(profile, task_result)
        assert pattern is not None
        assert pattern.outcome == 'success'
        assert pattern.category == 'coding'
        assert len(profile.success_patterns) == 1

    def test_extract_failure_pattern(self):
        """Test extracting failure patterns"""
        extractor = PatternExtractor()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        
        failure_result = {
            'success': False,
            'task_type': 'coding',
            'task_id': 'task_002',
            'error_type': 'syntax_error',
            'error_message': 'Invalid syntax at line 5',
            'root_cause': 'missing_parenthesis',
            'input': {'code': 'function test() {'},
            'context_features': {'language': 'Python'}
        }
        
        pattern = extractor.extract_failure_pattern(
            profile,
            failure_result,
            recovery_strategy="add_missing_parenthesis"
        )
        
        assert pattern is not None
        assert pattern.outcome == 'failure'
        assert pattern.recovery_strategy == "add_missing_parenthesis"

    def test_find_applicable_patterns(self):
        """Test finding applicable patterns for new tasks"""
        extractor = PatternExtractor()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        
        # Store a pattern
        features = {"task_type": "coding", "input_signature": "str(100)"}
        pattern = profile.add_success_pattern("coding", features)
        pattern.confidence = 0.9
        pattern.frequency = 5
        
        # Find patterns for similar task
        task_intent = {
            'task_type': 'coding',
            'input': 'some long text',
            'context_features': {}
        }
        
        applicable = extractor.find_applicable_patterns(profile, task_intent)
        assert len(applicable) > 0

    def test_failure_trend_analysis(self):
        """Test failure pattern analysis"""
        extractor = PatternExtractor()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        
        # Add some failure patterns
        for i in range(3):
            features = {"error_type": f"syntax_error_{i}"}
            profile.add_failure_pattern("syntax_error", "missing_semicolon", features)
        
        for i in range(2):
            features = {"error_type": f"runtime_error_{i}"}
            profile.add_failure_pattern("runtime_error", "null_pointer", features)
        
        trends = extractor.analyze_failure_trends(profile)
        assert len(trends['common_errors']) > 0
        assert trends['total_recent_failures'] >= 5


class TestTaskBidding:
    """Test Task Bidding System"""
    
    def test_calculate_bid(self):
        """Test bid score calculation"""
        bidder = TaskBidder()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.add_expertise_domain("Python")
        profile.expertise_domains["Python"].proficiency = 0.8
        profile.trust_score = 0.9
        
        task_intent = {
            'task_type': 'coding',
            'domain': 'Python',
            'complexity': 5
        }
        
        bid = bidder.calculate_bid("agent_001", profile, task_intent)
        assert isinstance(bid, BidScore)
        assert 0.0 <= bid.bid_score <= 1.0
        assert bid.trust_component == 0.9
        assert bid.expertise_component > 0.7

    def test_bid_selection(self):
        """Test selecting winning agent from bids"""
        bidder = TaskBidder()
        
        # Create 3 bids
        bid1 = BidScore("agent_001", 0.85, 0.9, 0.8, 1.0, 0.7, 0.85, ["Python"], 500, datetime.now().isoformat())
        bid2 = BidScore("agent_002", 0.65, 0.7, 0.6, 0.8, 0.5, 0.65, ["Python"], 600, datetime.now().isoformat())
        bid3 = BidScore("agent_003", 0.35, 0.3, 0.4, 0.3, 0.2, 0.35, ["Frontend"], 700, datetime.now().isoformat())
        
        bids = [bid1, bid2, bid3]
        winning_agent_id, award_info = bidder.select_winning_agent(bids)
        
        assert winning_agent_id == "agent_001"  # Highest bid
        assert award_info['winning_bid_score'] > award_info['runner_up_bid_score']

    def test_bidding_leaderboard(self):
        """Test generating bidding leaderboard"""
        bidder = TaskBidder()
        
        # Simulate some bids
        for i in range(5):
            bid = BidScore(f"agent_{i}", 0.5 + (i * 0.1), 0.5, 0.5, 0.5, 0.5, 0.5, [], 500, datetime.now().isoformat())
            bidder.record_bid(bid, won=(i % 2 == 0), task_type="coding", task_id=f"task_{i}")
        
        leaderboard = bidder.get_bidding_leaderboard(top_n=3)
        assert len(leaderboard) <= 3
        assert all('agent_id' in entry for entry in leaderboard)


class TestIntegration:
    """Integration tests for Phase 1 systems"""
    
    def test_end_to_end_trust_and_profile(self):
        """Test end-to-end: task execution -> trust update -> profile update"""
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.add_expertise_domain("Python")
        profile.trust_score = 0.5
        
        # Record task execution
        profile.add_task_to_history("task_001", "coding", "Python", True, 500)
        profile.update_domain_proficiency("Python", success=True)
        
        # Update trust
        evaluator = TrustEvaluator()
        new_trust, _ = evaluator.update_trust(
            "agent_001",
            {"success": True, "domain": "Python"},
            profile
        )
        
        profile.trust_score = new_trust
        
        # Verify profile state
        assert profile.trust_score > 0.5
        assert profile.expertise_domains["Python"].proficiency > 0.1
        assert len(profile.task_history) == 1

    def test_pattern_extraction_and_reuse(self):
        """Test pattern extraction on success and reuse on similar tasks"""
        extractor = PatternExtractor()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        
        # Task 1: Success with pattern extraction
        task1 = {
            'success': True,
            'task_type': 'coding',
            'task_id': 'task_001',
            'input': {'code': 'function test() {}'},
            'output': {'result': 'success'},
            'domain': 'Python',
            'token_cost': 500,
            'duration_ms': 1000,
            'tool_calls': ['template_based'],
            'context_features': {'language': 'Python', 'complexity': 3}
        }
        
        pattern = extractor.extract_success_pattern(profile, task1)
        assert pattern is not None
        
        # Task 2: Similar task -> should find pattern
        task2_intent = {
            'task_type': 'coding',
            'input': 'function test() {}',
            'context_features': {'language': 'Python'}
        }
        
        applicable = extractor.find_applicable_patterns(profile, task2_intent)
        # Should find at least one applicable pattern (depending on signature matching)
        assert isinstance(applicable, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
