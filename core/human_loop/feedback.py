#!/usr/bin/env python3
"""
Phase 3c: Task 9 - Feedback Collection System

System for collecting, analyzing, and applying human feedback to improve AI decisions.

Features:
- Multi-level feedback (decision, agent, system)
- Structured feedback collection
- Sentiment analysis
- Pattern detection
- Learning metrics
- Feedback history
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid

logger = logging.getLogger(__name__)


# =============================================================================
# FEEDBACK TYPES & SENTIMENT
# =============================================================================

class FeedbackType(Enum):
    """Types of feedback"""
    DECISION_QUALITY = "decision_quality"      # Quality of specific decision
    AGENT_PERFORMANCE = "agent_performance"    # Performance of specific agent
    SYSTEM_QUALITY = "system_quality"          # Overall system performance
    CONFIDENCE_CALIBRATION = "confidence_calibration"  # System confidence accuracy
    PROCESS_EFFICIENCY = "process_efficiency"  # Process/workflow efficiency


class Sentiment(Enum):
    """Feedback sentiment"""
    VERY_NEGATIVE = "very_negative"     # -2
    NEGATIVE = "negative"               # -1
    NEUTRAL = "neutral"                 # 0
    POSITIVE = "positive"               # +1
    VERY_POSITIVE = "very_positive"     # +2


class FeedbackCategory(Enum):
    """Feedback categories for analysis"""
    ACCURACY = "accuracy"              # Correctness of decision
    TIMELINESS = "timeliness"         # Speed of decision
    RELEVANCE = "relevance"           # Relevance to problem
    CLARITY = "clarity"               # Clarity of reasoning
    COMPLETENESS = "completeness"     # Completeness of analysis
    EFFICIENCY = "efficiency"         # Resource efficiency
    SAFETY = "safety"                 # Safety/risk considerations


# =============================================================================
# FEEDBACK MODELS
# =============================================================================

@dataclass
class Feedback:
    """Structured feedback from human"""
    feedback_id: str
    feedback_type: FeedbackType
    supervisor_id: str
    target_id: str                     # Decision, agent, or system ID
    rating: int                        # 1-5 scale
    sentiment: Sentiment
    category: FeedbackCategory
    comment: str
    structured_data: Dict[str, Any] = field(default_factory=dict)
    timestamp_ms: int = field(default_factory=lambda: int(datetime.now().timestamp() * 1000))


@dataclass
class FeedbackAggregation:
    """Aggregated feedback statistics"""
    target_id: str
    feedback_type: FeedbackType
    total_feedback_count: int
    average_rating: float              # 1-5
    sentiment_distribution: Dict[str, int]  # Sentiment -> count
    category_ratings: Dict[str, float] # Category -> avg rating
    trend: str                         # "improving", "declining", "stable"
    last_update_ms: int


@dataclass
class FeedbackInsight:
    """Insight derived from feedback patterns"""
    insight_id: str
    topic: str                         # What the insight is about
    finding: str                       # Key finding
    confidence: float                  # 0-1, confidence in insight
    recommended_action: str            # What to do about it
    affected_targets: List[str]        # IDs affected by this insight
    timestamp_ms: int = field(default_factory=lambda: int(datetime.now().timestamp() * 1000))


# =============================================================================
# FEEDBACK COLLECTOR
# =============================================================================

class FeedbackCollector:
    """
    Collects feedback from human supervisors
    
    Responsibility:
    - Accept feedback submissions
    - Validate feedback quality
    - Store structured data
    - Track feedback history
    - Aggregate statistics
    """
    
    def __init__(self):
        """Initialize feedback collector"""
        
        # Storage
        self.feedback_store: Dict[str, Feedback] = {}
        self.feedback_by_target: Dict[str, List[str]] = {}  # target_id -> feedback_ids
        self.feedback_by_supervisor: Dict[str, List[str]] = {}  # supervisor_id -> feedback_ids
        
        # Aggregations
        self.aggregations: Dict[str, FeedbackAggregation] = {}
        
        # Insights
        self.insights: Dict[str, FeedbackInsight] = []
        
        logger.info("Feedback Collector initialized")
    
    def submit_feedback(self, feedback_type: FeedbackType, supervisor_id: str,
                       target_id: str, rating: int, category: FeedbackCategory,
                       comment: str, sentiment: Optional[Sentiment] = None,
                       structured_data: Optional[Dict] = None) -> Feedback:
        """
        Submit feedback
        
        Args:
            feedback_type: Type of feedback
            supervisor_id: ID of supervisor providing feedback
            target_id: ID of target (decision, agent, or system)
            rating: Rating 1-5
            category: Feedback category
            comment: Text feedback
            sentiment: Sentiment (auto-detected if not provided)
            structured_data: Optional structured data
            
        Returns:
            Feedback object
        """
        
        # Validate
        if not 1 <= rating <= 5:
            logger.error(f"Invalid rating {rating} (must be 1-5)")
            return None
        
        # Auto-detect sentiment if not provided
        if sentiment is None:
            sentiment = self._detect_sentiment(rating, comment)
        
        # Create feedback
        feedback = Feedback(
            feedback_id=str(uuid.uuid4()),
            feedback_type=feedback_type,
            supervisor_id=supervisor_id,
            target_id=target_id,
            rating=rating,
            sentiment=sentiment,
            category=category,
            comment=comment,
            structured_data=structured_data or {}
        )
        
        # Store
        self.feedback_store[feedback.feedback_id] = feedback
        
        # Index by target
        if target_id not in self.feedback_by_target:
            self.feedback_by_target[target_id] = []
        self.feedback_by_target[target_id].append(feedback.feedback_id)
        
        # Index by supervisor
        if supervisor_id not in self.feedback_by_supervisor:
            self.feedback_by_supervisor[supervisor_id] = []
        self.feedback_by_supervisor[supervisor_id].append(feedback.feedback_id)
        
        logger.info(
            f"Feedback submitted: {feedback.feedback_id} "
            f"(type={feedback_type.value}, target={target_id}, rating={rating})"
        )
        
        return feedback
    
    def _detect_sentiment(self, rating: int, comment: str) -> Sentiment:
        """Auto-detect sentiment from rating and comment"""
        
        # Primary: rating-based
        if rating == 5:
            sentiment = Sentiment.VERY_POSITIVE
        elif rating == 4:
            sentiment = Sentiment.POSITIVE
        elif rating == 3:
            sentiment = Sentiment.NEUTRAL
        elif rating == 2:
            sentiment = Sentiment.NEGATIVE
        else:
            sentiment = Sentiment.VERY_NEGATIVE
        
        # Optional: adjust based on comment keywords (simple heuristic)
        negative_words = ["bad", "poor", "wrong", "failed", "issue", "problem", "terrible"]
        positive_words = ["good", "great", "excellent", "helpful", "correct", "perfect"]
        
        comment_lower = comment.lower()
        
        negative_count = sum(1 for word in negative_words if word in comment_lower)
        positive_count = sum(1 for word in positive_words if word in comment_lower)
        
        # Adjust if comment contradicts rating
        if positive_count > negative_count and rating < 4:
            sentiment = Sentiment(min(Sentiment.POSITIVE.value, sentiment.value + 1))
        elif negative_count > positive_count and rating > 2:
            sentiment = Sentiment(max(Sentiment.NEGATIVE.value, sentiment.value - 1))
        
        return sentiment
    
    async def aggregate_feedback(self, target_id: str,
                                feedback_type: FeedbackType) -> FeedbackAggregation:
        """
        Aggregate feedback for a target
        
        Args:
            target_id: Target ID to aggregate feedback for
            feedback_type: Type of feedback
            
        Returns:
            FeedbackAggregation
        """
        
        if target_id not in self.feedback_by_target:
            return None
        
        feedback_ids = self.feedback_by_target[target_id]
        feedback_list = [
            self.feedback_store[fid] for fid in feedback_ids
            if self.feedback_store[fid].feedback_type == feedback_type
        ]
        
        if not feedback_list:
            return None
        
        # Calculate metrics
        ratings = [f.rating for f in feedback_list]
        avg_rating = sum(ratings) / len(ratings)
        
        # Sentiment distribution
        sentiment_dist = {}
        for f in feedback_list:
            sentiment_name = f.sentiment.value
            sentiment_dist[sentiment_name] = sentiment_dist.get(sentiment_name, 0) + 1
        
        # Category ratings
        category_ratings = {}
        category_counts = {}
        for f in feedback_list:
            cat_name = f.category.value
            if cat_name not in category_ratings:
                category_ratings[cat_name] = 0
                category_counts[cat_name] = 0
            category_ratings[cat_name] += f.rating
            category_counts[cat_name] += 1
        
        for cat in category_ratings:
            category_ratings[cat] /= category_counts[cat]
        
        # Determine trend
        recent_feedback = sorted(feedback_list, key=lambda f: f.timestamp_ms)[-5:]
        recent_avg = sum(f.rating for f in recent_feedback) / len(recent_feedback)
        
        if recent_avg > avg_rating + 0.5:
            trend = "improving"
        elif recent_avg < avg_rating - 0.5:
            trend = "declining"
        else:
            trend = "stable"
        
        # Create aggregation
        aggregation = FeedbackAggregation(
            target_id=target_id,
            feedback_type=feedback_type,
            total_feedback_count=len(feedback_list),
            average_rating=avg_rating,
            sentiment_distribution=sentiment_dist,
            category_ratings=category_ratings,
            trend=trend,
            last_update_ms=int(datetime.now().timestamp() * 1000)
        )
        
        # Cache
        agg_key = f"{target_id}:{feedback_type.value}"
        self.aggregations[agg_key] = aggregation
        
        logger.info(
            f"Aggregated feedback for {target_id}: "
            f"avg_rating={avg_rating:.1f}/5, trend={trend}"
        )
        
        return aggregation
    
    def get_feedback_for_target(self, target_id: str,
                                feedback_type: Optional[FeedbackType] = None,
                                limit: int = 100) -> List[Feedback]:
        """Get feedback for a target"""
        
        if target_id not in self.feedback_by_target:
            return []
        
        feedback_ids = self.feedback_by_target[target_id]
        feedback_list = [self.feedback_store[fid] for fid in feedback_ids]
        
        if feedback_type:
            feedback_list = [f for f in feedback_list if f.feedback_type == feedback_type]
        
        # Most recent first
        feedback_list.sort(key=lambda f: f.timestamp_ms, reverse=True)
        return feedback_list[:limit]
    
    def get_feedback_by_supervisor(self, supervisor_id: str,
                                   limit: int = 100) -> List[Feedback]:
        """Get feedback submitted by a supervisor"""
        
        if supervisor_id not in self.feedback_by_supervisor:
            return []
        
        feedback_ids = self.feedback_by_supervisor[supervisor_id]
        feedback_list = [self.feedback_store[fid] for fid in feedback_ids]
        
        feedback_list.sort(key=lambda f: f.timestamp_ms, reverse=True)
        return feedback_list[:limit]


# =============================================================================
# FEEDBACK ANALYZER
# =============================================================================

class FeedbackAnalyzer:
    """
    Analyze feedback to derive insights and recommendations
    
    Detects:
    - Performance trends
    - Problem areas
    - Improvement opportunities
    - Systematic issues
    """
    
    def __init__(self, collector: FeedbackCollector):
        """Initialize analyzer"""
        self.collector = collector
        self.insights: List[FeedbackInsight] = []
        logger.info("Feedback Analyzer initialized")
    
    async def analyze_feedback(self) -> List[FeedbackInsight]:
        """
        Analyze all feedback for insights
        
        Returns:
            List of insights
        """
        
        insights = []
        
        # Analyze by target
        for target_id in self.collector.feedback_by_target.keys():
            target_insights = await self._analyze_target(target_id)
            insights.extend(target_insights)
        
        # Analyze by feedback type
        type_insights = await self._analyze_by_type()
        insights.extend(type_insights)
        
        # Analyze by category
        category_insights = await self._analyze_by_category()
        insights.extend(category_insights)
        
        self.insights = insights
        
        logger.info(f"Analysis complete: {len(insights)} insights generated")
        
        return insights
    
    async def _analyze_target(self, target_id: str) -> List[FeedbackInsight]:
        """Analyze feedback for specific target"""
        
        insights = []
        feedback_list = self.collector.get_feedback_for_target(target_id)
        
        if not feedback_list:
            return insights
        
        # Check for consistently low ratings
        avg_rating = sum(f.rating for f in feedback_list) / len(feedback_list)
        
        if avg_rating <= 2.0:
            insight = FeedbackInsight(
                insight_id=str(uuid.uuid4()),
                topic=f"Low performance for {target_id}",
                finding=f"Average rating {avg_rating:.1f}/5 indicates poor performance",
                confidence=min(1.0, len(feedback_list) / 10.0),  # More feedback = higher confidence
                recommended_action="Review and improve this target",
                affected_targets=[target_id]
            )
            insights.append(insight)
        
        # Check for high variance (inconsistent)
        ratings = [f.rating for f in feedback_list]
        variance = sum((r - avg_rating) ** 2 for r in ratings) / len(ratings)
        std_dev = variance ** 0.5
        
        if std_dev > 1.5:
            insight = FeedbackInsight(
                insight_id=str(uuid.uuid4()),
                topic=f"Inconsistent performance for {target_id}",
                finding=f"High variance (std_dev={std_dev:.1f}) indicates inconsistent results",
                confidence=0.7,
                recommended_action="Identify causes of inconsistency",
                affected_targets=[target_id]
            )
            insights.append(insight)
        
        return insights
    
    async def _analyze_by_type(self) -> List[FeedbackInsight]:
        """Analyze feedback by type"""
        
        insights = []
        type_ratings = {}
        
        for feedback in self.collector.feedback_store.values():
            ftype = feedback.feedback_type.value
            if ftype not in type_ratings:
                type_ratings[ftype] = []
            type_ratings[ftype].append(feedback.rating)
        
        # Identify weakest feedback types
        for ftype, ratings in sorted(type_ratings.items(),
                                    key=lambda x: sum(x[1]) / len(x[1])):
            avg_rating = sum(ratings) / len(ratings)
            
            if avg_rating < 3.0 and len(ratings) >= 5:
                insight = FeedbackInsight(
                    insight_id=str(uuid.uuid4()),
                    topic=f"Weakness in {ftype}",
                    finding=f"{ftype} consistently receives low ratings ({avg_rating:.1f}/5)",
                    confidence=min(1.0, len(ratings) / 20.0),
                    recommended_action=f"Improve {ftype} processes",
                    affected_targets=[]
                )
                insights.append(insight)
        
        return insights
    
    async def _analyze_by_category(self) -> List[FeedbackInsight]:
        """Analyze feedback by category"""
        
        insights = []
        category_ratings = {}
        
        for feedback in self.collector.feedback_store.values():
            cat = feedback.category.value
            if cat not in category_ratings:
                category_ratings[cat] = []
            category_ratings[cat].append(feedback.rating)
        
        # Identify weakest categories
        for cat, ratings in sorted(category_ratings.items(),
                                  key=lambda x: sum(x[1]) / len(x[1])):
            avg_rating = sum(ratings) / len(ratings)
            
            if avg_rating < 3.0:
                insight = FeedbackInsight(
                    insight_id=str(uuid.uuid4()),
                    topic=f"Weakness in {cat}",
                    finding=f"{cat} is a weakness area (avg={avg_rating:.1f}/5)",
                    confidence=min(1.0, len(ratings) / 15.0),
                    recommended_action=f"Focus on improving {cat}",
                    affected_targets=[]
                )
                insights.append(insight)
        
        return insights
    
    async def detect_trends(self) -> Dict[str, str]:
        """
        Detect trends in feedback over time
        
        Returns:
            Dict of {target_id: trend}
        """
        
        trends = {}
        
        for target_id in self.collector.feedback_by_target.keys():
            feedback_list = self.collector.get_feedback_for_target(target_id)
            
            if len(feedback_list) < 3:
                continue
            
            # Split into early and recent
            mid = len(feedback_list) // 2
            early_avg = sum(f.rating for f in feedback_list[mid:]) / (len(feedback_list) - mid)
            recent_avg = sum(f.rating for f in feedback_list[:mid]) / mid
            
            if recent_avg > early_avg + 0.5:
                trends[target_id] = "improving"
            elif recent_avg < early_avg - 0.5:
                trends[target_id] = "declining"
            else:
                trends[target_id] = "stable"
        
        return trends
    
    def get_worst_performers(self, limit: int = 10) -> List[Tuple[str, float]]:
        """Get worst performing targets"""
        
        target_ratings = {}
        
        for target_id in self.collector.feedback_by_target.keys():
            feedback_list = self.collector.get_feedback_for_target(target_id)
            if feedback_list:
                avg = sum(f.rating for f in feedback_list) / len(feedback_list)
                target_ratings[target_id] = avg
        
        return sorted(target_ratings.items(), key=lambda x: x[1])[:limit]
    
    def get_best_performers(self, limit: int = 10) -> List[Tuple[str, float]]:
        """Get best performing targets"""
        
        target_ratings = {}
        
        for target_id in self.collector.feedback_by_target.keys():
            feedback_list = self.collector.get_feedback_for_target(target_id)
            if feedback_list:
                avg = sum(f.rating for f in feedback_list) / len(feedback_list)
                target_ratings[target_id] = avg
        
        return sorted(target_ratings.items(), key=lambda x: x[1], reverse=True)[:limit]


def get_feedback_collector() -> FeedbackCollector:
    """Factory for feedback collector"""
    return FeedbackCollector()


def get_feedback_analyzer(collector: FeedbackCollector) -> FeedbackAnalyzer:
    """Factory for feedback analyzer"""
    return FeedbackAnalyzer(collector)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("Feedback Collection System - Phase 3c Task 9")
    print("="*60)
    
    print("\nFeatures:")
    print("  ✓ Structured feedback submission")
    print("  ✓ Multi-type feedback (decision, agent, system)")
    print("  ✓ Sentiment analysis")
    print("  ✓ Rating aggregation & statistics")
    print("  ✓ Trend detection")
    print("  ✓ Performance analysis")
    print("  ✓ Insight generation")
    print("  ✓ Worst/best performer ranking")
    
    print("\n✓ Feedback Collection System module loaded")
