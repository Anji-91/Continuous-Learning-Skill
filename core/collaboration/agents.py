#!/usr/bin/env python3
"""
Phase 3d: Task 11 - Agent Collaboration System

Framework for agents to communicate, collaborate, and form teams.

Features:
- Direct agent communication
- Collaboration requests/offers
- Team formation
- Skill pooling
- Collaboration history & metrics
- Synergy calculation
"""

import logging
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid

logger = logging.getLogger(__name__)


# =============================================================================
# COLLABORATION MODELS
# =============================================================================

class CollaborationType(Enum):
    """Type of collaboration"""
    PEER_REVIEW = "peer_review"                 # One agent reviews another's work
    PARALLEL_EXECUTION = "parallel_execution"   # Agents work in parallel
    SEQUENTIAL_HANDOFF = "sequential_handoff"   # One agent hands off to another
    KNOWLEDGE_SHARING = "knowledge_sharing"     # Share expertise/patterns
    TEACHING = "teaching"                       # Expert teaches novice
    BRAINSTORMING = "brainstorming"            # Collective problem solving


class CollaborationStatus(Enum):
    """Status of collaboration"""
    PROPOSED = "proposed"
    NEGOTIATING = "negotiating"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Agent:
    """Agent reference for collaboration"""
    agent_id: str
    agent_type: str
    expertise_domains: List[str]        # Primary expertise areas
    proficiency_levels: Dict[str, float]  # Domain -> proficiency (0-1)
    trust_score: float                  # 0-1
    availability: int                  # Number of free slots (max concurrent tasks)


@dataclass
class CollaborationOffer:
    """Offer from one agent to collaborate"""
    offer_id: str
    from_agent_id: str
    to_agent_ids: List[str]            # Offered to multiple agents
    collaboration_type: CollaborationType
    description: str
    required_expertise: List[str]
    estimated_benefit: float            # 0-1, expected improvement
    timestamp_ms: int = field(default_factory=lambda: int(datetime.now().timestamp() * 1000))
    expires_ms: Optional[int] = None


@dataclass
class CollaborationAgreement:
    """Accepted collaboration agreement"""
    agreement_id: str
    collaboration_type: CollaborationType
    participants: List[str]             # Agent IDs
    purpose: str
    start_time_ms: int
    estimated_duration_ms: int
    status: CollaborationStatus = CollaborationStatus.PROPOSED
    synergy_factor: float = 1.0         # 1.0 = no synergy, >1.0 = positive


@dataclass
class CollaborationResult:
    """Result of completed collaboration"""
    result_id: str
    agreement_id: str
    participants: List[str]
    collaboration_type: CollaborationType
    actual_duration_ms: int
    success: bool
    quality_improvement: float          # Actual vs expected (can be negative)
    new_patterns_learned: int
    timestamp_ms: int = field(default_factory=lambda: int(datetime.now().timestamp() * 1000))


# =============================================================================
# COLLABORATION NETWORK
# =============================================================================

