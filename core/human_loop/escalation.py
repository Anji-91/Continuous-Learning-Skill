#!/usr/bin/env python3
"""
Phase 3c: Task 8 - Decision Escalation Engine

System for escalating complex/uncertain decisions to human supervisors.

Features:
- Confidence-based escalation triggering
- Decision context packaging
- Supervisor assignment
- Escalation tracking
- Automatic decision fallback
"""

import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid

logger = logging.getLogger(__name__)


# =============================================================================
# DECISION TYPES & ESCALATION
# =============================================================================

class DecisionType(Enum):
    """Types of decisions that may be escalated"""
    AGENT_RETIREMENT = "agent_retirement"          # Remove agent from system
    ARCHITECTURE_CHANGE = "architecture_change"    # Modify system design
    RESOURCE_ALLOCATION = "resource_allocation"    # Distribute token budget
    STRATEGY_OVERRIDE = "strategy_override"        # Override decision strategy
    SECURITY_VIOLATION = "security_violation"      # Security concerns
    DEADLINE_MISS = "deadline_miss"                # Project deadline at risk
    CRITICAL_FAILURE = "critical_failure"          # System failure recovery
    COST_OVERRIDE = "cost_override"                # Exceed budget limits
    LEARNING_PATH = "learning_path"                # Major learning decision
    COLLABORATION_CHANGE = "collaboration_change"  # Modify team structure


class EscalationStatus(Enum):
    """Status of escalation"""
    PENDING = "pending"           # Waiting for human review
    APPROVED = "approved"         # Human approved
    REJECTED = "rejected"         # Human rejected
    MODIFIED = "modified"         # Human modified decision
    EXPIRED = "expired"           # Timeout without response
    AUTO_RESOLVED = "auto_resolved"  # Fallback applied


# =============================================================================
# DECISION & ESCALATION MODELS
# =============================================================================

@dataclass
class Decision:
    """Represents a decision to be made"""
    decision_id: str
    decision_type: DecisionType
    description: str
    recommended_action: str
    confidence: float                # 0-1, system confidence
    impact_level: int               # 1-5, impact severity
    affected_entities: List[str]    # Entities affected by decision
    context: Dict = field(default_factory=dict)  # Additional context
    timestamp_ms: int = field(default_factory=lambda: int(datetime.now().timestamp() * 1000))


@dataclass
class EscalationRequest:
    """Request to escalate decision to human"""
    escalation_id: str
    decision_id: str
    decision: Decision
    escalation_reason: str
    required_expertise: List[str]   # Expertise needed to review
    deadline_ms: Optional[int] = None  # When decision must be made
    fallback_action: Optional[str] = None  # Action if human doesn't respond
    assigned_supervisor: Optional[str] = None
    status: EscalationStatus = EscalationStatus.PENDING
    timestamp_ms: int = field(default_factory=lambda: int(datetime.now().timestamp() * 1000))


@dataclass
class HumanReview:
    """Human supervisor's response"""
    review_id: str
    escalation_id: str
    supervisor_id: str
    decision: str                   # "approve", "reject", "modify"
    reasoning: str
    modified_action: Optional[str] = None  # If "modify"
    confidence_feedback: float = 0.5       # Feedback on system confidence
    timestamp_ms: int = field(default_factory=lambda: int(datetime.now().timestamp() * 1000))


# =============================================================================
# ESCALATION ENGINE
# =============================================================================

