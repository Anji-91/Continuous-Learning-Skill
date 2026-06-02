"""
Decision Voting System
Enables multi-agent consensus-based decisions for critical issues.
Higher-trust agents have more influence on decisions.
"""

import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

logger = logging.getLogger("cos.orchestrator.consensus")


class DecisionType(Enum):
    """Type of decision being voted on."""
    ARCHITECTURE = "architecture"      # System design changes
    SECURITY = "security"              # Security-related decisions
    RESOURCE_ALLOCATION = "resource_allocation"
    STRATEGY_CHANGE = "strategy_change"
    AGENT_RETIREMENT = "agent_retirement"
    CUSTOM = "custom"


@dataclass
class Vote:
    """Represents a single agent's vote on a decision."""
    agent_id: str
    agent_type: str
    option: str  # Which option the agent voted for
    confidence: float  # 0.0-1.0, agent's confidence in this vote
    trust_score: float  # Agent's trust score (weight)
    reasoning: str  # Why agent chose this option
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()
    
    @property
    def weighted_vote(self) -> float:
        """Vote weight = trust_score * confidence."""
        return self.trust_score * self.confidence


@dataclass
class ConsensusResult:
    """Result of a consensus vote."""
    decision_id: str
    decision_type: DecisionType
    question: str
    options: List[str]
    chosen_option: str
    confidence: float  # Overall confidence in decision
    total_votes: int
    vote_breakdown: Dict[str, float]  # option -> vote_weight_sum
    dissenting_agents: List[Tuple[str, str]]  # (agent_id, option) for agents who voted differently
    reasoning_summary: str
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


