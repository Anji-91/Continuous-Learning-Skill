"""
Task Bidding System
Agents compete to be assigned tasks based on their expertise, trust, and resource availability.
Implements fair, transparent competition that drives specialization and accountability.
"""

import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import asyncio

logger = logging.getLogger("cos.orchestrator.task_bidder")


@dataclass
class BidScore:
    """Represents an agent's bid for a task."""
    agent_id: str
    bid_score: float  # 0.0 - 1.0
    trust_component: float
    expertise_component: float
    resource_component: float
    pattern_match_component: float
    confidence: float
    specialty_domains: List[str]
    estimated_token_cost: int
    bid_timestamp: str

    def to_dict(self) -> Dict:
        return {
            'agent_id': self.agent_id,
            'bid_score': self.bid_score,
            'trust_component': self.trust_component,
            'expertise_component': self.expertise_component,
            'resource_component': self.resource_component,
            'pattern_match_component': self.pattern_match_component,
            'confidence': self.confidence,
            'specialty_domains': self.specialty_domains,
            'estimated_token_cost': self.estimated_token_cost,
            'bid_timestamp': self.bid_timestamp
        }


class TaskBidder:
    """
    Manages competitive bidding process where agents bid for task assignments.
    Scoring considers trust, domain expertise, resource availability, and pattern matching.
    """
    
    # Scoring weights (must sum to 1.0)
    TRUST_WEIGHT = 0.30          # Agent's historical trust score
    EXPERTISE_WEIGHT = 0.35      # Domain proficiency for task
    RESOURCE_WEIGHT = 0.15       # Available tokens/slots
    PATTERN_MATCH_WEIGHT = 0.20  # Has solved similar task before
    
    # Thresholds
    MIN_BID_THRESHOLD = 0.4      # Minimum bid score to be considered
    BID_WAIT_TIME_MS = 50        # Time to collect all bids
    
    def __init__(self, memory_manager=None):
        """
        Initialize TaskBidder.
        
        Args:
            memory_manager: Optional reference to memory manager for pattern lookup
        """
        self.memory_manager = memory_manager
        self.bid_history: List[Dict] = []  # For analysis
        self.agent_award_counts: Dict[str, int] = {}  # Track which agents win most

    def calculate_bid(self, agent_id: str, agent_profile, task_intent: Dict,
                     available_agents: Dict[str, int] = None) -> BidScore:
        """
        Calculate bid score for an agent for a specific task.
        
        Args:
            agent_id: Agent identifier
            agent_profile: AgentProfile object with expertise/trust/patterns
            task_intent: Dict with:
                - 'task_type': category (e.g., 'coding', 'planning')
                - 'domain': primary domain (e.g., 'backend', 'frontend')
                - 'complexity': task complexity estimate (1-10)
                - 'urgency': urgency (0.0-1.0)
            available_agents: Dict[agent_id -> current_load] for resource contention
        
        Returns:
            BidScore object
        """
        # 1. TRUST COMPONENT (0.3 weight)
        trust_component = agent_profile.trust_score
        
        # 2. EXPERTISE COMPONENT (0.35 weight)
        domain = task_intent.get('domain', 'general')
        domain_proficiency = agent_profile.get_domain_proficiency(domain)
        
        # Boost if agent specializes in this domain
        if domain_proficiency > 0.7:
            expertise_component = min(1.0, domain_proficiency + 0.2)
        elif domain_proficiency > 0.5:
            expertise_component = domain_proficiency
        else:
            # Agent lacks expertise but can still learn
            expertise_component = domain_proficiency * 0.8
        
        # 3. RESOURCE COMPONENT (0.15 weight)
        # Check current utilization
        if available_agents:
            agent_load = available_agents.get(agent_id, 0)
            # Assume max_parallel_tasks = 3
            utilization = min(agent_load / 3.0, 1.0)
            resource_component = 1.0 - (utilization * 0.5)  # Slight penalty for high load
        else:
            resource_component = 1.0  # Assume resources available
        
        # 4. PATTERN MATCH COMPONENT (0.2 weight)
        pattern_match_component = self._calculate_pattern_match_score(
            agent_profile, task_intent
        )
        
        # Calculate composite bid score
        bid_score = (
            (trust_component * self.TRUST_WEIGHT) +
            (expertise_component * self.EXPERTISE_WEIGHT) +
            (resource_component * self.RESOURCE_WEIGHT) +
            (pattern_match_component * self.PATTERN_MATCH_WEIGHT)
        )
        
        # Confidence: high if multiple factors align, low if mixed
        factors_agreement = len([x for x in [
            trust_component > 0.6,
            expertise_component > 0.6,
            resource_component > 0.6,
            pattern_match_component > 0.5
        ] if x]) / 4.0
        
        confidence = (bid_score * 0.6) + (factors_agreement * 0.4)
        
        # Extract specialty domains
        specialty_domains = [d for d, p in agent_profile.expertise_domains.items() 
                           if p.proficiency > 0.7]
        
        # Estimate token cost (simplified)
        complexity = task_intent.get('complexity', 5)
        estimated_tokens = 500 + (complexity * 200)
        
        return BidScore(
            agent_id=agent_id,
            bid_score=bid_score,
            trust_component=trust_component,
            expertise_component=expertise_component,
            resource_component=resource_component,
            pattern_match_component=pattern_match_component,
            confidence=confidence,
            specialty_domains=specialty_domains,
            estimated_token_cost=estimated_tokens,
            bid_timestamp=datetime.now().isoformat()
        )

    def select_winning_agent(self, bids: List[BidScore]) -> Tuple[Optional[str], Dict]:
        """
        Select winning agent from bid list.
        
        Args:
            bids: List of BidScore objects from competing agents
        
        Returns:
            Tuple of (winning_agent_id, award_info_dict)
        """
        if not bids:
            return None, {'error': 'no_bids_received'}
        
        # Filter by minimum threshold
        qualified_bids = [b for b in bids if b.bid_score >= self.MIN_BID_THRESHOLD]
        
        if not qualified_bids:
            logger.warning(f"No qualified bids (all below {self.MIN_BID_THRESHOLD} threshold). "
                          f"Best bid: {bids[0].agent_id} ({bids[0].bid_score:.3f})")
            qualified_bids = [max(bids, key=lambda b: b.bid_score)]
        
        # Winner: highest bid score
        winner = max(qualified_bids, key=lambda b: b.bid_score)
        
        # Track award
        self.agent_award_counts[winner.agent_id] = self.agent_award_counts.get(winner.agent_id, 0) + 1
        
        award_info = {
            'winning_agent_id': winner.agent_id,
            'winning_bid_score': winner.bid_score,
            'confidence': winner.confidence,
            'runner_up_agent_id': qualified_bids[1].agent_id if len(qualified_bids) > 1 else None,
            'runner_up_bid_score': qualified_bids[1].bid_score if len(qualified_bids) > 1 else 0.0,
            'num_qualified_bidders': len(qualified_bids),
            'total_bidders': len(bids),
            'award_timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"Task awarded to {winner.agent_id} (bid: {winner.bid_score:.3f}, "
                   f"confidence: {winner.confidence:.3f}) | "
                   f"Competitors: {len(bids)} | Qualified: {len(qualified_bids)}")
        
        return winner.agent_id, award_info

    def analyze_bidding_pattern(self, agent_id: str) -> Dict:
        """
        Analyze bidding patterns for an agent to detect gaming or monopoly.
        
        Args:
            agent_id: Agent identifier
        
        Returns:
            Dict with: 'win_rate', 'avg_bid_score', 'consistency', 'flags'
        """
        agent_bids = [b for b in self.bid_history if b.get('agent_id') == agent_id]
        
        if not agent_bids:
            return {'error': 'no_bidding_history'}
        
        win_count = sum(1 for b in agent_bids if b.get('won', False))
        win_rate = win_count / len(agent_bids) if agent_bids else 0.0
        
        bid_scores = [b.get('bid_score', 0) for b in agent_bids]
        avg_bid = sum(bid_scores) / len(bid_scores) if bid_scores else 0.0
        
        # Consistency: std dev of bid scores
        if len(bid_scores) > 1:
            mean = avg_bid
            variance = sum((x - mean) ** 2 for x in bid_scores) / len(bid_scores)
            consistency = 1.0 - min(variance, 1.0)  # Low variance = high consistency
        else:
            consistency = 1.0
        
        # Flags: detect problematic patterns
        flags = []
        if win_rate > 0.8:
            flags.append('monopoly_risk')
        if win_rate < 0.1 and len(agent_bids) > 5:
            flags.append('underperforming')
        if consistency < 0.3:
            flags.append('erratic_bidding')
        
        return {
            'agent_id': agent_id,
            'win_rate': win_rate,
            'avg_bid_score': avg_bid,
            'consistency': consistency,
            'total_bids': len(agent_bids),
            'wins': win_count,
            'flags': flags
        }

    def get_bidding_leaderboard(self, top_n: int = 10) -> List[Dict]:
        """
        Get leaderboard of agents by award count and bid success.
        
        Args:
            top_n: Top N agents to return
        
        Returns:
            List of agent stats, sorted by performance
        """
        leaderboard = []
        for agent_id, award_count in self.agent_award_counts.items():
            pattern = self.analyze_bidding_pattern(agent_id)
            leaderboard.append({
                'agent_id': agent_id,
                'awards_won': award_count,
                'win_rate': pattern.get('win_rate', 0),
                'avg_bid_score': pattern.get('avg_bid_score', 0),
                'consistency': pattern.get('consistency', 0),
                'flags': pattern.get('flags', [])
            })
        
        # Sort by awards won, then by avg bid score
        leaderboard.sort(key=lambda x: (x['awards_won'], x['avg_bid_score']), reverse=True)
        return leaderboard[:top_n]

    def record_bid(self, bid: BidScore, won: bool, task_type: str, task_id: str):
        """Record bid outcome for analysis."""
        self.bid_history.append({
            'agent_id': bid.agent_id,
            'bid_score': bid.bid_score,
            'confidence': bid.confidence,
            'won': won,
            'task_type': task_type,
            'task_id': task_id,
            'timestamp': datetime.now().isoformat()
        })
        # Keep only recent history
        if len(self.bid_history) > 1000:
            self.bid_history = self.bid_history[-1000:]

    @staticmethod
    def _calculate_pattern_match_score(agent_profile, task_intent: Dict) -> float:
        """
        Calculate how well agent's patterns match the task.
        
        Args:
            agent_profile: AgentProfile with patterns
            task_intent: Task description
        
        Returns:
            Score 0.0 - 1.0
        """
        task_type = task_intent.get('task_type')
        
        # Count matching success patterns
        matching_patterns = agent_profile.get_matching_patterns(task_type, {}, success_only=True)
        
        if not matching_patterns:
            return 0.1  # No patterns, slight penalty but not disqualifying
        
        # Higher confidence patterns are better matches
        avg_confidence = sum(p.confidence for p in matching_patterns[:3]) / min(3, len(matching_patterns))
        return min(avg_confidence, 1.0)


# Global singleton
_task_bidder_instance: Optional[TaskBidder] = None


def get_task_bidder(memory_manager=None) -> TaskBidder:
    """Get or create global TaskBidder instance."""
    global _task_bidder_instance
    if _task_bidder_instance is None:
        _task_bidder_instance = TaskBidder(memory_manager)
    return _task_bidder_instance