class EscalationEngine:
    """
    Manages escalation of uncertain decisions to humans
    
    Responsibility:
    - Monitor system decisions
    - Calculate escalation confidence threshold
    - Package decision context for humans
    - Assign to appropriate supervisor
    - Track escalation history
    - Apply human feedback
    """
    
    def __init__(self):
        """Initialize escalation engine"""
        
        # Configuration
        self.default_confidence_threshold = 0.6  # Escalate if confidence < 60%
        self.high_impact_threshold = 4           # Escalate all impact level 4+
        self.response_timeout_ms = 3600000       # 1 hour timeout
        
        # Storage
        self.decisions: Dict[str, Decision] = {}
        self.escalations: Dict[str, EscalationRequest] = {}
        self.reviews: Dict[str, HumanReview] = {}
        self.supervisor_expertise: Dict[str, List[str]] = {}  # supervisor_id -> skills
        self.escalation_history: List[Dict] = []
        
        logger.info("Escalation Engine initialized")
    
    def register_supervisor(self, supervisor_id: str, expertise: List[str]):
        """Register a human supervisor"""
        
        self.supervisor_expertise[supervisor_id] = expertise
        logger.info(f"Supervisor registered: {supervisor_id} ({', '.join(expertise)})")
    
    def should_escalate(self, decision: Decision) -> Tuple[bool, str]:
        """
        Determine if decision should be escalated
        
        Args:
            decision: Decision to evaluate
            
        Returns:
            (should_escalate: bool, reason: str)
        """
        
        # Always escalate high-impact decisions
        if decision.impact_level >= self.high_impact_threshold:
            return True, f"High impact level ({decision.impact_level})"
        
        # Escalate based on confidence
        if decision.confidence < self.default_confidence_threshold:
            threshold_pct = self.default_confidence_threshold * 100
            return True, f"Low confidence ({decision.confidence:.1%} < {threshold_pct:.0f}%)"
        
        # Escalate certain decision types by default
        auto_escalate_types = [
            DecisionType.AGENT_RETIREMENT,
            DecisionType.SECURITY_VIOLATION,
            DecisionType.CRITICAL_FAILURE,
            DecisionType.COST_OVERRIDE,
        ]
        
        if decision.decision_type in auto_escalate_types:
            return True, f"Decision type requires human review ({decision.decision_type.value})"
        
        return False, "No escalation needed"
    
    async def escalate_decision(self, decision: Decision,
                               reason: str = "",
                               fallback_action: Optional[str] = None) -> EscalationRequest:
        """
        Escalate decision to human supervisor
        
        Args:
            decision: Decision to escalate
            reason: Reason for escalation (if not system-generated)
            fallback_action: Action to take if human doesn't respond
            
        Returns:
            EscalationRequest
        """
        
        # Store decision
        self.decisions[decision.decision_id] = decision
        
        # Determine required expertise
        required_expertise = self._determine_required_expertise(decision)
        
        # Calculate deadline
        deadline_ms = int(datetime.now().timestamp() * 1000) + self.response_timeout_ms
        
        # Create escalation request
        escalation = EscalationRequest(
            escalation_id=str(uuid.uuid4()),
            decision_id=decision.decision_id,
            decision=decision,
            escalation_reason=reason or self._generate_escalation_reason(decision),
            required_expertise=required_expertise,
            deadline_ms=deadline_ms,
            fallback_action=fallback_action
        )
        
        # Assign supervisor
        supervisor = self._find_best_supervisor(required_expertise)
        if supervisor:
            escalation.assigned_supervisor = supervisor
        
        # Store escalation
        self.escalations[escalation.escalation_id] = escalation
        
        # Log
        logger.warning(
            f"Decision escalated: {escalation.escalation_id} "
            f"({decision.decision_type.value}) "
            f"to {supervisor or 'unassigned'}"
        )
        
        return escalation
    
    def _determine_required_expertise(self, decision: Decision) -> List[str]:
        """Determine expertise needed to review decision"""
        
        expertise_map = {
            DecisionType.AGENT_RETIREMENT: ["agent_management", "hr"],
            DecisionType.ARCHITECTURE_CHANGE: ["architecture", "system_design"],
            DecisionType.RESOURCE_ALLOCATION: ["resource_mgmt", "optimization"],
            DecisionType.STRATEGY_OVERRIDE: ["strategy", "planning"],
            DecisionType.SECURITY_VIOLATION: ["security", "compliance"],
            DecisionType.DEADLINE_MISS: ["project_mgmt", "planning"],
            DecisionType.CRITICAL_FAILURE: ["reliability", "incident_response"],
            DecisionType.COST_OVERRIDE: ["finance", "budgeting"],
            DecisionType.LEARNING_PATH: ["learning", "development"],
            DecisionType.COLLABORATION_CHANGE: ["teamwork", "hr"],
        }
        
        return expertise_map.get(decision.decision_type, ["general"])
    
    def _generate_escalation_reason(self, decision: Decision) -> str:
        """Generate human-readable escalation reason"""
        
        if decision.confidence < self.default_confidence_threshold:
            return (
                f"Low system confidence ({decision.confidence:.0%}) - "
                f"human review needed"
            )
        elif decision.impact_level >= self.high_impact_threshold:
            return (
                f"High impact decision (level {decision.impact_level}) - "
                f"requires approval"
            )
        else:
            return f"Decision type {decision.decision_type.value} requires human review"
    
    def _find_best_supervisor(self, required_expertise: List[str]) -> Optional[str]:
        """Find best supervisor for decision"""
        
        best_supervisor = None
        best_match_count = 0
        
        for supervisor_id, skills in self.supervisor_expertise.items():
            match_count = sum(1 for skill in required_expertise if skill in skills)
            
            if match_count > best_match_count:
                best_match_count = match_count
                best_supervisor = supervisor_id
        
        return best_supervisor
    
    async def submit_review(self, escalation_id: str, supervisor_id: str,
                           decision: str, reasoning: str,
                           modified_action: Optional[str] = None,
                           confidence_feedback: float = 0.5) -> HumanReview:
        """
        Process human supervisor review
        
        Args:
            escalation_id: ID of escalation request
            supervisor_id: ID of reviewing supervisor
            decision: "approve", "reject", or "modify"
            reasoning: Supervisor's reasoning
            modified_action: Modified action if decision="modify"
            confidence_feedback: Supervisor feedback on system confidence
            
        Returns:
            HumanReview
        """
        
        if escalation_id not in self.escalations:
            logger.error(f"Escalation not found: {escalation_id}")
            return None
        
        escalation = self.escalations[escalation_id]
        
        # Create review
        review = HumanReview(
            review_id=str(uuid.uuid4()),
            escalation_id=escalation_id,
            supervisor_id=supervisor_id,
            decision=decision,
            reasoning=reasoning,
            modified_action=modified_action,
            confidence_feedback=confidence_feedback
        )
        
        # Store review
        self.reviews[review.review_id] = review
        
        # Update escalation status
        if decision == "approve":
            escalation.status = EscalationStatus.APPROVED
        elif decision == "reject":
            escalation.status = EscalationStatus.REJECTED
        elif decision == "modify":
            escalation.status = EscalationStatus.MODIFIED
        
        # Learn from feedback
        await self._learn_from_feedback(escalation, review)
        
        # Log history
        self.escalation_history.append({
            'timestamp_ms': datetime.now().timestamp() * 1000,
            'escalation_id': escalation_id,
            'decision_type': escalation.decision.decision_type.value,
            'human_decision': decision,
            'supervisor_id': supervisor_id,
            'reasoning': reasoning
        })
        
        logger.info(
            f"Review submitted: {review.review_id} - "
            f"Decision: {decision}, Reasoning: {reasoning[:50]}..."
        )
        
        return review
    
    async def _learn_from_feedback(self, escalation: EscalationRequest,
                                   review: HumanReview):
        """Learn from human feedback"""
        
        # If human disagreed with system confidence, adjust
        # This data would normally be sent to a learning system
        
        confidence_variance = review.confidence_feedback - escalation.decision.confidence
        
        if abs(confidence_variance) > 0.2:
            logger.info(
                f"Significant confidence variance for {escalation.decision.decision_type.value}: "
                f"system={escalation.decision.confidence:.1%}, "
                f"human={review.confidence_feedback:.1%}"
            )
    
    async def handle_escalation_timeout(self, escalation_id: str):
        """Handle escalation that timed out without human response"""
        
        if escalation_id not in self.escalations:
            return
        
        escalation = self.escalations[escalation_id]
        escalation.status = EscalationStatus.EXPIRED
        
        # Apply fallback action if specified
        if escalation.fallback_action:
            logger.info(
                f"Escalation expired: {escalation_id} - "
                f"Applying fallback: {escalation.fallback_action}"
            )
            escalation.status = EscalationStatus.AUTO_RESOLVED
        else:
            logger.warning(
                f"Escalation expired without response: {escalation_id} - "
                f"No fallback action specified"
            )
    
    def get_pending_escalations(self, supervisor_id: Optional[str] = None) -> List[EscalationRequest]:
        """Get pending escalations (optionally for specific supervisor)"""
        
        pending = [
            e for e in self.escalations.values()
            if e.status == EscalationStatus.PENDING
        ]
        
        if supervisor_id:
            pending = [e for e in pending if e.assigned_supervisor == supervisor_id]
        
        return pending
    
    def get_escalation_stats(self) -> Dict:
        """Get escalation statistics"""
        
        total = len(self.escalations)
        approved = sum(1 for e in self.escalations.values() if e.status == EscalationStatus.APPROVED)
        rejected = sum(1 for e in self.escalations.values() if e.status == EscalationStatus.REJECTED)
        modified = sum(1 for e in self.escalations.values() if e.status == EscalationStatus.MODIFIED)
        pending = sum(1 for e in self.escalations.values() if e.status == EscalationStatus.PENDING)
        expired = sum(1 for e in self.escalations.values() if e.status == EscalationStatus.EXPIRED)
        
        # Breakdown by decision type
        by_type = {}
        for escalation in self.escalations.values():
            dtype = escalation.decision.decision_type.value
            if dtype not in by_type:
                by_type[dtype] = 0
            by_type[dtype] += 1
        
        return {
            'total_escalations': total,
            'approved': approved,
            'rejected': rejected,
            'modified': modified,
            'pending': pending,
            'expired': expired,
            'by_decision_type': by_type,
            'approval_rate': approved / max(1, approved + rejected) if (approved + rejected) > 0 else 0,
            'modification_rate': modified / max(1, approved + rejected + modified),
        }
    
    def get_escalation_history(self, decision_type: Optional[DecisionType] = None,
                              limit: int = 100) -> List[Dict]:
        """Get escalation history"""
        
        history = self.escalation_history
        
        if decision_type:
            history = [h for h in history if h['decision_type'] == decision_type.value]
        
        # Return most recent first, limited to limit
        return sorted(history, key=lambda h: h['timestamp_ms'], reverse=True)[:limit]


