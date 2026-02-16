"""
Interview Rating API endpoints for managing candidate feedback and ratings
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, validator
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid

from src.core.interview_rating import (
    get_interview_service, InterviewRating, InterviewFeedback,
    CandidateInterviewSummary, apply_interview_multiplier
)
from src.core.enhanced_config import is_feature_enabled
from src.data.data_manager import DataManager
from src.utils.logger import get_logger

logger = get_logger(__name__, "interview_api")

router = APIRouter(prefix="/api/v1/interviews", tags=["Interview Ratings"])

class InterviewFeedbackRequest(BaseModel):
    """Request model for adding interview feedback"""
    resume_id: str = Field(..., description="ID of the candidate's resume")
    interviewer_name: str = Field(..., description="Name of the interviewer")
    rating: str = Field(..., description="Interview rating: strong_hire, hire, lean_hire, lean_no_hire, no_hire")
    interview_type: str = Field(default="general", description="Type of interview: technical, behavioral, system_design, etc.")
    feedback_text: Optional[str] = Field(None, description="Detailed feedback text")
    strengths: List[str] = Field(default_factory=list, description="Candidate strengths identified")
    concerns: List[str] = Field(default_factory=list, description="Areas of concern")
    recommendations: Optional[str] = Field(None, description="Specific recommendations")
    interviewer_id: Optional[str] = Field(None, description="Unique interviewer ID")
    interview_date: Optional[datetime] = Field(None, description="Interview date (defaults to now)")

    @validator('rating')
    def validate_rating(cls, v):
        valid_ratings = ['strong_hire', 'hire', 'lean_hire', 'lean_no_hire', 'no_hire']
        if v.lower() not in valid_ratings:
            raise ValueError(f'Rating must be one of: {", ".join(valid_ratings)}')
        return v.lower()

class InterviewFeedbackResponse(BaseModel):
    """Response model for interview feedback"""
    success: bool
    feedback_id: str
    resume_id: str
    rating: str
    score_multiplier: float
    message: str

class CandidateInterviewSummaryResponse(BaseModel):
    """Response model for candidate interview summary"""
    resume_id: str
    total_interviews: int
    average_rating: float
    overall_recommendation: str
    confidence: float
    score_multiplier: float
    rating_distribution: Dict[str, int]
    insights: List[str]
    recommendations: List[str]
    last_updated: datetime

class InterviewStatsResponse(BaseModel):
    """Response model for interview system statistics"""
    feature_enabled: bool
    rating_scale: Dict[str, int]
    rating_multipliers: Dict[str, float]
    total_candidates_with_interviews: int

class AdjustedMatchScoreRequest(BaseModel):
    """Request model for getting interview-adjusted match scores"""
    resume_id: str
    base_match_score: float = Field(..., ge=0.0, le=1.0)

@router.get("/stats", response_model=InterviewStatsResponse)
async def get_interview_stats():
    """Get interview rating system statistics and configuration"""
    try:
        service = get_interview_service()
        stats = service.get_service_stats()

        return InterviewStatsResponse(
            feature_enabled=stats['feature_enabled'],
            rating_scale=stats['rating_scale'],
            rating_multipliers=stats['rating_multipliers'],
            total_candidates_with_interviews=0  # Would be calculated from database in production
        )
    except Exception as e:
        logger.error(f"Failed to get interview stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get interview statistics: {str(e)}")

@router.get("/interface", response_class=HTMLResponse)
async def get_interview_interface():
    """
    Serve web interface for interview feedback
    """
    return HTMLResponse(content=INTERVIEW_INTERFACE_HTML)

@router.post("/feedback", response_model=InterviewFeedbackResponse)
async def add_interview_feedback(request: InterviewFeedbackRequest):
    """
    Add interview feedback for a candidate

    - **resume_id**: ID of the candidate's resume
    - **interviewer_name**: Name of the interviewer
    - **rating**: Interview rating (strong_hire, hire, lean_hire, lean_no_hire, no_hire)
    - **interview_type**: Type of interview (technical, behavioral, etc.)
    - **feedback_text**: Detailed feedback
    - **strengths**: List of candidate strengths
    - **concerns**: List of areas of concern
    - **recommendations**: Specific recommendations
    """
    if not is_feature_enabled('interview_ratings'):
        raise HTTPException(
            status_code=503,
            detail="Interview ratings feature is currently disabled"
        )

    try:
        # Validate that the resume exists
        data_manager = DataManager()
        resume = data_manager.get_resume(request.resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        # Generate feedback ID and interviewer ID if not provided
        feedback_id = f"feedback_{uuid.uuid4().hex[:12]}"
        interviewer_id = request.interviewer_id or f"interviewer_{uuid.uuid4().hex[:8]}"

        # Convert rating string to enum
        rating_enum = InterviewRating.from_string(request.rating)

        # Create feedback object
        feedback = InterviewFeedback(
            feedback_id=feedback_id,
            resume_id=request.resume_id,
            interviewer_id=interviewer_id,
            interviewer_name=request.interviewer_name,
            rating=rating_enum,
            interview_type=request.interview_type,
            feedback_text=request.feedback_text,
            strengths=request.strengths,
            concerns=request.concerns,
            recommendations=request.recommendations,
            interview_date=request.interview_date or datetime.now()
        )

        # Add feedback to service
        service = get_interview_service()
        success = service.add_interview_feedback(feedback)

        if not success:
            raise HTTPException(status_code=500, detail="Failed to save interview feedback")

        # Get updated multiplier
        multiplier = service.get_interview_multiplier(request.resume_id)

        return InterviewFeedbackResponse(
            success=True,
            feedback_id=feedback_id,
            resume_id=request.resume_id,
            rating=rating_enum.name.lower(),
            score_multiplier=multiplier,
            message="Interview feedback added successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to add interview feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to add feedback: {str(e)}")

@router.get("/candidates/{resume_id}/summary", response_model=CandidateInterviewSummaryResponse)
async def get_candidate_interview_summary(resume_id: str):
    """
    Get interview summary for a specific candidate

    - **resume_id**: ID of the candidate's resume
    """
    if not is_feature_enabled('interview_ratings'):
        raise HTTPException(
            status_code=503,
            detail="Interview ratings feature is currently disabled"
        )

    try:
        # Validate that the resume exists
        data_manager = DataManager()
        resume = data_manager.get_resume(resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        service = get_interview_service()
        summary = service.get_candidate_interview_summary(resume_id)

        if not summary:
            # Return empty summary for candidates with no interviews
            return CandidateInterviewSummaryResponse(
                resume_id=resume_id,
                total_interviews=0,
                average_rating=0.0,
                overall_recommendation="lean_hire",
                confidence=0.0,
                score_multiplier=1.0,
                rating_distribution={rating.name.lower(): 0 for rating in InterviewRating},
                insights=[],
                recommendations=["No interviews conducted yet"],
                last_updated=datetime.now()
            )

        # Generate insights
        insights_data = service.generate_interview_insights(resume_id)

        return CandidateInterviewSummaryResponse(
            resume_id=summary.resume_id,
            total_interviews=summary.total_interviews,
            average_rating=summary.average_rating,
            overall_recommendation=summary.overall_recommendation.name.lower(),
            confidence=summary.confidence,
            score_multiplier=summary.score_multiplier,
            rating_distribution={rating.name.lower(): count for rating, count in summary.rating_distribution.items()},
            insights=insights_data.get('insights', []),
            recommendations=insights_data.get('recommendations', []),
            last_updated=summary.last_updated
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get interview summary for {resume_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get summary: {str(e)}")

@router.post("/adjust-score")
async def get_interview_adjusted_score(request: AdjustedMatchScoreRequest):
    """
    Get match score adjusted by interview ratings

    - **resume_id**: ID of the candidate's resume
    - **base_match_score**: Base similarity score before interview adjustment (0.0-1.0)
    """
    if not is_feature_enabled('interview_ratings'):
        raise HTTPException(
            status_code=503,
            detail="Interview ratings feature is currently disabled"
        )

    try:
        # Apply interview multiplier
        adjusted_score, multiplier = apply_interview_multiplier(
            request.base_match_score,
            request.resume_id
        )

        return {
            'resume_id': request.resume_id,
            'base_score': request.base_match_score,
            'adjusted_score': adjusted_score,
            'interview_multiplier': multiplier,
            'adjustment': adjusted_score - request.base_match_score,
            'has_interview_data': multiplier != 1.0
        }

    except Exception as e:
        logger.error(f"Failed to adjust score for {request.resume_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to adjust score: {str(e)}")

@router.put("/feedback/{feedback_id}")
async def update_interview_feedback(
    feedback_id: str,
    resume_id: str,
    updates: Dict[str, Any]
):
    """
    Update existing interview feedback

    - **feedback_id**: ID of the feedback to update
    - **resume_id**: ID of the candidate's resume
    - **updates**: Dictionary of fields to update
    """
    if not is_feature_enabled('interview_ratings'):
        raise HTTPException(
            status_code=503,
            detail="Interview ratings feature is currently disabled"
        )

    try:
        service = get_interview_service()
        success = service.update_interview_feedback(feedback_id, resume_id, updates)

        if not success:
            raise HTTPException(status_code=404, detail="Interview feedback not found")

        return {
            'success': True,
            'feedback_id': feedback_id,
            'resume_id': resume_id,
            'message': 'Interview feedback updated successfully'
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update interview feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update feedback: {str(e)}")

@router.get("/interviewers/{interviewer_id}/stats")
async def get_interviewer_statistics(
    interviewer_id: str,
    days: int = Query(90, ge=7, le=365, description="Number of days to analyze")
):
    """
    Get statistics for a specific interviewer

    - **interviewer_id**: ID of the interviewer
    - **days**: Number of days to analyze (7-365)
    """
    if not is_feature_enabled('interview_ratings'):
        raise HTTPException(
            status_code=503,
            detail="Interview ratings feature is currently disabled"
        )

    try:
        service = get_interview_service()
        stats = service.get_interviewer_statistics(interviewer_id, days)

        return {
            'interviewer_id': interviewer_id,
            'statistics': stats,
            'analysis_period_days': days,
            'generated_at': datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"Failed to get interviewer statistics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")

@router.get("/ratings/scale")
async def get_rating_scale():
    """Get the interview rating scale with descriptions and multipliers"""
    try:
        ratings_info = []
        for rating in InterviewRating:
            ratings_info.append({
                'name': rating.name.lower(),
                'value': rating.value,
                'description': rating.get_description(),
                'score_multiplier': rating.get_multiplier()
            })

        return {
            'rating_scale': ratings_info,
            'scale_type': '5-point',
            'multiplier_range': {
                'minimum': min(r.get_multiplier() for r in InterviewRating),
                'maximum': max(r.get_multiplier() for r in InterviewRating)
            }
        }

    except Exception as e:
        logger.error(f"Failed to get rating scale: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get rating scale: {str(e)}")

# HTML template for interview feedback interface
INTERVIEW_INTERFACE_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Interview Feedback System</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 15px 35px rgba(0, 0, 0, 0.1);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }

        .header h1 { font-size: 2rem; margin-bottom: 10px; }
        .header p { opacity: 0.9; font-size: 1.1rem; }

        .form-section { padding: 40px; }

        .form-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 20px;
        }

        .form-group {
            display: flex;
            flex-direction: column;
        }

        .form-group.full-width {
            grid-column: 1 / -1;
        }

        .form-group label {
            font-weight: 600;
            margin-bottom: 5px;
            color: #374151;
        }

        .form-group input,
        .form-group select,
        .form-group textarea {
            padding: 12px;
            border: 2px solid #e5e7eb;
            border-radius: 8px;
            font-size: 14px;
        }

        .form-group input:focus,
        .form-group select:focus,
        .form-group textarea:focus {
            border-color: #4f46e5;
            outline: none;
        }

        .rating-group {
            grid-column: 1 / -1;
            margin: 20px 0;
        }

        .rating-options {
            display: flex;
            gap: 15px;
            margin-top: 10px;
            flex-wrap: wrap;
        }

        .rating-option {
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .rating-option input[type="radio"] {
            width: 18px;
            height: 18px;
        }

        .tags-input {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            align-items: center;
            padding: 8px;
            border: 2px solid #e5e7eb;
            border-radius: 8px;
            min-height: 40px;
        }

        .tag {
            background: #dbeafe;
            color: #1e40af;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 12px;
            display: flex;
            align-items: center;
            gap: 4px;
        }

        .tag-remove {
            cursor: pointer;
            font-weight: bold;
        }

        .tag-input {
            border: none;
            outline: none;
            flex: 1;
            min-width: 100px;
        }

        .submit-btn {
            background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
            color: white;
            padding: 15px 30px;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            cursor: pointer;
            width: 100%;
            margin-top: 20px;
        }

        .submit-btn:hover { transform: translateY(-2px); }
        .submit-btn:disabled { opacity: 0.6; cursor: not-allowed; }

        .message {
            padding: 15px;
            border-radius: 8px;
            margin: 20px 0;
        }

        .success { background: #d1fae5; color: #065f46; }
        .error { background: #fee2e2; color: #991b1b; }

        @media (max-width: 768px) {
            .form-grid { grid-template-columns: 1fr; }
            .rating-options { flex-direction: column; align-items: flex-start; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📝 Interview Feedback System</h1>
            <p>Record and manage candidate interview ratings</p>
        </div>

        <div class="form-section">
            <form id="feedbackForm">
                <div class="form-grid">
                    <div class="form-group">
                        <label for="resumeId">Resume ID *</label>
                        <input type="text" id="resumeId" required placeholder="Enter candidate resume ID">
                    </div>

                    <div class="form-group">
                        <label for="interviewerName">Interviewer Name *</label>
                        <input type="text" id="interviewerName" required placeholder="Your name">
                    </div>

                    <div class="form-group">
                        <label for="interviewType">Interview Type</label>
                        <select id="interviewType">
                            <option value="general">General</option>
                            <option value="technical">Technical</option>
                            <option value="behavioral">Behavioral</option>
                            <option value="system_design">System Design</option>
                            <option value="cultural_fit">Cultural Fit</option>
                            <option value="final_round">Final Round</option>
                        </select>
                    </div>
                </div>

                <div class="rating-group">
                    <label>Interview Rating *</label>
                    <div class="rating-options">
                        <div class="rating-option">
                            <input type="radio" id="strongHire" name="rating" value="strong_hire" required>
                            <label for="strongHire">🟢 Strong Hire (5)</label>
                        </div>
                        <div class="rating-option">
                            <input type="radio" id="hire" name="rating" value="hire" required>
                            <label for="hire">✅ Hire (4)</label>
                        </div>
                        <div class="rating-option">
                            <input type="radio" id="leanHire" name="rating" value="lean_hire" required>
                            <label for="leanHire">🤔 Lean Hire (3)</label>
                        </div>
                        <div class="rating-option">
                            <input type="radio" id="leanNoHire" name="rating" value="lean_no_hire" required>
                            <label for="leanNoHire">😐 Lean No Hire (2)</label>
                        </div>
                        <div class="rating-option">
                            <input type="radio" id="noHire" name="rating" value="no_hire" required>
                            <label for="noHire">❌ No Hire (1)</label>
                        </div>
                    </div>
                </div>

                <div class="form-group full-width">
                    <label for="strengths">Strengths (press Enter to add)</label>
                    <div class="tags-input" id="strengthsInput">
                        <input type="text" class="tag-input" placeholder="Enter strength and press Enter">
                    </div>
                </div>

                <div class="form-group full-width">
                    <label for="concerns">Concerns (press Enter to add)</label>
                    <div class="tags-input" id="concernsInput">
                        <input type="text" class="tag-input" placeholder="Enter concern and press Enter">
                    </div>
                </div>

                <div class="form-group full-width">
                    <label for="feedbackText">Detailed Feedback</label>
                    <textarea id="feedbackText" rows="4" placeholder="Provide detailed interview feedback..."></textarea>
                </div>

                <div class="form-group full-width">
                    <label for="recommendations">Recommendations</label>
                    <textarea id="recommendations" rows="2" placeholder="Specific recommendations for this candidate..."></textarea>
                </div>

                <button type="submit" class="submit-btn" id="submitBtn">📝 Submit Interview Feedback</button>
            </form>

            <div id="messageArea"></div>
        </div>
    </div>

    <script>
        let strengths = [];
        let concerns = [];

        // Set up tag inputs
        setupTagInput('strengthsInput', strengths);
        setupTagInput('concernsInput', concerns);

        function setupTagInput(containerId, tagArray) {
            const container = document.getElementById(containerId);
            const input = container.querySelector('.tag-input');

            input.addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    const value = input.value.trim();
                    if (value && !tagArray.includes(value)) {
                        tagArray.push(value);
                        renderTags(container, tagArray);
                        input.value = '';
                    }
                }
            });
        }

        function renderTags(container, tagArray) {
            const input = container.querySelector('.tag-input');
            container.innerHTML = '';

            tagArray.forEach((tag, index) => {
                const tagElement = document.createElement('div');
                tagElement.className = 'tag';
                tagElement.innerHTML = `
                    ${tag}
                    <span class="tag-remove" onclick="removeTag('${container.id}', ${index})">×</span>
                `;
                container.appendChild(tagElement);
            });

            container.appendChild(input);
        }

        function removeTag(containerId, index) {
            const container = document.getElementById(containerId);
            if (containerId === 'strengthsInput') {
                strengths.splice(index, 1);
                renderTags(container, strengths);
            } else if (containerId === 'concernsInput') {
                concerns.splice(index, 1);
                renderTags(container, concerns);
            }
        }

        document.getElementById('feedbackForm').addEventListener('submit', async function(e) {
            e.preventDefault();

            const formData = new FormData(e.target);
            const submitBtn = document.getElementById('submitBtn');

            const data = {
                resume_id: formData.get('resumeId') || document.getElementById('resumeId').value,
                interviewer_name: formData.get('interviewerName') || document.getElementById('interviewerName').value,
                rating: formData.get('rating'),
                interview_type: document.getElementById('interviewType').value,
                feedback_text: document.getElementById('feedbackText').value,
                strengths: strengths,
                concerns: concerns,
                recommendations: document.getElementById('recommendations').value
            };

            if (!data.resume_id || !data.interviewer_name || !data.rating) {
                showMessage('Please fill in all required fields', 'error');
                return;
            }

            submitBtn.disabled = true;
            submitBtn.textContent = '📝 Submitting...';

            try {
                const response = await fetch('/api/v1/interviews/feedback', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });

                const result = await response.json();

                if (response.ok && result.success) {
                    showMessage(
                        `Interview feedback submitted successfully! ` +
                        `Feedback ID: ${result.feedback_id} | ` +
                        `Score Multiplier: ${result.score_multiplier.toFixed(2)}`,
                        'success'
                    );
                    e.target.reset();
                    strengths.length = 0;
                    concerns.length = 0;
                    renderTags(document.getElementById('strengthsInput'), strengths);
                    renderTags(document.getElementById('concernsInput'), concerns);
                } else {
                    throw new Error(result.detail || result.message || 'Submission failed');
                }

            } catch (error) {
                showMessage(`Error: ${error.message}`, 'error');
            } finally {
                submitBtn.disabled = false;
                submitBtn.textContent = '📝 Submit Interview Feedback';
            }
        });

        function showMessage(text, type) {
            const messageArea = document.getElementById('messageArea');
            messageArea.innerHTML = `<div class="message ${type}">${text}</div>`;
            setTimeout(() => {
                messageArea.innerHTML = '';
            }, 5000);
        }
    </script>
</body>
</html>
'''