class ConsensusEngine:
    """
    Manages consensus-based decision making among agents.
    Used for critical decisions that benefit from multi-perspective analysis.
    """
    
    def __init__(self, min_voters: int = 3, confidence_threshold: float = 0.7):
        """
        Initialize consensus engine.
        
        Args:
            min_voters: Minimum agents needed for valid vote
            confidence_threshold: Minimum confidence to consider decision valid
        """
        self.min_voters = min_voters
        self.confidence_threshold = confidence_threshold
        self.decision_history: List[ConsensusResult] = []
        
        logger.info(f"ConsensusEngine initialized: min_voters={min_voters}, "
                   f"threshold={confidence_threshold}")
    
    async def request_consensus(self, decision_id: str, decision_type: DecisionType,
                               question: str, options: List[str],
                               voting_agents: List[Tuple[str, any]]) -> Optional[ConsensusResult]:
        """
        Request consensus decision from voting agents.
        
        Args:
            decision_id: Unique decision identifier
            decision_type: Type of decision (ARCHITECTURE, SECURITY, etc.)
            question: Question being decided
            options: List of options to choose from
            voting_agents: List of (agent_id, agent_object) tuples
        
        Returns:
            ConsensusResult with decision or None if insufficient votes
        """
        if len(voting_agents) < self.min_voters:
            logger.warning(f"Insufficient voters for decision {decision_id}: "
                          f"{len(voting_agents)} < {self.min_voters}")
            return None
        
        logger.info(f"Requesting consensus for {decision_id} ({decision_type.value}): {question}")
        
        # Collect votes
        votes: List[Vote] = []
        
        for agent_id, agent in voting_agents:
            vote = await self._request_agent_vote(agent_id, agent, question, options)
            if vote:
                votes.append(vote)
        
        if len(votes) < self.min_voters:
            logger.warning(f"Received {len(votes)} votes, need {self.min_voters}")
            return None
        
        # Calculate results
        result = self._tally_votes(decision_id, decision_type, question, options, votes)
        
        # Record decision
        self.decision_history.append(result)
        
        logger.info(f"Consensus reached for {decision_id}: {result.chosen_option} "
                   f"(confidence={result.confidence:.2f})")
        
        return result
    
    async def _request_agent_vote(self, agent_id: str, agent,
                                 question: str, options: List[str]) -> Optional[Vote]:
        """
        Request a single agent's vote on a decision.
        
        Args:
            agent_id: Agent identifier
            agent: Agent object
            question: Question being voted on
            options: Available options
        
        Returns:
            Vote object or None if agent declines to vote
        """
        try:
            # In real system, would call agent's voting method
            # For now, mock based on agent type and expertise
            
            # Get agent's trust score and type
            trust_score = agent.profile.trust_score if hasattr(agent, 'profile') else 0.5
            agent_type = agent.agent_type if hasattr(agent, 'agent_type') else 'unknown'
            
            # Agent chooses based on expertise and question
            choice = self._determine_agent_choice(agent, question, options)
            
            if choice is None:
                return None
            
            confidence = 0.7 + (trust_score * 0.2)  # Higher trust = higher confidence
            
            vote = Vote(
                agent_id=agent_id,
                agent_type=agent_type,
                option=choice,
                confidence=confidence,
                trust_score=trust_score,
                reasoning=f"{agent_type} recommends {choice} based on expertise"
            )
            
            logger.debug(f"Agent {agent_id} voted: {choice} (confidence={confidence:.2f})")
            return vote
        
        except Exception as e:
            logger.error(f"Failed to get vote from {agent_id}: {e}")
            return None
    
    def _tally_votes(self, decision_id: str, decision_type: DecisionType,
                    question: str, options: List[str], votes: List[Vote]) -> ConsensusResult:
        """
        Tally votes and determine consensus.
        
        Args:
            decision_id: Decision identifier
            decision_type: Type of decision
            question: Question
            options: Available options
            votes: List of votes cast
        
        Returns:
            ConsensusResult
        """
        # Calculate weighted vote totals
        vote_breakdown = {option: 0.0 for option in options}
        
        for vote in votes:
            vote_breakdown[vote.option] += vote.weighted_vote
        
        # Find winning option (highest weighted vote)
        chosen_option = max(vote_breakdown.items(), key=lambda x: x[1])[0]
        
        # Calculate overall confidence
        # Confidence based on: margin of victory, voter trust levels, consensus agreement
        total_weight = sum(v.weighted_vote for v in votes)
        
        if total_weight == 0:
            confidence = 0.0
        else:
            winning_weight = vote_breakdown[chosen_option]
            margin = winning_weight / total_weight
            
            # Consensus agreement: how many voted for winner?
            votes_for_winner = sum(1 for v in votes if v.option == chosen_option)
            agreement_rate = votes_for_winner / len(votes)
            
            # Confidence = weighted vote margin + agreement rate
            confidence = (margin * 0.6) + (agreement_rate * 0.4)
        
        # Find dissenting agents
        dissenting = [
            (v.agent_id, v.option)
            for v in votes
            if v.option != chosen_option
        ]
        
        # Generate reasoning summary
        reasoning = self._generate_reasoning_summary(votes, chosen_option, vote_breakdown)
        
        return ConsensusResult(
            decision_id=decision_id,
            decision_type=decision_type,
            question=question,
            options=options,
            chosen_option=chosen_option,
            confidence=confidence,
            total_votes=len(votes),
            vote_breakdown=vote_breakdown,
            dissenting_agents=dissenting,
            reasoning_summary=reasoning
        )
    
    def _determine_agent_choice(self, agent, question: str, options: List[str]) -> Optional[str]:
        """
        Determine which option an agent would choose.
        
        Args:
            agent: Agent object
            question: Question being voted on
            options: Available options
        
        Returns:
            Chosen option or None if agent abstains
        """
        # Simple heuristic: agent chooses based on expertise
        # In reality, would call agent's voting method
        
        if not options:
            return None
        
        # For now, return first option (most conservative)
        # In real system, agent would analyze question + options
        return options[0]
    
    def _generate_reasoning_summary(self, votes: List[Vote], chosen: str,
                                   vote_breakdown: Dict[str, float]) -> str:
        """Generate summary of reasoning for decision."""
        vote_count = {choice: 0 for choice in vote_breakdown.keys()}
        
        for vote in votes:
            if vote.option in vote_count:
                vote_count[vote.option] += 1
        
        summary = f"Decision: {chosen}. Vote breakdown: "
        summary += ", ".join([
            f"{option}({count})" for option, count in vote_count.items()
        ])
        
        return summary
    
    def get_decision_history(self, limit: int = 10) -> List[ConsensusResult]:
        """Get recent consensus decisions."""
        return self.decision_history[-limit:]
    
    def get_decision_stats(self) -> Dict:
        """Get statistics about consensus decisions."""
        if not self.decision_history:
            return {
                'total_decisions': 0,
                'avg_confidence': 0.0,
                'avg_votes': 0
            }
        
        decisions = self.decision_history
        avg_confidence = sum(d.confidence for d in decisions) / len(decisions)
        avg_votes = sum(d.total_votes for d in decisions) / len(decisions)
        
        decision_types = {}
        for d in decisions:
            dtype = d.decision_type.value
            decision_types[dtype] = decision_types.get(dtype, 0) + 1
        
        return {
            'total_decisions': len(decisions),
            'avg_confidence': avg_confidence,
            'avg_votes': avg_votes,
            'decision_type_breakdown': decision_types,
            'high_confidence_decisions': sum(1 for d in decisions if d.confidence >= 0.85)
        }


# Global singleton
_consensus_engine: Optional[ConsensusEngine] = None


def get_consensus_engine(min_voters: int = 3,
                        confidence_threshold: float = 0.7) -> ConsensusEngine:
    """Get or create global ConsensusEngine instance."""
    global _consensus_engine
    if _consensus_engine is None:
        _consensus_engine = ConsensusEngine(min_voters, confidence_threshold)
    return _consensus_engine