# =============================================================================
# CONFIDENCE CALCULATOR (for escalation decisions)
# =============================================================================

class EscalationConfidenceCalculator:
    """
    Calculate confidence for decisions to determine escalation need
    
    Factors:
    - Historical accuracy of similar decisions
    - Agent expertise level
    - Data quality
    - Environmental uncertainty
    """
    
    @staticmethod
    def calculate_decision_confidence(
        agent_expertise: float,
        data_quality: float,
        historical_accuracy: float,
        environmental_uncertainty: float) -> float:
        """
        Calculate confidence for a decision
        
        Args:
            agent_expertise: Agent expertise (0-1)
            data_quality: Quality of data (0-1)
            historical_accuracy: Historical accuracy on similar decisions (0-1)
            environmental_uncertainty: Environmental uncertainty (0-1, where 0=certain)
            
        Returns:
            Confidence (0-1)
        """
        
        # Base confidence from expertise and data
        base_confidence = (agent_expertise * 0.4 + data_quality * 0.3)
        
        # Boost from historical accuracy
        base_confidence += historical_accuracy * 0.2
        
        # Reduce for environmental uncertainty
        base_confidence *= (1.0 - environmental_uncertainty * 0.1)
        
        return min(1.0, max(0.0, base_confidence))
    
    @staticmethod
    def calculate_escalation_likelihood(
        decision_type: DecisionType,
        confidence: float,
        impact_level: int) -> float:
        """
        Calculate likelihood this decision should be escalated
        
        Returns:
            Escalation likelihood (0-1, where 1=definitely escalate)
        """
        
        # High impact always escalates
        if impact_level >= 4:
            return 1.0
        
        # Low confidence escalates
        escalation_likelihood = 1.0 - confidence
        
        # Some decision types always escalate
        auto_escalate_types = [
            DecisionType.AGENT_RETIREMENT,
            DecisionType.SECURITY_VIOLATION,
            DecisionType.CRITICAL_FAILURE,
            DecisionType.COST_OVERRIDE,
        ]
        
        if decision_type in auto_escalate_types:
            escalation_likelihood = min(1.0, escalation_likelihood + 0.5)
        
        return min(1.0, escalation_likelihood)


def get_escalation_engine() -> EscalationEngine:
    """Factory for escalation engine"""
    return EscalationEngine()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("Decision Escalation Engine - Phase 3c Task 8")
    print("="*60)
    
    print("\nFeatures:")
    print("  ✓ Decision classification & evaluation")
    print("  ✓ Confidence-based escalation triggers")
    print("  ✓ Supervisor assignment & expertise matching")
    print("  ✓ Escalation request packaging")
    print("  ✓ Human review processing")
    print("  ✓ Learning from feedback")
    print("  ✓ Timeout & fallback handling")
    print("  ✓ Escalation statistics & history")
    
    print("\n✓ Decision Escalation Engine module loaded")
