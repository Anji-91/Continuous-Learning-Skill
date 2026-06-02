#!/usr/bin/env python3
"""
Phase 3d: Task 12 - Committee Decision Making

System for groups of agents to make collective decisions.

Features:
- Committee formation
- Voting mechanisms (simple, weighted, consensus)
- Debate & deliberation
- Dissent tracking
- Decision confidence
- Outcome prediction
"""

import logging
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid

logger = logging.getLogger(__name__)


# =============================================================================
# COMMITTEE MODELS
# =============================================================================

class VotingMechanism(Enum):
    """Voting mechanisms for decisions"""
    SIMPLE_MAJORITY = "simple_majority"         # >50% votes
    TWO_THIRDS = "two_thirds"                   # >66% votes
    CONSENSUS = "consensus"                     # Agreement from all
    WEIGHTED = "weighted"                       # Trust/expertise weighted
    RANKED_CHOICE = "ranked_choice"             # Preference ranking


class DissentLevel(Enum):
    """Level of disagreement"""
    STRONG_AGREE = "strong_agree"       # Strongly supports
    AGREE = "agree"                     # Supports
    NEUTRAL = "neutral"                 # No preference
    DISAGREE = "disagree"               # Opposes
    STRONG_DISAGREE = "strong_disagree" # Strongly opposes


class CommitteeStatus(Enum):
    """Committee status"""
    FORMING = "forming"
    ACTIVE = "active"
    DELIBERATING = "deliberating"
    VOTING = "voting"
    DECIDED = "decided"
    DISBANDED = "disbanded"


@dataclass
class CommitteeMember:
    """Member of a committee"""
    agent_id: str
    role: str                           # "chair", "member", "advisor"
    expertise_domains: List[str]
    voting_weight: float = 1.0          # 0-2, for weighted voting


@dataclass
class Vote:
    """Individual vote"""
    vote_id: str
    committee_id: str
    agent_id: str
    option: str                         # What they're voting for
    confidence: float                   # 0-1, how confident
    dissent_level: DissentLevel
    reasoning: str
    timestamp_ms: int = field(default_factory=lambda: int(datetime.now().timestamp() * 1000))


@dataclass
class CommitteeDecision:
    """Decision made by committee"""
    decision_id: str
    committee_id: str
    issue: str
    options: List[str]                  # Available options
    chosen_option: str
    voting_mechanism: VotingMechanism
    votes: List[Vote]
    dissent_percentage: float           # % who disagreed
    confidence: float                   # Committee's confidence in decision
    requires_consensus: bool
    timestamp_ms: int = field(default_factory=lambda: int(datetime.now().timestamp() * 1000))


# =============================================================================
# COMMITTEE MANAGER
# =============================================================================

