"""
Phase 1 Validation Script
Simple test runner without pytest dependency.
Run with: python validate_phase1.py
"""

import sys
import traceback
from datetime import datetime
from pathlib import Path

# Add COS to path
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.profile import AgentProfile, ExpertiseDomain
from agents.trust_evolution import TrustEvaluator
from agents.pattern_mining import PatternExtractor
from core.orchestrator.task_bidder import TaskBidder

class ValidationRunner:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
    
    def test(self, name, func):
        """Run a single test."""
        try:
            func()
            print(f"[PASS] {name}")
            self.passed += 1
        except AssertionError as e:
            print(f"[FAIL] {name}: {e}")
            self.failed += 1
            self.errors.append((name, str(e)))
        except Exception as e:
            print(f"[FAIL] {name}: {type(e).__name__}: {e}")
            self.failed += 1
            self.errors.append((name, traceback.format_exc()))
    
    def summary(self):
        """Print test summary."""
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"PHASE 1 VALIDATION SUMMARY")
        print(f"{'='*60}")
        print(f"Total Tests: {total}")
        print(f"Passed: {self.passed}")
        print(f"Failed: {self.failed}")
        
        if self.errors:
            print(f"\nFailed Tests:")
            for name, error in self.errors:
                print(f"  - {name}")
                print(f"    {error[:100]}...")
        
        print(f"{'='*60}\n")
        return self.failed == 0


