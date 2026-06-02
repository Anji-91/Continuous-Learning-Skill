#!/usr/bin/env python3
"""
Phase 3c: Task 10 - Human Interface API

REST API for human supervisors to review decisions, provide feedback, and monitor system.

Endpoints:
- GET /escalations - List pending escalations
- POST /escalations/{id}/review - Submit review
- GET /feedback/stats - Feedback statistics
- POST /feedback - Submit feedback
- GET /system/health - System health metrics
- GET /supervisors - List supervisors
- GET /analytics - System analytics
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import asdict
from datetime import datetime

logger = logging.getLogger(__name__)


# =============================================================================
# HUMAN INTERFACE API (framework-agnostic)
# =============================================================================

class HumanInterfaceAPI:
    """
    REST API for human supervisors
    
    Manages:
    - Decision review queue
    - Feedback submission
    - System monitoring
    - Supervisor management
    """
    
    def __init__(self, escalation_engine, feedback_collector, feedback_analyzer):
        """
        Initialize API
        
        Args:
            escalation_engine: EscalationEngine instance
            feedback_collector: FeedbackCollector instance
            feedback_analyzer: FeedbackAnalyzer instance
        """
        self.escalation_engine = escalation_engine
        self.feedback_collector = feedback_collector
        self.feedback_analyzer = feedback_analyzer
        
        logger.info("Human Interface API initialized")
    
    # =========================================================================
    # ESCALATION ENDPOINTS
    # =========================================================================
    
    async def get_pending_escalations(self, supervisor_id: Optional[str] = None,
                                     decision_type: Optional[str] = None,
                                     limit: int = 20) -> Dict[str, Any]:
        """
        GET /escalations
        
        Get pending escalations for review
        """
        
        try:
            pending = self.escalation_engine.get_pending_escalations(supervisor_id)
            
            # Filter by decision type if specified
            if decision_type:
                pending = [e for e in pending if e.decision.decision_type.value == decision_type]
            
            # Sort by impact level (highest first)
            pending = sorted(pending, key=lambda e: e.decision.impact_level, reverse=True)
            
            # Limit results
            pending = pending[:limit]
            
            # Convert to JSON-serializable format
            escalations = []
            for e in pending:
                escalations.append({
                    'escalation_id': e.escalation_id,
                    'decision_id': e.decision_id,
                    'decision_type': e.decision.decision_type.value,
                    'description': e.decision.description,
                    'recommended_action': e.decision.recommended_action,
                    'confidence': e.decision.confidence,
                    'impact_level': e.decision.impact_level,
                    'escalation_reason': e.escalation_reason,
                    'required_expertise': e.required_expertise,
                    'assigned_supervisor': e.assigned_supervisor,
                    'deadline_ms': e.deadline_ms,
                    'context': e.decision.context,
                    'timestamp_ms': e.timestamp_ms,
                })
            
            return {
                'success': True,
                'count': len(escalations),
                'escalations': escalations
            }
        
        except Exception as e:
            logger.error(f"Error getting escalations: {e}")
            return {'success': False, 'error': str(e)}
    
    async def submit_escalation_review(self, escalation_id: str, supervisor_id: str,
                                      decision: str, reasoning: str,
                                      modified_action: Optional[str] = None,
                                      confidence_feedback: float = 0.5) -> Dict[str, Any]:
        """
        POST /escalations/{id}/review
        
        Submit human review of escalation
        """
        
        try:
            # Validate decision
            if decision not in ["approve", "reject", "modify"]:
                return {
                    'success': False,
                    'error': f"Invalid decision '{decision}'. Must be 'approve', 'reject', or 'modify'."
                }
            
            # Submit review
            review = await self.escalation_engine.submit_review(
                escalation_id=escalation_id,
                supervisor_id=supervisor_id,
                decision=decision,
                reasoning=reasoning,
                modified_action=modified_action,
                confidence_feedback=confidence_feedback
            )
            
            if not review:
                return {'success': False, 'error': 'Escalation not found'}
            
            return {
                'success': True,
                'review_id': review.review_id,
                'decision': decision,
                'message': f"Review submitted: {decision}"
            }
        
        except Exception as e:
            logger.error(f"Error submitting review: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_escalation_history(self, limit: int = 100) -> Dict[str, Any]:
        """
        GET /escalations/history
        
        Get escalation history
        """
        
        try:
            history = self.escalation_engine.get_escalation_history(limit=limit)
            
            return {
                'success': True,
                'count': len(history),
                'history': history
            }
        
        except Exception as e:
            logger.error(f"Error getting history: {e}")
            return {'success': False, 'error': str(e)}
    
    # =========================================================================
    # FEEDBACK ENDPOINTS
    # =========================================================================
    
    async def submit_feedback(self, feedback_type: str, supervisor_id: str,
                             target_id: str, rating: int,
                             category: str, comment: str,
                             structured_data: Optional[Dict] = None) -> Dict[str, Any]:
        """
        POST /feedback
        
        Submit feedback
        """
        
        try:
            from core.human_loop.feedback import FeedbackType, FeedbackCategory
            
            # Validate rating
            if not 1 <= rating <= 5:
                return {'success': False, 'error': 'Rating must be 1-5'}
            
            # Convert string enum values
            try:
                ft = FeedbackType[feedback_type.upper()]
            except KeyError:
                return {'success': False, 'error': f"Invalid feedback_type: {feedback_type}"}
            
            try:
                fc = FeedbackCategory[category.upper()]
            except KeyError:
                return {'success': False, 'error': f"Invalid category: {category}"}
            
            # Submit feedback
            feedback = self.feedback_collector.submit_feedback(
                feedback_type=ft,
                supervisor_id=supervisor_id,
                target_id=target_id,
                rating=rating,
                category=fc,
                comment=comment,
                structured_data=structured_data
            )
            
            if not feedback:
                return {'success': False, 'error': 'Failed to create feedback'}
            
            return {
                'success': True,
                'feedback_id': feedback.feedback_id,
                'message': 'Feedback submitted successfully'
            }
        
        except Exception as e:
            logger.error(f"Error submitting feedback: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_feedback_stats(self, target_id: Optional[str] = None) -> Dict[str, Any]:
        """
        GET /feedback/stats
        
        Get feedback statistics
        """
        
        try:
            if target_id:
                # Get stats for specific target
                from core.human_loop.feedback import FeedbackType
                
                stats = {}
                for ft in FeedbackType:
                    agg = await self.feedback_collector.aggregate_feedback(target_id, ft)
                    if agg:
                        stats[ft.value] = {
                            'total_count': agg.total_feedback_count,
                            'average_rating': agg.average_rating,
                            'sentiment_distribution': agg.sentiment_distribution,
                            'category_ratings': agg.category_ratings,
                            'trend': agg.trend,
                        }
                
                return {
                    'success': True,
                    'target_id': target_id,
                    'stats': stats
                }
            else:
                # Get overall stats
                total_feedback = len(self.feedback_collector.feedback_store)
                
                # Get worst performers
                worst = self.feedback_analyzer.get_worst_performers(5)
                best = self.feedback_analyzer.get_best_performers(5)
                
                # Get trends
                trends = await self.feedback_analyzer.detect_trends()
                declining = [t for t, trend in trends.items() if trend == 'declining']
                improving = [t for t, trend in trends.items() if trend == 'improving']
                
                return {
                    'success': True,
                    'total_feedback_count': total_feedback,
                    'worst_performers': worst,
                    'best_performers': best,
                    'declining_targets': declining[:10],
                    'improving_targets': improving[:10],
                }
        
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_feedback_for_target(self, target_id: str,
                                     feedback_type: Optional[str] = None,
                                     limit: int = 50) -> Dict[str, Any]:
        """
        GET /feedback/target/{id}
        
        Get all feedback for a target
        """
        
        try:
            from core.human_loop.feedback import FeedbackType
            
            # Get feedback
            feedback_list = self.feedback_collector.get_feedback_for_target(target_id, limit=limit)
            
            # Filter by type if specified
            if feedback_type:
                ft = FeedbackType[feedback_type.upper()]
                feedback_list = [f for f in feedback_list if f.feedback_type == ft]
            
            # Convert to JSON
            feedback_data = []
            for f in feedback_list:
                feedback_data.append({
                    'feedback_id': f.feedback_id,
                    'supervisor_id': f.supervisor_id,
                    'rating': f.rating,
                    'sentiment': f.sentiment.value,
                    'category': f.category.value,
                    'comment': f.comment,
                    'timestamp_ms': f.timestamp_ms,
                })
            
            return {
                'success': True,
                'target_id': target_id,
                'count': len(feedback_data),
                'feedback': feedback_data
            }
        
        except Exception as e:
            logger.error(f"Error getting feedback: {e}")
            return {'success': False, 'error': str(e)}
    
    # =========================================================================
    # INSIGHTS ENDPOINTS
    # =========================================================================
    
    async def get_insights(self) -> Dict[str, Any]:
        """
        GET /insights
        
        Get system insights from feedback analysis
        """
        
        try:
            insights = await self.feedback_analyzer.analyze_feedback()
            
            # Convert to JSON
            insights_data = []
            for insight in insights:
                insights_data.append({
                    'insight_id': insight.insight_id,
                    'topic': insight.topic,
                    'finding': insight.finding,
                    'confidence': insight.confidence,
                    'recommended_action': insight.recommended_action,
                    'affected_targets': insight.affected_targets,
                    'timestamp_ms': insight.timestamp_ms,
                })
            
            return {
                'success': True,
                'count': len(insights_data),
                'insights': insights_data
            }
        
        except Exception as e:
            logger.error(f"Error getting insights: {e}")
            return {'success': False, 'error': str(e)}
    
    # =========================================================================
    # SUPERVISOR ENDPOINTS
    # =========================================================================
    
    def get_supervisors(self) -> Dict[str, Any]:
        """
        GET /supervisors
        
        Get list of all supervisors
        """
        
        try:
            supervisors = []
            
            for supervisor_id, expertise in self.escalation_engine.supervisor_expertise.items():
                # Count escalations assigned to this supervisor
                assigned = sum(
                    1 for e in self.escalation_engine.escalations.values()
                    if e.assigned_supervisor == supervisor_id
                )
                
                # Count reviews submitted
                reviews = sum(
                    1 for r in self.escalation_engine.reviews.values()
                    if r.supervisor_id == supervisor_id
                )
                
                supervisors.append({
                    'supervisor_id': supervisor_id,
                    'expertise': expertise,
                    'escalations_assigned': assigned,
                    'reviews_submitted': reviews,
                })
            
            return {
                'success': True,
                'count': len(supervisors),
                'supervisors': supervisors
            }
        
        except Exception as e:
            logger.error(f"Error getting supervisors: {e}")
            return {'success': False, 'error': str(e)}
    
    def register_supervisor(self, supervisor_id: str, expertise: List[str]) -> Dict[str, Any]:
        """
        POST /supervisors
        
        Register a new supervisor
        """
        
        try:
            self.escalation_engine.register_supervisor(supervisor_id, expertise)
            
            return {
                'success': True,
                'supervisor_id': supervisor_id,
                'message': 'Supervisor registered successfully'
            }
        
        except Exception as e:
            logger.error(f"Error registering supervisor: {e}")
            return {'success': False, 'error': str(e)}
    
    # =========================================================================
    # SYSTEM ENDPOINTS
    # =========================================================================
    
    def get_system_health(self) -> Dict[str, Any]:
        """
        GET /system/health
        
        Get system health metrics
        """
        
        try:
            escalation_stats = self.escalation_engine.get_escalation_stats()
            
            return {
                'success': True,
                'timestamp_ms': int(datetime.now().timestamp() * 1000),
                'escalations': {
                    'total': escalation_stats['total_escalations'],
                    'pending': escalation_stats['pending'],
                    'approved': escalation_stats['approved'],
                    'rejected': escalation_stats['rejected'],
                    'modified': escalation_stats['modified'],
                    'approval_rate': escalation_stats['approval_rate'],
                    'modification_rate': escalation_stats['modification_rate'],
                },
                'feedback': {
                    'total_feedback_count': len(self.feedback_collector.feedback_store),
                    'targets_reviewed': len(self.feedback_collector.feedback_by_target),
                    'supervisors_active': len(self.feedback_collector.feedback_by_supervisor),
                },
                'system_status': 'healthy' if escalation_stats['total_escalations'] > 0 else 'idle'
            }
        
        except Exception as e:
            logger.error(f"Error getting health: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_analytics(self) -> Dict[str, Any]:
        """
        GET /analytics
        
        Get comprehensive analytics
        """
        
        try:
            stats = self.escalation_engine.get_escalation_stats()
            trends = await self.feedback_analyzer.detect_trends()
            
            return {
                'success': True,
                'escalation_analytics': {
                    'total_escalations': stats['total_escalations'],
                    'by_decision_type': stats['by_decision_type'],
                    'approval_rate': stats['approval_rate'],
                    'modification_rate': stats['modification_rate'],
                },
                'feedback_analytics': {
                    'total_feedback': len(self.feedback_collector.feedback_store),
                    'targets_with_feedback': len(self.feedback_collector.feedback_by_target),
                },
                'performance_trends': {
                    'improving': sum(1 for t in trends.values() if t == 'improving'),
                    'declining': sum(1 for t in trends.values() if t == 'declining'),
                    'stable': sum(1 for t in trends.values() if t == 'stable'),
                },
            }
        
        except Exception as e:
            logger.error(f"Error getting analytics: {e}")
            return {'success': False, 'error': str(e)}
    
    # =========================================================================
    # UTILITY ENDPOINTS
    # =========================================================================
    
    def health_check(self) -> Dict[str, Any]:
        """
        GET /health
        
        Simple health check
        """
        
        return {
            'status': 'ok',
            'timestamp_ms': int(datetime.now().timestamp() * 1000),
            'version': '3.0.0',
        }


def get_human_interface_api(escalation_engine, feedback_collector, feedback_analyzer) -> HumanInterfaceAPI:
    """Factory for Human Interface API"""
    return HumanInterfaceAPI(escalation_engine, feedback_collector, feedback_analyzer)


# =============================================================================
# FASTAPI WRAPPER (optional, for actual REST server)
# =============================================================================

"""
Example FastAPI wrapper for running as REST service:

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="COS Human Interface API")