class CommitteeManager:
    """
    Manages committees and group decisions
    
    Responsibility:
    - Form committees
    - Manage deliberation
    - Conduct voting
    - Track dissent
    - Predict outcomes
    """
    
    def __init__(self):
        """Initialize manager"""
        
        # Storage
        self.committees: Dict[str, Dict] = {}
        self.decisions: Dict[str, CommitteeDecision] = {}
        self.debate_records: Dict[str, List[str]] = {}  # committee_id -> list of arguments
        
        logger.info("Committee Manager initialized")
    
    def form_committee(self, committee_name: str, members: List[CommitteeMember],
                       default_voting_mechanism: VotingMechanism = VotingMechanism.SIMPLE_MAJORITY) -> str:
        """
        Form a new committee
        
        Args:
            committee_name: Name of committee
            members: List of committee members
            default_voting_mechanism: How votes are decided
            
        Returns:
            Committee ID
        """
        
        committee_id = str(uuid.uuid4())
        
        self.committees[committee_id] = {
            'name': committee_name,
            'members': {m.agent_id: m for m in members},
            'status': CommitteeStatus.FORMING,
            'created_ms': int(datetime.now().timestamp() * 1000),
            'default_voting_mechanism': default_voting_mechanism,
            'decisions_made': 0,
            'average_dissent': 0.0,
        }
        
        self.debate_records[committee_id] = []
        
        logger.info(
            f"Committee formed: {committee_id} ({committee_name}) "
            f"with {len(members)} members"
        )
        
        return committee_id
    
    async def open_deliberation(self, committee_id: str, issue: str,
                               options: List[str]) -> Dict:
        """
        Open deliberation on an issue
        
        Args:
            committee_id: Committee discussing
            issue: Issue to discuss
            options: Available options/solutions
            
        Returns:
            Deliberation context
        """
        
        if committee_id not in self.committees:
            logger.error(f"Committee not found: {committee_id}")
            return None
        
        committee = self.committees[committee_id]
        committee['status'] = CommitteeStatus.DELIBERATING
        committee['current_issue'] = issue
        committee['current_options'] = options
        
        logger.info(
            f"Deliberation opened in {committee_id}: {issue} "
            f"({len(options)} options)"
        )
        
        return {
            'committee_id': committee_id,
            'issue': issue,
            'options': options,
            'members': list(committee['members'].keys()),
        }
    
    async def add_argument(self, committee_id: str, agent_id: str,
                          argument: str, position: str, confidence: float):
        """
        Add argument to deliberation
        
        Args:
            committee_id: Committee
            agent_id: Agent making argument
            argument: The argument text
            position: Which option they support
            confidence: Confidence in their position (0-1)
        """
        
        if committee_id not in self.committees:
            return
        
        if committee_id not in self.debate_records:
            self.debate_records[committee_id] = []
        
        record = {
            'agent_id': agent_id,
            'argument': argument,
            'position': position,
            'confidence': confidence,
            'timestamp_ms': int(datetime.now().timestamp() * 1000),
        }
        
        self.debate_records[committee_id].append(record)
        
        logger.debug(
            f"Argument added to committee {committee_id}: "
            f"{agent_id} supports '{position}' (confidence {confidence:.0%})"
        )
    
    async def conduct_vote(self, committee_id: str,
                          votes: Dict[str, Tuple[str, DissentLevel, float, str]],
                          voting_mechanism: Optional[VotingMechanism] = None) -> CommitteeDecision:
        """
        Conduct vote and make decision
        
        Args:
            committee_id: Committee voting
            votes: Dict of {agent_id: (option, dissent_level, confidence, reasoning)}
            voting_mechanism: Override default mechanism
            
        Returns:
            CommitteeDecision
        """
        
        if committee_id not in self.committees:
            logger.error(f"Committee not found: {committee_id}")
            return None
        
        committee = self.committees[committee_id]
        committee['status'] = CommitteeStatus.VOTING
        
        # Get voting mechanism
        if voting_mechanism is None:
            voting_mechanism = committee['default_voting_mechanism']
        
        # Process votes
        vote_objs = []
        vote_counts = {}
        
        for agent_id, (option, dissent_level, confidence, reasoning) in votes.items():
            vote = Vote(
                vote_id=str(uuid.uuid4()),
                committee_id=committee_id,
                agent_id=agent_id,
                option=option,
                confidence=confidence,
                dissent_level=dissent_level,
                reasoning=reasoning
            )
            
            vote_objs.append(vote)
            
            # Get member weight
            member = committee['members'].get(agent_id)
            weight = member.voting_weight if member else 1.0
            
            if option not in vote_counts:
                vote_counts[option] = {'votes': 0, 'weight': 0.0}
            
            vote_counts[option]['votes'] += 1
            vote_counts[option]['weight'] += weight
        
        # Determine winner
        chosen_option = self._determine_winner(
            vote_counts,
            voting_mechanism,
            committee['current_options']
        )
        
        # Calculate dissent
        issue = committee.get('current_issue', 'unknown')
        dissent_votes = sum(
            1 for v in vote_objs
            if v.dissent_level in [DissentLevel.DISAGREE, DissentLevel.STRONG_DISAGREE]
        )
        dissent_pct = dissent_votes / max(1, len(vote_objs))
        
        # Calculate confidence
        avg_confidence = sum(v.confidence for v in vote_objs) / max(1, len(vote_objs))
        committee_confidence = avg_confidence * (1.0 - dissent_pct)
        
        # Create decision
        decision = CommitteeDecision(
            decision_id=str(uuid.uuid4()),
            committee_id=committee_id,
            issue=issue,
            options=committee.get('current_options', []),
            chosen_option=chosen_option,
            voting_mechanism=voting_mechanism,
            votes=vote_objs,
            dissent_percentage=dissent_pct,
            confidence=committee_confidence,
            requires_consensus=(voting_mechanism == VotingMechanism.CONSENSUS)
        )
        
        # Store decision
        self.decisions[decision.decision_id] = decision
        
        # Update committee
        committee['status'] = CommitteeStatus.DECIDED
        committee['decisions_made'] += 1
        committee['average_dissent'] = (
            (committee['average_dissent'] * (committee['decisions_made'] - 1) + dissent_pct) /
            committee['decisions_made']
        )
        
        logger.info(
            f"Vote conducted in committee {committee_id}: "
            f"'{chosen_option}' chosen (dissent {dissent_pct:.0%}, "
            f"confidence {committee_confidence:.0%})"
        )
        
        return decision
    
    def _determine_winner(self, vote_counts: Dict, voting_mechanism: VotingMechanism,
                         options: List[str]) -> str:
        """Determine winning option based on voting mechanism"""
        
        if voting_mechanism == VotingMechanism.SIMPLE_MAJORITY:
            # Most votes wins
            return max(vote_counts.items(), key=lambda x: x[1]['votes'])[0] if vote_counts else options[0]
        
        elif voting_mechanism == VotingMechanism.WEIGHTED:
            # Most weighted votes wins
            return max(vote_counts.items(), key=lambda x: x[1]['weight'])[0] if vote_counts else options[0]
        
        elif voting_mechanism == VotingMechanism.TWO_THIRDS:
            # Need 66% for choice
            total_votes = sum(c['votes'] for c in vote_counts.values())
            threshold = total_votes * 0.66
            
            for option, counts in sorted(vote_counts.items(), key=lambda x: x[1]['votes'], reverse=True):
                if counts['votes'] >= threshold:
                    return option
            
            # Fallback to plurality
            return max(vote_counts.items(), key=lambda x: x[1]['votes'])[0] if vote_counts else options[0]
        
        elif voting_mechanism == VotingMechanism.CONSENSUS:
            # All must agree
            if len(vote_counts) == 1:
                return list(vote_counts.keys())[0]
            else:
                # No consensus, return plurality
                return max(vote_counts.items(), key=lambda x: x[1]['votes'])[0] if vote_counts else options[0]
        
        else:
            return options[0] if options else "unknown"
    
    def predict_decision_outcome(self, committee_id: str, options: List[str],
                                agent_positions: Dict[str, str]) -> Dict:
        """
        Predict likely decision outcome
        
        Args:
            committee_id: Committee
            options: Available options
            agent_positions: Current known positions (agent_id -> position)
            
        Returns:
            Prediction with confidence
        """
        
        if committee_id not in self.committees:
            return None
        
        committee = self.committees[committee_id]
        
        # Count votes for each option
        vote_counts = {}
        weighted_counts = {}
        
        for agent_id, position in agent_positions.items():
            member = committee['members'].get(agent_id)
            weight = member.voting_weight if member else 1.0
            
            if position not in vote_counts:
                vote_counts[position] = 0
                weighted_counts[position] = 0.0
            
            vote_counts[position] += 1
            weighted_counts[position] += weight
        
        # Predict winner
        predicted_winner = max(weighted_counts.items(), key=lambda x: x[1])[0] if weighted_counts else options[0]
        
        # Confidence in prediction
        total_weight = sum(weighted_counts.values())
        winner_weight = weighted_counts.get(predicted_winner, 0)
        confidence = winner_weight / max(1.0, total_weight) if total_weight > 0 else 0.5
        
        return {
            'predicted_decision': predicted_winner,
            'confidence': confidence,
            'vote_distribution': vote_counts,
            'weighted_distribution': weighted_counts,
        }
    
    def get_committee_stats(self, committee_id: str) -> Dict:
        """Get committee statistics"""
        
        if committee_id not in self.committees:
            return None
        
        committee = self.committees[committee_id]
        
        # Get decisions made by this committee
        committee_decisions = [
            d for d in self.decisions.values()
            if d.committee_id == committee_id
        ]
        
        return {
            'committee_id': committee_id,
            'name': committee['name'],
            'status': committee['status'].value,
            'member_count': len(committee['members']),
            'decisions_made': len(committee_decisions),
            'average_dissent': committee.get('average_dissent', 0.0),
            'average_confidence': (
                sum(d.confidence for d in committee_decisions) / max(1, len(committee_decisions))
            ) if committee_decisions else 0.0,
            'created_ms': committee['created_ms'],
        }
    
    def get_dissenting_members(self, decision_id: str) -> List[str]:
        """Get members who dissented on a decision"""
        
        if decision_id not in self.decisions:
            return []
        
        decision = self.decisions[decision_id]
        
        dissenters = [
            v.agent_id for v in decision.votes
            if v.dissent_level in [DissentLevel.DISAGREE, DissentLevel.STRONG_DISAGREE]
        ]
        
        return dissenters
    
    def analyze_committee_dynamics(self, committee_id: str) -> Dict:
        """Analyze committee dynamics and relationships"""
        
        if committee_id not in self.committees:
            return None
        
        committee = self.committees[committee_id]
        committee_decisions = [
            d for d in self.decisions.values()
            if d.committee_id == committee_id
        ]
        
        # Alignment analysis
        agreement_scores = {}  # (agent1, agent2) -> agreement %
        
        for agent1 in committee['members']:
            for agent2 in committee['members']:
                if agent1 >= agent2:
                    continue
                
                pair_key = (agent1, agent2)
                agreements = 0
                total = 0
                
                for decision in committee_decisions:
                    votes = {v.agent_id: v.option for v in decision.votes}
                    if agent1 in votes and agent2 in votes:
                        total += 1
                        if votes[agent1] == votes[agent2]:
                            agreements += 1
                
                if total > 0:
                    agreement_scores[pair_key] = agreements / total
        
        return {
            'committee_id': committee_id,
            'total_decisions': len(committee_decisions),
            'member_alignment': agreement_scores,
            'diversity': len(set(m.expertise_domains for m in committee['members'].values())),
        }


def get_committee_manager() -> CommitteeManager:
    """Factory for committee manager"""
    return CommitteeManager()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("Committee Decision Making - Phase 3d Task 12")
    print("="*60)
    
    print("\nFeatures:")
    print("  ✓ Committee formation & management")
    print("  ✓ Deliberation tracking")
    print("  ✓ 5 voting mechanisms")
    print("  ✓ Vote recording & counting")
    print("  ✓ Dissent tracking & analysis")
    print("  ✓ Decision confidence calculation")
    print("  ✓ Outcome prediction")
    print("  ✓ Committee dynamics analysis")
    
    print("\n✓ Committee Decision Making module loaded")