def main():
    runner = ValidationRunner()
    
    print("=" * 60)
    print("PHASE 1 VALIDATION TESTS")
    print("=" * 60)
    print()
    
    # Test 1: Agent Profile Creation
    def test_profile_creation():
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        assert profile.agent_id == "agent_001"
        assert profile.agent_type == "coder"
        assert profile.trust_score == 0.5
    
    runner.test("Profile Creation", test_profile_creation)
    
    # Test 2: Expertise Domain Addition
    def test_add_domain():
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        domain = profile.add_expertise_domain("Python")
        assert domain.domain_name == "Python"
        assert "Python" in profile.expertise_domains
    
    runner.test("Add Expertise Domain", test_add_domain)
    
    # Test 3: Domain Proficiency Update
    def test_domain_proficiency():
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.add_expertise_domain("Python")
        
        # Simulate 8 successes
        for _ in range(8):
            profile.update_domain_proficiency("Python", success=True)
        
        prof = profile.expertise_domains["Python"]
        assert prof.total_tasks == 8
        assert prof.successful_tasks == 8
        assert prof.proficiency > 0.5  # Should be reasonably high
    
    runner.test("Domain Proficiency Tracking", test_domain_proficiency)
    
    # Test 4: Task History
    def test_task_history():
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.add_task_to_history("task_001", "coding", "Python", True, 500)
        profile.add_task_to_history("task_002", "coding", "Python", False, 600)
        assert len(profile.task_history) == 2
        assert profile.task_history[0]['success'] == True
        assert profile.task_history[1]['success'] == False
    
    runner.test("Task History Recording", test_task_history)
    
    # Test 5: Recent Success Rate
    def test_success_rate():
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        for i in range(7):
            profile.add_task_to_history(f"task_{i}", "coding", "Python", True)
        for i in range(3):
            profile.add_task_to_history(f"task_{7+i}", "coding", "Python", False)
        
        success_rate = profile.get_recent_success_rate(last_n=10)
        assert abs(success_rate - 0.7) < 0.01
    
    runner.test("Recent Success Rate Calculation", test_success_rate)
    
    # Test 6: Trust Evolution - Success
    def test_trust_success():
        evaluator = TrustEvaluator()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.trust_score = 0.5
        
        new_trust, details = evaluator.update_trust("agent_001", {"success": True}, profile)
        assert new_trust > 0.5
        assert new_trust < 1.0
        assert details['success'] == True
    
    runner.test("Trust Increase on Success", test_trust_success)
    
    # Test 7: Trust Evolution - Failure
    def test_trust_failure():
        evaluator = TrustEvaluator()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.trust_score = 0.8
        
        new_trust, details = evaluator.update_trust("agent_001", {"success": False}, profile)
        assert new_trust < 0.8
        assert new_trust >= evaluator.MIN_TRUST
        assert details['success'] == False
    
    runner.test("Trust Decrease on Failure", test_trust_failure)
    
    # Test 8: Trust Asymptotic Convergence
    def test_trust_convergence():
        evaluator = TrustEvaluator()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.trust_score = 0.5
        
        for _ in range(10):
            new_trust, _ = evaluator.update_trust("agent_001", {"success": True}, profile)
            profile.trust_score = new_trust
        
        assert profile.trust_score > 0.9  # Should approach 1.0
    
    runner.test("Trust Asymptotic Convergence", test_trust_convergence)
    
    # Test 9: Pattern Extraction
    def test_pattern_extract():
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
        assert len(profile.success_patterns) == 1
    
    runner.test("Pattern Extraction on Success", test_pattern_extract)
    
    # Test 10: Failure Pattern Extraction
    def test_failure_pattern():
        extractor = PatternExtractor()
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        
        failure_result = {
            'success': False,
            'task_type': 'coding',
            'task_id': 'task_002',
            'error_type': 'syntax_error',
            'error_message': 'Invalid syntax',
            'root_cause': 'missing_parenthesis',
            'input': {'code': 'function test() {'},
            'context_features': {'language': 'Python'}
        }
        
        pattern = extractor.extract_failure_pattern(
            profile,
            failure_result,
            recovery_strategy="add_parenthesis"
        )
        
        assert pattern is not None
        assert pattern.outcome == 'failure'
        assert len(profile.failure_patterns) == 1
    
    runner.test("Pattern Extraction on Failure", test_failure_pattern)
    
    # Test 11: Task Bidding
    def test_bidding():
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
        assert bid is not None
        assert 0.0 <= bid.bid_score <= 1.0
        assert bid.trust_component > 0.8
        assert bid.expertise_component > 0.7
    
    runner.test("Task Bidding Score Calculation", test_bidding)
    
    # Test 12: Cross-Domain Learning
    def test_cross_domain():
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.add_expertise_domain("Backend")
        
        # Add 12 successes to push proficiency above 0.7
        for _ in range(12):
            profile.update_domain_proficiency("Backend", success=True)
        
        backend_prof = profile.expertise_domains["Backend"].proficiency
        assert backend_prof > 0.7, f"Backend proficiency {backend_prof} not > 0.7"
        
        # Cross-learn to related domain
        profile.update_domain_proficiency("Backend", success=True, related_domains=["DevOps"])
        assert "DevOps" in profile.expertise_domains, "DevOps domain not created"
    
    runner.test("Cross-Domain Learning", test_cross_domain)
    
    # Test 13: Profile Serialization
    def test_serialization():
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        profile.add_expertise_domain("Python")
        profile.trust_score = 0.8
        
        profile_dict = profile.to_dict()
        assert profile_dict['agent_id'] == "agent_001"
        assert profile_dict['trust_score'] == 0.8
        assert "Python" in profile_dict['expertise_domains']
    
    runner.test("Profile Serialization", test_serialization)
    
    # Test 14: Pattern Frequency Tracking
    def test_pattern_frequency():
        profile = AgentProfile(agent_id="agent_001", agent_type="coder")
        features = {"task_type": "write_function", "language": "Python"}
        
        # Add same pattern twice
        pattern1 = profile.add_success_pattern("coding", features, token_cost=500)
        pattern2 = profile.add_success_pattern("coding", features, token_cost=500)
        
        # Should have incremented frequency, not added duplicate
        assert len(profile.success_patterns) == 1
        assert profile.success_patterns[0].frequency == 2
    
    runner.test("Pattern Frequency Tracking", test_pattern_frequency)
    
    # Test 15: Domain Proficiency Calculation
    def test_proficiency_calculation():
        domain = ExpertiseDomain(domain_name="Python")
        domain.total_tasks = 10
        domain.successful_tasks = 8
        domain.update_proficiency()
        
        # Proficiency = success_rate * domain_maturity
        # Domain maturity = min(10/20, 1.0) = 0.5
        # Proficiency = 0.8 * (0.5 + 0.5 * 0.5) = 0.8 * 0.75 = 0.6
        expected = 0.8 * (0.5 + 0.5 * min(10/20, 1.0))
        assert abs(domain.proficiency - expected) < 0.01
    
    runner.test("Domain Proficiency Calculation", test_proficiency_calculation)
    
    # Print summary
    success = runner.summary()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
