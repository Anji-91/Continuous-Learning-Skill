#!/usr/bin/env python3
"""
Phase 3c: Human-in-the-Loop Module

Complete system for integrating human supervisors into AI decision-making.

Modules:
- escalation.py: Decision escalation engine
- feedback.py: Feedback collection & analysis
- api.py: REST API for supervisors

Workflow:
1. System makes uncertain decision
2. EscalationEngine detects low confidence
3. Decision escalated to supervisor
4. Supervisor reviews decision context
5. Supervisor submits review (approve/reject/modify)
6. Feedback collected and analyzed
7. System learns from feedback
8. Next decisions improved

Usage:
    from core.human_loop import (
        get_escalation_engine,
        get_feedback_collector,
        get_feedback_analyzer,
        get_human_interface_api
    )
    
    # Initialize
    escalation = get_escalation_engine()
    feedback_collector = get_feedback_collector()
    feedback_analyzer = get_feedback_analyzer(feedback_collector)
    api = get_human_interface_api(escalation, feedback_collector, feedback_analyzer)
    
    # Register supervisors
    escalation.register_supervisor("sup_001", ["architecture", "security"])
    
    # Escalate decision
    decision = Decision(...)
    if escalation.should_escalate(decision):
        req = await escalation.escalate_decision(decision)
    
    # Get pending escalations
    pending = escalation.get_pending_escalations("sup_001")
    
    # Submit review
    review = await escalation.submit_review(
        escalation_id,
        supervisor_id="sup_001",
        decision="approve",
        reasoning="Looks good"
    )
    
    # Get insights
    insights = await feedback_analyzer.analyze_feedback()
"""

from .escalation import (
    EscalationEngine,
    EscalationRequest,
    Decision,
    HumanReview,
    DecisionType,
    EscalationStatus,
    EscalationConfidenceCalculator,
    get_escalation_engine,
)

from .feedback import (
    FeedbackCollector,
    FeedbackAnalyzer,
    Feedback,
    FeedbackAggregation,
    FeedbackInsight,
    FeedbackType,
    FeedbackCategory,
    Sentiment,
    get_feedback_collector,
    get_feedback_analyzer,
)

from .api import (
    HumanInterfaceAPI,
    get_human_interface_api,
)

__all__ = [
    # Escalation
    'EscalationEngine',
    'EscalationRequest',
    'Decision',
    'HumanReview',
    'DecisionType',
    'EscalationStatus',
    'EscalationConfidenceCalculator',
    'get_escalation_engine',
    
    # Feedback
    'FeedbackCollector',
    'FeedbackAnalyzer',
    'Feedback',
    'FeedbackAggregation',
    'FeedbackInsight',
    'FeedbackType',
    'FeedbackCategory',
    'Sentiment',
    'get_feedback_collector',
    'get_feedback_analyzer',
    
    # API
    'HumanInterfaceAPI',
    'get_human_interface_api',
]

__version__ = "3.0.0"
__description__ = "Human-in-the-Loop Decision Support System for COS Phase 3c"