class CollaborationNetwork:
    """
    Manages agent collaboration network
    
    Tracks:
    - Agent connections
    - Collaboration history
    - Synergy metrics
    - Team formations
    """
    
    def __init__(self):
        """Initialize network"""
        
        # Storage
        self.agents: Dict[str, Agent] = {}
        self.offers: Dict[str, CollaborationOffer] = {}
        self.agreements: Dict[str, CollaborationAgreement] = {}
        self.results: Dict[str, CollaborationResult] = {}
        
        # Relationships
        self.collaboration_history: Dict[str, List[str]] = {}  # agent_id -> list of partner_ids
        self.synergy_cache: Dict[Tuple[str, str], float] = {}  # (agent1, agent2) -> synergy
        
        logger.info("Collaboration Network initialized")
    
    def register_agent(self, agent: Agent):
        """Register agent in network"""
        
        self.agents[agent.agent_id] = agent
        self.collaboration_history[agent.agent_id] = []
        logger.debug(f"Agent registered: {agent.agent_id}")
    
    def propose_collaboration(self, from_agent_id: str,
                            to_agent_ids: List[str],
                            collab_type: CollaborationType,
                            description: str,
                            required_expertise: List[str],
                            estimated_benefit: float) -> CollaborationOffer:
        """
        Propose collaboration from one agent to others
        
        Args:
            from_agent_id: Initiating agent
            to_agent_ids: Target agents
            collab_type: Type of collaboration
            description: What collaboration is about
            required_expertise: Required skills
            estimated_benefit: Expected improvement (0-1)
            
        Returns:
            CollaborationOffer
        """
        
        # Validate
        if from_agent_id not in self.agents:
            logger.error(f"Agent not found: {from_agent_id}")
            return None
        
        for agent_id in to_agent_ids:
            if agent_id not in self.agents:
                logger.error(f"Target agent not found: {agent_id}")
                return None
        
        # Create offer
        offer = CollaborationOffer(
            offer_id=str(uuid.uuid4()),
            from_agent_id=from_agent_id,
            to_agent_ids=to_agent_ids,
            collaboration_type=collab_type,
            description=description,
            required_expertise=required_expertise,
            estimated_benefit=estimated_benefit,
            expires_ms=int(datetime.now().timestamp() * 1000) + 3600000  # 1 hour
        )
        
        self.offers[offer.offer_id] = offer
        
        logger.info(
            f"Collaboration offer created: {offer.offer_id} "
            f"({collab_type.value}) from {from_agent_id} to {len(to_agent_ids)} agents"
        )
        
        return offer
    
    async def accept_collaboration(self, offer_id: str, accepting_agents: List[str],
                                   start_time_ms: int,
                                   estimated_duration_ms: int) -> CollaborationAgreement:
        """
        Accept collaboration offer
        
        Args:
            offer_id: Offer to accept
            accepting_agents: Agents accepting (must include from_agent)
            start_time_ms: When collaboration starts
            estimated_duration_ms: Expected duration
            
        Returns:
            CollaborationAgreement
        """
        
        if offer_id not in self.offers:
            logger.error(f"Offer not found: {offer_id}")
            return None
        
        offer = self.offers[offer_id]
        
        # Create agreement
        agreement = CollaborationAgreement(
            agreement_id=str(uuid.uuid4()),
            collaboration_type=offer.collaboration_type,
            participants=accepting_agents,
            purpose=offer.description,
            start_time_ms=start_time_ms,
            estimated_duration_ms=estimated_duration_ms,
            status=CollaborationStatus.ACCEPTED
        )
        
        # Calculate synergy
        agreement.synergy_factor = await self._calculate_synergy(accepting_agents)
        
        self.agreements[agreement.agreement_id] = agreement
        
        logger.info(
            f"Collaboration agreement accepted: {agreement.agreement_id} "
            f"({agreement.synergy_factor:.2f}x synergy)"
        )
        
        return agreement
    
    async def _calculate_synergy(self, agent_ids: List[str]) -> float:
        """
        Calculate synergy factor for agent group
        
        Args:
            agent_ids: List of agents
            
        Returns:
            Synergy factor (1.0 = no synergy, >1.0 = positive)
        """
        
        if len(agent_ids) < 2:
            return 1.0
        
        synergy = 1.0
        
        # Pairwise synergy
        for i, agent1_id in enumerate(agent_ids):
            for agent2_id in agent_ids[i+1:]:
                pair_key = tuple(sorted([agent1_id, agent2_id]))
                
                # Check cache
                if pair_key in self.synergy_cache:
                    pair_synergy = self.synergy_cache[pair_key]
                else:
                    pair_synergy = await self._calculate_pairwise_synergy(agent1_id, agent2_id)
                    self.synergy_cache[pair_key] = pair_synergy
                
                synergy *= pair_synergy
        
        return min(2.0, synergy)  # Cap at 2.0x
    
    async def _calculate_pairwise_synergy(self, agent1_id: str, agent2_id: str) -> float:
        """
        Calculate synergy between two agents
        
        Factors:
        - Complementary skills
        - Historical collaboration success
        - Trust levels
        """
        
        agent1 = self.agents.get(agent1_id)
        agent2 = self.agents.get(agent2_id)
        
        if not agent1 or not agent2:
            return 1.0
        
        # Base synergy from complementary skills
        common_domains = set(agent1.expertise_domains) & set(agent2.expertise_domains)
        complementary_domains = (
            set(agent1.expertise_domains) ^ set(agent2.expertise_domains)
        )
        
        # Complementary is good, some overlap is OK
        complementary_ratio = len(complementary_domains) / max(1, len(
            set(agent1.expertise_domains) | set(agent2.expertise_domains)
        ))
        synergy = 1.0 + (complementary_ratio * 0.3)  # Up to 1.3x from skill diversity
        
        # Boost from trust
        avg_trust = (agent1.trust_score + agent2.trust_score) / 2.0
        synergy += avg_trust * 0.2  # Up to 0.2x from trust
        
        # Historical collaboration success
        if agent2_id in self.collaboration_history.get(agent1_id, []):
            synergy += 0.1  # Bonus for working together before
        
        return min(2.0, synergy)
    
    async def record_collaboration_result(self, agreement_id: str,
                                         actual_duration_ms: int,
                                         success: bool,
                                         quality_improvement: float,
                                         new_patterns: int) -> CollaborationResult:
        """
        Record result of collaboration
        
        Args:
            agreement_id: Completed agreement
            actual_duration_ms: Actual time taken
            success: Whether collaboration succeeded
            quality_improvement: Quality improvement vs expected (1.2 = 20% better)
            new_patterns: Number of patterns learned
            
        Returns:
            CollaborationResult
        """
        
        if agreement_id not in self.agreements:
            logger.error(f"Agreement not found: {agreement_id}")
            return None
        
        agreement = self.agreements[agreement_id]
        agreement.status = CollaborationStatus.COMPLETED if success else CollaborationStatus.FAILED
        
        # Create result
        result = CollaborationResult(
            result_id=str(uuid.uuid4()),
            agreement_id=agreement_id,
            participants=agreement.participants,
            collaboration_type=agreement.collaboration_type,
            actual_duration_ms=actual_duration_ms,
            success=success,
            quality_improvement=quality_improvement,
            new_patterns_learned=new_patterns
        )
        
        self.results[result.result_id] = result
        
        # Update collaboration history
        for i, agent1_id in enumerate(agreement.participants):
            for agent2_id in agreement.participants[i+1:]:
                if agent2_id not in self.collaboration_history.get(agent1_id, []):
                    self.collaboration_history[agent1_id].append(agent2_id)
                if agent1_id not in self.collaboration_history.get(agent2_id, []):
                    self.collaboration_history[agent2_id].append(agent1_id)
        
        logger.info(
            f"Collaboration completed: {result.result_id} "
            f"(success={success}, improvement={quality_improvement:.1%})"
        )
        
        return result
    
    def find_collaboration_partners(self, agent_id: str,
                                   required_expertise: List[str],
                                   min_proficiency: float = 0.5,
                                   limit: int = 5) -> List[Agent]:
        """
        Find potential collaboration partners for agent
        
        Args:
            agent_id: Agent seeking partners
            required_expertise: Expertise needed
            min_proficiency: Minimum proficiency level
            limit: Max number of suggestions
            
        Returns:
            List of suitable partners
        """
        
        agent = self.agents.get(agent_id)
        if not agent:
            return []
        
        candidates = []
        
        for other_id, other_agent in self.agents.items():
            if other_id == agent_id:
                continue
            
            # Check if has required expertise at min proficiency
            matches = 0
            for domain in required_expertise:
                if (domain in other_agent.proficiency_levels and
                    other_agent.proficiency_levels[domain] >= min_proficiency):
                    matches += 1
            
            if matches > 0:
                candidates.append((other_agent, matches))
        
        # Sort by expertise matches
        candidates.sort(key=lambda x: x[1], reverse=True)
        
        return [agent for agent, _ in candidates[:limit]]
    
    def get_collaboration_stats(self, agent_id: Optional[str] = None) -> Dict:
        """Get collaboration statistics"""
        
        if agent_id:
            # Stats for specific agent
            partner_ids = self.collaboration_history.get(agent_id, [])
            
            # Count results
            agent_results = [
                r for r in self.results.values()
                if agent_id in r.participants
            ]
            
            successful = sum(1 for r in agent_results if r.success)
            total_patterns = sum(r.new_patterns_learned for r in agent_results)
            avg_improvement = (
                sum(r.quality_improvement for r in agent_results) / max(1, len(agent_results))
            )
            
            return {
                'agent_id': agent_id,
                'collaboration_partners': len(partner_ids),
                'collaborations_completed': len(agent_results),
                'success_rate': successful / max(1, len(agent_results)),
                'patterns_learned': total_patterns,
                'average_improvement': avg_improvement,
            }
        else:
            # Overall stats
            return {
                'total_offers': len(self.offers),
                'active_agreements': sum(
                    1 for a in self.agreements.values()
                    if a.status == CollaborationStatus.IN_PROGRESS
                ),
                'completed_collaborations': len(self.results),
                'avg_synergy': (
                    sum(a.synergy_factor for a in self.agreements.values()) /
                    max(1, len(self.agreements))
                ),
                'success_rate': (
                    sum(1 for r in self.results.values() if r.success) /
                    max(1, len(self.results))
                ),
            }
    
    def get_collaboration_partners(self, agent_id: str) -> List[Tuple[str, int]]:
        """Get list of agents this agent has collaborated with (sorted by frequency)"""
        
        partner_ids = self.collaboration_history.get(agent_id, [])
        
        # Count collaborations per partner
        partner_counts = {}
        for result in self.results.values():
            if agent_id in result.participants:
                for other_id in result.participants:
                    if other_id != agent_id:
                        partner_counts[other_id] = partner_counts.get(other_id, 0) + 1
        
        # Sort by count
        return sorted(partner_counts.items(), key=lambda x: x[1], reverse=True)
    
    def get_strongest_teams(self, limit: int = 5) -> List[Tuple[List[str], float]]:
        """Get strongest collaboration teams (by synergy)"""
        
        team_synergies = {}
        
        for result in self.results.values():
            if result.success:
                team_key = tuple(sorted(result.participants))
                if team_key not in team_synergies:
                    team_synergies[team_key] = 0
                team_synergies[team_key] += 1
        
        # Sort by frequency
        teams = sorted(team_synergies.items(), key=lambda x: x[1], reverse=True)
        return [(list(team), count) for team, count in teams[:limit]]


def get_collaboration_network() -> CollaborationNetwork:
    """Factory for collaboration network"""
    return CollaborationNetwork()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("Agent Collaboration System - Phase 3d Task 11")
    print("="*60)
    
    print("\nFeatures:")
    print("  ✓ Agent registration and discovery")
    print("  ✓ Collaboration offers & proposals")
    print("  ✓ Synergy calculation")
    print("  ✓ Collaboration agreements")
    print("  ✓ Result tracking & metrics")
    print("  ✓ Partner finding")
    print("  ✓ Team formation analytics")
    print("  ✓ Collaboration history")
    
    print("\n✓ Agent Collaboration System module loaded")