# Initialize core systems (mocked here)
escalation_engine = get_escalation_engine()
feedback_collector = get_feedback_collector()
feedback_analyzer = get_feedback_analyzer(feedback_collector)

api = get_human_interface_api(escalation_engine, feedback_collector, feedback_analyzer)


@app.get("/escalations")
async def list_escalations(supervisor_id: Optional[str] = None, limit: int = 20):
    return await api.get_pending_escalations(supervisor_id, limit=limit)


@app.post("/escalations/{escalation_id}/review")
async def review_escalation(escalation_id: str, body: dict):
    return await api.submit_escalation_review(
        escalation_id=escalation_id,
        supervisor_id=body['supervisor_id'],
        decision=body['decision'],
        reasoning=body['reasoning'],
        modified_action=body.get('modified_action'),
        confidence_feedback=body.get('confidence_feedback', 0.5)
    )


@app.post("/feedback")
async def post_feedback(body: dict):
    return await api.submit_feedback(
        feedback_type=body['feedback_type'],
        supervisor_id=body['supervisor_id'],
        target_id=body['target_id'],
        rating=body['rating'],
        category=body['category'],
        comment=body['comment'],
        structured_data=body.get('structured_data')
    )


@app.get("/feedback/stats")
async def get_stats(target_id: Optional[str] = None):
    return await api.get_feedback_stats(target_id)


@app.get("/system/health")
def health():
    return api.get_system_health()


@app.get("/health")
def check():
    return api.health_check()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
"""


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("Human Interface API - Phase 3c Task 10")
    print("="*60)
    
    print("\nEndpoints:")
    print("  GET  /escalations               - List pending escalations")
    print("  POST /escalations/{id}/review   - Submit escalation review")
    print("  GET  /escalations/history       - Get escalation history")
    print("  POST /feedback                  - Submit feedback")
    print("  GET  /feedback/stats            - Get feedback statistics")
    print("  GET  /feedback/target/{id}      - Get feedback for target")
    print("  GET  /insights                  - Get system insights")
    print("  GET  /supervisors               - List all supervisors")
    print("  POST /supervisors               - Register supervisor")
    print("  GET  /system/health             - System health metrics")
    print("  GET  /analytics                 - Comprehensive analytics")
    print("  GET  /health                    - Health check")
    
    print("\n✓ Human Interface API module loaded")
