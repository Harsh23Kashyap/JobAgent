"""
Interview Rating System for Resume Matcher
Implements 5-point interview rating scale that affects resume matching weights
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import statistics
import json

from src.core.enhanced_config import get_enhanced_config_manager, is_feature_enabled
from src.core.cache_service import get_cache_service
from src.data.data_manager import DataManager
from src.utils.logger import get_logger

logger = get_logger(__name__, "interview_rating")

class InterviewRating(Enum):
    """5-point interview rating scale"""
    STRONG_HIRE = 5
    HIRE = 4
    LEAN_HIRE = 3
    LEAN_NO_HIRE = 2
    NO_HIRE = 1

    @classmethod
    def from_string(cls, rating_str: str) -> 'InterviewRating':
        """Convert string to InterviewRating"""
        rating_map = {
            'strong_hire': cls.STRONG_HIRE,
            'hire': cls.HIRE,
            'lean_hire': cls.LEAN_HIRE,
            'lean_no_hire': cls.LEAN_NO_HIRE,
            'no_hire': cls.NO_HIRE,
            'strong hire': cls.STRONG_HIRE,
            'lean hire': cls.LEAN_HIRE,
            'lean no hire': cls.LEAN_NO_HIRE,
            'no hire': cls.NO_HIRE
        }
        return rating_map.get(rating_str.lower(), cls.LEAN_HIRE)

    def get_multiplier(self) -> float:
        """Get score multiplier for this rating"""
        config = get_enhanced_config_manager().get_interview_rating_config()
        rating_impact = config.get('rating_impact', {})

        multiplier_map = {
            self.STRONG_HIRE: rating_impact.get('score_multiplier_strong_hire', 1.2),
            self.HIRE: rating_impact.get('score_multiplier_hire', 1.1),
            self.LEAN_HIRE: rating_impact.get('score_multiplier_lean_hire', 1.0),
            self.LEAN_NO_HIRE: rating_impact.get('score_multiplier_lean_no_hire', 0.9),
            self.NO_HIRE: rating_impact.get('score_multiplier_no_hire', 0.8)
        }
        return multiplier_map.get(self, 1.0)

    def get_description(self) -> str:
        """Get human-readable description"""
        descriptions = {
            self.STRONG_HIRE: "Strong Hire - Exceptional candidate, immediate offer",
            self.HIRE: "Hire - Strong candidate, recommend for hire",
            self.LEAN_HIRE: "Lean Hire - Good candidate, acceptable with reservations",
            self.LEAN_NO_HIRE: "Lean No Hire - Concerns outweigh positives, likely reject",
            self.NO_HIRE: "No Hire - Not suitable, definite reject"
        }
        return descriptions.get(self, "Unknown rating")

@dataclass
class InterviewFeedback:
    """Individual interview feedback"""
    feedback_id: str
    resume_id: str
    interviewer_id: str
    interviewer_name: str
    rating: InterviewRating
    interview_type: str  # technical, behavioral, system_design, etc.
    feedback_text: Optional[str] = None
    strengths: List[str] = None
    concerns: List[str] = None
    recommendations: Optional[str] = None
    interview_date: datetime = None
    created_at: datetime = None

    def __post_init__(self):
        if self.strengths is None:
            self.strengths = []
        if self.interview_date is None:
            self.interview_date = datetime.now()
        if self.created_at is None:
            self.created_at = datetime.now()

@dataclass
class CandidateInterviewSummary:
    """Summary of all interviews for a candidate"""
    resume_id: str
    total_interviews: int
    average_rating: float
    rating_distribution: Dict[InterviewRating, int]
    overall_recommendation: InterviewRating
    confidence: float
    interview_feedbacks: List[InterviewFeedback]
    score_multiplier: float
    last_updated: datetime

class InterviewRatingService:
    """Service for managing interview ratings and their impact on matching"""

    def __init__(self):
        self.config = get_enhanced_config_manager().get_interview_rating_config()
        self.cache = get_cache_service()
        self.data_manager = DataManager()

    def add_interview_feedback(self, feedback: InterviewFeedback) -> bool:
        """Add new interview feedback for a candidate"""
        try:
            if not is_feature_enabled('interview_ratings'):
                logger.warning("Interview ratings feature is disabled")
                return False

            # Store feedback
            feedback_data = self._serialize_feedback(feedback)
            cache_key = f"interview_feedback:{feedback.resume_id}:{feedback.feedback_id}"

            # Store individual feedback
            self.cache.set_json(cache_key, feedback_data)

            # Update candidate summary
            self._update_candidate_summary(feedback.resume_id)

            logger.info(f"Added interview feedback {feedback.feedback_id} for resume {feedback.resume_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to add interview feedback: {str(e)}")
            return False

    def get_candidate_interview_summary(self, resume_id: str) -> Optional[CandidateInterviewSummary]:
        """Get interview summary for a candidate"""
        try:
            if not is_feature_enabled('interview_ratings'):
                return None

            cache_key = f"interview_summary:{resume_id}"
            cached_summary = self.cache.get_json(cache_key)

            if cached_summary:
                return self._deserialize_summary(cached_summary)

            # If no cached summary, create one from individual feedbacks
            return self._create_candidate_summary(resume_id)

        except Exception as e:
            logger.error(f"Failed to get interview summary for {resume_id}: {str(e)}")
            return None

    def get_interview_multiplier(self, resume_id: str) -> float:
        """Get the score multiplier for a candidate based on interview ratings"""
        try:
            summary = self.get_candidate_interview_summary(resume_id)
            if not summary or summary.total_interviews == 0:
                return 1.0  # No interviews = neutral multiplier

            return summary.score_multiplier

        except Exception as e:
            logger.error(f"Failed to get interview multiplier for {resume_id}: {str(e)}")
            return 1.0  # Default to neutral on error

    def update_interview_feedback(self, feedback_id: str, resume_id: str, updates: Dict[str, Any]) -> bool:
        """Update existing interview feedback"""
        try:
            cache_key = f"interview_feedback:{resume_id}:{feedback_id}"
            existing_feedback = self.cache.get_json(cache_key)

            if not existing_feedback:
                logger.warning(f"Interview feedback {feedback_id} not found")
                return False

            # Apply updates
            for field, value in updates.items():
                if field in existing_feedback:
                    if field == 'rating' and isinstance(value, str):
                        existing_feedback[field] = InterviewRating.from_string(value).name
                    else:
                        existing_feedback[field] = value

            existing_feedback['updated_at'] = datetime.now().isoformat()

            # Save updated feedback
            self.cache.set_json(cache_key, existing_feedback)

            # Refresh candidate summary
            self._update_candidate_summary(resume_id)

            logger.info(f"Updated interview feedback {feedback_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to update interview feedback: {str(e)}")
            return False

    def get_interviewer_statistics(self, interviewer_id: str, days: int = 90) -> Dict[str, Any]:
        """Get statistics for an interviewer's rating patterns"""
        try:
            # This would typically query a database
            # For now, we'll provide a simplified implementation

            stats = {
                'interviewer_id': interviewer_id,
                'period_days': days,
                'total_interviews': 0,
                'rating_distribution': {rating.name: 0 for rating in InterviewRating},
                'average_rating': 0.0,
                'calibration_score': 0.0,  # How well ratings correlate with hire/no-hire decisions
                'bias_indicators': []
            }

            # In a real implementation, this would analyze historical data
            # For demo purposes, return placeholder stats
            logger.info(f"Generated interviewer statistics for {interviewer_id}")
            return stats

        except Exception as e:
            logger.error(f"Failed to get interviewer statistics: {str(e)}")
            return {}

    def detect_rating_bias(self, feedbacks: List[InterviewFeedback]) -> List[Dict[str, Any]]:
        """Detect potential bias in interview ratings"""
        bias_indicators = []

        if len(feedbacks) < 3:
            return bias_indicators  # Need minimum data for bias detection

        try:
            # Rating consistency analysis
            ratings = [f.rating.value for f in feedbacks]
            rating_std = statistics.stdev(ratings) if len(ratings) > 1 else 0

            if rating_std < 0.5:
                bias_indicators.append({
                    'type': 'rating_consistency',
                    'severity': 'medium',
                    'description': 'Interviewer shows very consistent ratings (possible anchoring bias)',
                    'metric_value': rating_std
                })

            # Extreme rating bias (too many strong hires or no hires)
            extreme_ratings = sum(1 for r in ratings if r in [1, 5])
            extreme_ratio = extreme_ratings / len(ratings)

            if extreme_ratio > 0.7:
                bias_indicators.append({
                    'type': 'extreme_rating_bias',
                    'severity': 'high',
                    'description': 'High proportion of extreme ratings (strong hire/no hire)',
                    'metric_value': extreme_ratio
                })

            # Recent trend analysis
            if len(feedbacks) >= 5:
                recent_ratings = ratings[-5:]
                earlier_ratings = ratings[:-5]

                if len(earlier_ratings) > 0:
                    recent_avg = statistics.mean(recent_ratings)
                    earlier_avg = statistics.mean(earlier_ratings)
                    trend_diff = recent_avg - earlier_avg

                    if abs(trend_diff) > 1.0:
                        bias_indicators.append({
                            'type': 'rating_drift',
                            'severity': 'medium',
                            'description': f'Significant change in rating pattern over time',
                            'metric_value': trend_diff
                        })

        except Exception as e:
            logger.error(f"Bias detection failed: {str(e)}")

        return bias_indicators

    def generate_interview_insights(self, resume_id: str) -> Dict[str, Any]:
        """Generate insights and recommendations based on interview feedback"""
        try:
            summary = self.get_candidate_interview_summary(resume_id)
            if not summary:
                return {'insights': [], 'recommendations': []}

            insights = []
            recommendations = []

            # Rating consensus analysis
            if summary.total_interviews >= 2:
                rating_values = [f.rating.value for f in summary.interview_feedbacks]
                rating_std = statistics.stdev(rating_values) if len(rating_values) > 1 else 0

                if rating_std <= 0.5:
                    insights.append("Strong consensus among interviewers on candidate rating")
                elif rating_std >= 1.5:
                    insights.append("Significant disagreement among interviewers - consider additional evaluation")
                    recommendations.append("Schedule additional interviews to resolve rating discrepancy")

            # Interview type analysis
            interview_types = {}
            for feedback in summary.interview_feedbacks:
                interview_types[feedback.interview_type] = interview_types.get(feedback.interview_type, [])
                interview_types[feedback.interview_type].append(feedback.rating.value)

            for interview_type, ratings in interview_types.items():
                avg_rating = statistics.mean(ratings)
                if avg_rating >= 4.0:
                    insights.append(f"Strong performance in {interview_type} interviews")
                elif avg_rating <= 2.0:
                    insights.append(f"Concerns identified in {interview_type} interviews")

            # Overall recommendation
            if summary.average_rating >= 4.0:
                recommendations.append("Strong candidate - recommend for immediate offer")
            elif summary.average_rating >= 3.5:
                recommendations.append("Good candidate - proceed with reference checks")
            elif summary.average_rating >= 2.5:
                recommendations.append("Mixed feedback - consider team fit and specific role requirements")
            else:
                recommendations.append("Significant concerns - likely not a good fit")

            # Confidence analysis
            if summary.confidence < 0.6:
                recommendations.append("Consider additional interviews to increase confidence in assessment")

            return {
                'insights': insights,
                'recommendations': recommendations,
                'confidence': summary.confidence,
                'data_quality': 'Good' if summary.total_interviews >= 3 else 'Limited'
            }

        except Exception as e:
            logger.error(f"Failed to generate interview insights: {str(e)}")
            return {'insights': [], 'recommendations': []}

    def _update_candidate_summary(self, resume_id: str):
        """Update the cached summary for a candidate"""
        try:
            summary = self._create_candidate_summary(resume_id)
            if summary:
                cache_key = f"interview_summary:{resume_id}"
                summary_data = self._serialize_summary(summary)
                self.cache.set_json(cache_key, summary_data)

        except Exception as e:
            logger.error(f"Failed to update candidate summary for {resume_id}: {str(e)}")

    def _create_candidate_summary(self, resume_id: str) -> Optional[CandidateInterviewSummary]:
        """Create a summary from individual interview feedbacks"""
        try:
            # Get all feedbacks for this candidate
            feedbacks = self._get_candidate_feedbacks(resume_id)

            if not feedbacks:
                return None

            # Calculate statistics
            total_interviews = len(feedbacks)
            rating_values = [f.rating.value for f in feedbacks]
            average_rating = statistics.mean(rating_values)

            # Rating distribution
            rating_distribution = {}
            for rating in InterviewRating:
                rating_distribution[rating] = sum(1 for f in feedbacks if f.rating == rating)

            # Overall recommendation (weighted by confidence)
            overall_recommendation = self._calculate_overall_recommendation(feedbacks)

            # Confidence calculation (higher with more interviews and consensus)
            confidence = self._calculate_confidence(feedbacks)

            # Score multiplier based on overall recommendation
            score_multiplier = overall_recommendation.get_multiplier()

            return CandidateInterviewSummary(
                resume_id=resume_id,
                total_interviews=total_interviews,
                average_rating=average_rating,
                rating_distribution=rating_distribution,
                overall_recommendation=overall_recommendation,
                confidence=confidence,
                interview_feedbacks=feedbacks,
                score_multiplier=score_multiplier,
                last_updated=datetime.now()
            )

        except Exception as e:
            logger.error(f"Failed to create candidate summary: {str(e)}")
            return None

    def _get_candidate_feedbacks(self, resume_id: str) -> List[InterviewFeedback]:
        """Get all interview feedbacks for a candidate"""
        # In a real implementation, this would query the database
        # For now, we'll simulate by checking cache for known feedback IDs
        # This is a simplified implementation for demo purposes

        feedbacks = []
        try:
            # This would typically be a database query
            # For demo, we'll return empty list and let the system build up data
            logger.debug(f"Retrieved {len(feedbacks)} feedbacks for resume {resume_id}")

        except Exception as e:
            logger.error(f"Failed to get candidate feedbacks: {str(e)}")

        return feedbacks

    def _calculate_overall_recommendation(self, feedbacks: List[InterviewFeedback]) -> InterviewRating:
        """Calculate overall recommendation from multiple feedbacks"""
        if not feedbacks:
            return InterviewRating.LEAN_HIRE

        # Weight recent interviews more heavily
        weighted_sum = 0
        total_weight = 0

        for i, feedback in enumerate(feedbacks):
            # More recent interviews get higher weight
            recency_weight = 1.0 + (i * 0.1)  # Latest interview gets highest weight

            # Interview type weights (technical interviews weighted more for technical roles)
            type_weight = 1.2 if feedback.interview_type.lower() in ['technical', 'system_design'] else 1.0

            final_weight = recency_weight * type_weight
            weighted_sum += feedback.rating.value * final_weight
            total_weight += final_weight

        weighted_average = weighted_sum / total_weight if total_weight > 0 else 3.0

        # Convert back to rating
        if weighted_average >= 4.5:
            return InterviewRating.STRONG_HIRE
        elif weighted_average >= 3.5:
            return InterviewRating.HIRE
        elif weighted_average >= 2.5:
            return InterviewRating.LEAN_HIRE
        elif weighted_average >= 1.5:
            return InterviewRating.LEAN_NO_HIRE
        else:
            return InterviewRating.NO_HIRE

    def _calculate_confidence(self, feedbacks: List[InterviewFeedback]) -> float:
        """Calculate confidence in the overall assessment"""
        if not feedbacks:
            return 0.0

        # Base confidence on number of interviews
        interview_count_factor = min(1.0, len(feedbacks) / 3.0)  # Max at 3 interviews

        # Confidence increases with consensus
        if len(feedbacks) > 1:
            rating_values = [f.rating.value for f in feedbacks]
            rating_std = statistics.stdev(rating_values)
            consensus_factor = max(0.0, 1.0 - (rating_std / 2.0))  # Lower std = higher consensus
        else:
            consensus_factor = 0.5  # Medium confidence with single interview

        # Interview type diversity increases confidence
        interview_types = set(f.interview_type for f in feedbacks)
        diversity_factor = min(1.0, len(interview_types) / 3.0)  # Max at 3 types

        # Combined confidence score
        confidence = (interview_count_factor * 0.4) + (consensus_factor * 0.4) + (diversity_factor * 0.2)

        return min(1.0, max(0.0, confidence))

    def _serialize_feedback(self, feedback: InterviewFeedback) -> Dict[str, Any]:
        """Serialize feedback to JSON-compatible format"""
        return {
            'feedback_id': feedback.feedback_id,
            'resume_id': feedback.resume_id,
            'interviewer_id': feedback.interviewer_id,
            'interviewer_name': feedback.interviewer_name,
            'rating': feedback.rating.name,
            'interview_type': feedback.interview_type,
            'feedback_text': feedback.feedback_text,
            'strengths': feedback.strengths,
            'concerns': feedback.concerns,
            'recommendations': feedback.recommendations,
            'interview_date': feedback.interview_date.isoformat() if feedback.interview_date else None,
            'created_at': feedback.created_at.isoformat() if feedback.created_at else None
        }

    def _serialize_summary(self, summary: CandidateInterviewSummary) -> Dict[str, Any]:
        """Serialize summary to JSON-compatible format"""
        return {
            'resume_id': summary.resume_id,
            'total_interviews': summary.total_interviews,
            'average_rating': summary.average_rating,
            'rating_distribution': {rating.name: count for rating, count in summary.rating_distribution.items()},
            'overall_recommendation': summary.overall_recommendation.name,
            'confidence': summary.confidence,
            'interview_feedbacks': [self._serialize_feedback(f) for f in summary.interview_feedbacks],
            'score_multiplier': summary.score_multiplier,
            'last_updated': summary.last_updated.isoformat()
        }

    def _deserialize_summary(self, data: Dict[str, Any]) -> CandidateInterviewSummary:
        """Deserialize summary from JSON format"""
        rating_distribution = {}
        for rating_name, count in data['rating_distribution'].items():
            rating_distribution[InterviewRating[rating_name]] = count

        interview_feedbacks = []
        for feedback_data in data['interview_feedbacks']:
            feedback = InterviewFeedback(
                feedback_id=feedback_data['feedback_id'],
                resume_id=feedback_data['resume_id'],
                interviewer_id=feedback_data['interviewer_id'],
                interviewer_name=feedback_data['interviewer_name'],
                rating=InterviewRating[feedback_data['rating']],
                interview_type=feedback_data['interview_type'],
                feedback_text=feedback_data['feedback_text'],
                strengths=feedback_data['strengths'],
                concerns=feedback_data['concerns'],
                recommendations=feedback_data['recommendations'],
                interview_date=datetime.fromisoformat(feedback_data['interview_date']) if feedback_data['interview_date'] else None,
                created_at=datetime.fromisoformat(feedback_data['created_at']) if feedback_data['created_at'] else None
            )
            interview_feedbacks.append(feedback)

        return CandidateInterviewSummary(
            resume_id=data['resume_id'],
            total_interviews=data['total_interviews'],
            average_rating=data['average_rating'],
            rating_distribution=rating_distribution,
            overall_recommendation=InterviewRating[data['overall_recommendation']],
            confidence=data['confidence'],
            interview_feedbacks=interview_feedbacks,
            score_multiplier=data['score_multiplier'],
            last_updated=datetime.fromisoformat(data['last_updated'])
        )

    def get_service_stats(self) -> Dict[str, Any]:
        """Get interview rating service statistics"""
        return {
            'feature_enabled': is_feature_enabled('interview_ratings'),
            'config': self.config,
            'rating_scale': {rating.name: rating.value for rating in InterviewRating},
            'rating_multipliers': {rating.name: rating.get_multiplier() for rating in InterviewRating}
        }

# Global interview rating service instance
_interview_service: Optional[InterviewRatingService] = None

def get_interview_service() -> InterviewRatingService:
    """Get global interview rating service instance"""
    global _interview_service
    if _interview_service is None:
        _interview_service = InterviewRatingService()
    return _interview_service

def apply_interview_multiplier(base_score: float, resume_id: str) -> Tuple[float, float]:
    """Apply interview rating multiplier to a match score"""
    if not is_feature_enabled('interview_ratings'):
        return base_score, 1.0

    service = get_interview_service()
    multiplier = service.get_interview_multiplier(resume_id)
    adjusted_score = base_score * multiplier

    # Ensure score stays within bounds
    adjusted_score = max(0.0, min(1.0, adjusted_score))

    return adjusted_score, multiplier