"""
LLM Integration API endpoints for enhanced justifications and suggestions

This module provides REST API endpoints for LLM-powered features including:
- Match justifications with detailed explanations
- Resume improvement suggestions
- Skills gap analysis
- Career recommendations
- Job description enhancement
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, validator
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
import asyncio

from src.core.llm_service import get_llm_service, LLMUseCase, LLMResponse
from src.core.enhanced_config import is_feature_enabled
from src.data.data_manager import DataManager
from src.data.models import ResumeModel, JobModel
from src.utils.logger import get_logger

logger = get_logger(__name__, "llm_api")

router = APIRouter(prefix="/api/v1/llm", tags=["LLM Integration"])

class LLMRequest(BaseModel):
    """Base LLM request model"""
    prompt: str = Field(..., min_length=10, max_length=5000, description="The prompt/question for the LLM")
    max_tokens: Optional[int] = Field(None, ge=50, le=2000, description="Maximum tokens to generate")
    temperature: Optional[float] = Field(None, ge=0.0, le=1.0, description="Response creativity (0=focused, 1=creative)")
    use_cache: bool = Field(True, description="Whether to use cached responses")

class MatchJustificationRequest(BaseModel):
    """Request model for match justification"""
    resume_id: str = Field(..., description="ID of the resume")
    job_id: str = Field(..., description="ID of the job")
    similarity_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Computed similarity score")
    include_improvement_suggestions: bool = Field(False, description="Include suggestions for improvement")

class ResumeImprovementRequest(BaseModel):
    """Request model for resume improvement suggestions"""
    resume_id: str = Field(..., description="ID of the resume to analyze")
    target_job_id: Optional[str] = Field(None, description="Optional target job for tailored suggestions")
    focus_areas: List[str] = Field(default_factory=list, description="Specific areas to focus on")

class SkillsGapRequest(BaseModel):
    """Request model for skills gap analysis"""
    resume_id: str = Field(..., description="ID of the resume")
    job_id: str = Field(..., description="ID of the target job")
    include_learning_path: bool = Field(True, description="Include learning recommendations")

class CareerSuggestionsRequest(BaseModel):
    """Request model for career suggestions"""
    resume_id: str = Field(..., description="ID of the resume")
    career_stage: Optional[str] = Field(None, description="Current career stage (entry, mid, senior, executive)")
    industry_preference: Optional[str] = Field(None, description="Preferred industry focus")

class JobEnhancementRequest(BaseModel):
    """Request model for job description enhancement"""
    job_id: str = Field(..., description="ID of the job to enhance")
    focus_improvements: List[str] = Field(default_factory=list, description="Areas to improve (clarity, inclusivity, benefits)")

class LLMResponseModel(BaseModel):
    """Response model for LLM requests"""
    success: bool
    content: str
    provider: str
    model: str
    tokens_used: int
    cost_estimate: float
    processing_time_ms: float
    cached: bool
    timestamp: datetime
    error: Optional[str] = None

class UsageStatsResponse(BaseModel):
    """Response model for LLM usage statistics"""
    feature_enabled: bool
    tokens_today: int
    requests_today: int
    requests_this_hour: int
    total_cost_today: float
    available_providers: List[str]
    cost_limits: Dict[str, Any]

@router.get("/stats", response_model=UsageStatsResponse)
async def get_llm_stats():
    """Get LLM service statistics and usage information"""
    try:
        llm_service = get_llm_service()
        stats = llm_service.get_usage_stats()

        return UsageStatsResponse(
            feature_enabled=stats['feature_enabled'],
            tokens_today=stats['tokens_today'],
            requests_today=stats['requests_today'],
            requests_this_hour=stats['requests_this_hour'],
            total_cost_today=stats['total_cost_today'],
            available_providers=stats['available_providers'],
            cost_limits=stats['cost_limits']
        )
    except Exception as e:
        logger.error(f"Failed to get LLM stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get LLM statistics: {str(e)}")

@router.get("/interface", response_class=HTMLResponse)
async def get_llm_interface():
    """Serve web interface for LLM features"""
    return HTMLResponse(content=LLM_INTERFACE_HTML)

@router.post("/justify-match", response_model=LLMResponseModel)
async def justify_match(request: MatchJustificationRequest):
    """
    Generate detailed justification for a resume-job match

    - **resume_id**: ID of the candidate's resume
    - **job_id**: ID of the job posting
    - **similarity_score**: Computed similarity score (optional)
    - **include_improvement_suggestions**: Include improvement suggestions
    """
    if not is_feature_enabled('llm_integration'):
        raise HTTPException(
            status_code=503,
            detail="LLM integration feature is currently disabled"
        )

    try:
        data_manager = DataManager()

        # Get resume and job data
        resume = data_manager.get_resume(request.resume_id)
        job = data_manager.get_job(request.job_id)

        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        # Prepare context
        context = {
            'resume': {
                'name': resume.full_name,
                'title': resume.title,
                'experience_years': resume.total_years_experience,
                'skills': resume.skills,
                'education': resume.education,
                'summary': resume.summary
            },
            'job': {
                'title': job.title,
                'company': job.company,
                'required_skills': job.required_skills,
                'experience_level': job.experience_level,
                'min_years_experience': job.min_years_experience,
                'description': job.description[:500]  # Truncate for context
            },
            'similarity_score': request.similarity_score,
            'include_improvements': request.include_improvement_suggestions
        }

        # Generate prompt
        prompt = f"""
        Analyze the match between this candidate and job opportunity:

        Candidate: {resume.full_name}
        Position: {job.title} at {job.company}

        Please provide a comprehensive justification explaining:
        1. Why this candidate is a good fit
        2. How their skills align with requirements
        3. Relevant experience that qualifies them
        4. Overall assessment and recommendation

        {f"The computed similarity score is {request.similarity_score:.1%}" if request.similarity_score else ""}
        {f"Also include specific improvement suggestions for the candidate." if request.include_improvement_suggestions else ""}
        """

        llm_service = get_llm_service()
        response = await llm_service.generate_response(
            prompt=prompt,
            use_case=LLMUseCase.MATCH_JUSTIFICATION,
            context=context,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )

        if not response:
            raise HTTPException(status_code=503, detail="LLM service unavailable or request blocked by cost controls")

        return LLMResponseModel(
            success=True,
            content=response.content,
            provider=response.provider.value,
            model=response.model,
            tokens_used=response.tokens_used,
            cost_estimate=response.cost_estimate,
            processing_time_ms=response.processing_time_ms,
            cached=response.cached,
            timestamp=response.timestamp
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate match justification: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate justification: {str(e)}")

@router.post("/improve-resume", response_model=LLMResponseModel)
async def improve_resume(request: ResumeImprovementRequest):
    """
    Generate resume improvement suggestions

    - **resume_id**: ID of the resume to analyze
    - **target_job_id**: Optional target job for tailored suggestions
    - **focus_areas**: Specific areas to focus on
    """
    if not is_feature_enabled('llm_integration'):
        raise HTTPException(
            status_code=503,
            detail="LLM integration feature is currently disabled"
        )

    try:
        data_manager = DataManager()

        # Get resume data
        resume = data_manager.get_resume(request.resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        # Get target job if specified
        target_job = None
        if request.target_job_id:
            target_job = data_manager.get_job(request.target_job_id)

        # Prepare context
        context = {
            'resume': {
                'name': resume.full_name,
                'title': resume.title,
                'experience_years': resume.total_years_experience,
                'skills': resume.skills,
                'certifications': resume.certifications,
                'education': resume.education,
                'summary': resume.summary,
                'extracted_data': resume.extracted_data
            },
            'target_job': {
                'title': target_job.title,
                'required_skills': target_job.required_skills,
                'experience_level': target_job.experience_level,
                'description': target_job.description[:500]
            } if target_job else None,
            'focus_areas': request.focus_areas
        }

        # Generate prompt
        prompt = f"""
        Analyze this resume and provide specific improvement suggestions:

        Candidate: {resume.full_name}
        Current Title: {resume.title or 'Not specified'}
        Experience: {resume.total_years_experience or 'Not specified'} years

        {f"Target Position: {target_job.title} at {target_job.company}" if target_job else "General improvement suggestions"}

        Focus on:
        {', '.join(request.focus_areas) if request.focus_areas else 'All aspects of the resume'}

        Provide actionable recommendations for:
        1. Content improvements and missing elements
        2. Skills section optimization
        3. Experience presentation
        4. Professional summary enhancement
        5. Formatting and structure suggestions
        """

        llm_service = get_llm_service()
        response = await llm_service.generate_response(
            prompt=prompt,
            use_case=LLMUseCase.RESUME_IMPROVEMENT,
            context=context,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )

        if not response:
            raise HTTPException(status_code=503, detail="LLM service unavailable or request blocked by cost controls")

        return LLMResponseModel(
            success=True,
            content=response.content,
            provider=response.provider.value,
            model=response.model,
            tokens_used=response.tokens_used,
            cost_estimate=response.cost_estimate,
            processing_time_ms=response.processing_time_ms,
            cached=response.cached,
            timestamp=response.timestamp
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate resume improvements: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate improvements: {str(e)}")

@router.post("/analyze-skills-gap", response_model=LLMResponseModel)
async def analyze_skills_gap(request: SkillsGapRequest):
    """
    Analyze skills gap between candidate and job requirements

    - **resume_id**: ID of the candidate's resume
    - **job_id**: ID of the target job
    - **include_learning_path**: Include learning recommendations
    """
    if not is_feature_enabled('llm_integration'):
        raise HTTPException(
            status_code=503,
            detail="LLM integration feature is currently disabled"
        )

    try:
        data_manager = DataManager()

        # Get resume and job data
        resume = data_manager.get_resume(request.resume_id)
        job = data_manager.get_job(request.job_id)

        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        # Prepare context
        context = {
            'candidate_skills': resume.skills,
            'required_skills': job.required_skills,
            'preferred_skills': job.preferred_skills,
            'candidate_experience': resume.total_years_experience,
            'required_experience': job.min_years_experience,
            'candidate_title': resume.title,
            'target_role': job.title,
            'include_learning_path': request.include_learning_path
        }

        # Generate prompt
        prompt = f"""
        Perform a comprehensive skills gap analysis:

        Candidate: {resume.full_name}
        Current Skills: {', '.join(resume.skills) if resume.skills else 'Not specified'}
        Experience: {resume.total_years_experience or 'Not specified'} years

        Target Role: {job.title} at {job.company}
        Required Skills: {', '.join(job.required_skills) if job.required_skills else 'Not specified'}
        Preferred Skills: {', '.join(job.preferred_skills) if job.preferred_skills else 'None listed'}

        Provide:
        1. Skills the candidate already possesses that match requirements
        2. Critical skills gaps that need to be addressed
        3. Priority order for skill development
        4. {'Specific learning paths and resources' if request.include_learning_path else 'General development recommendations'}
        5. Timeline for skill acquisition
        """

        llm_service = get_llm_service()
        response = await llm_service.generate_response(
            prompt=prompt,
            use_case=LLMUseCase.SKILLS_GAP_ANALYSIS,
            context=context,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )

        if not response:
            raise HTTPException(status_code=503, detail="LLM service unavailable or request blocked by cost controls")

        return LLMResponseModel(
            success=True,
            content=response.content,
            provider=response.provider.value,
            model=response.model,
            tokens_used=response.tokens_used,
            cost_estimate=response.cost_estimate,
            processing_time_ms=response.processing_time_ms,
            cached=response.cached,
            timestamp=response.timestamp
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to analyze skills gap: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to analyze skills: {str(e)}")

@router.post("/career-suggestions", response_model=LLMResponseModel)
async def get_career_suggestions(request: CareerSuggestionsRequest):
    """
    Generate career advancement suggestions

    - **resume_id**: ID of the candidate's resume
    - **career_stage**: Current career stage
    - **industry_preference**: Preferred industry focus
    """
    if not is_feature_enabled('llm_integration'):
        raise HTTPException(
            status_code=503,
            detail="LLM integration feature is currently disabled"
        )

    try:
        data_manager = DataManager()

        # Get resume data
        resume = data_manager.get_resume(request.resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        # Prepare context
        context = {
            'candidate_profile': {
                'name': resume.full_name,
                'current_title': resume.title,
                'skills': resume.skills,
                'experience_years': resume.total_years_experience,
                'education': resume.education,
                'certifications': resume.certifications
            },
            'career_stage': request.career_stage,
            'industry_preference': request.industry_preference
        }

        # Generate prompt
        prompt = f"""
        Provide career advancement suggestions for this professional:

        Candidate: {resume.full_name}
        Current Role: {resume.title or 'Not specified'}
        Experience: {resume.total_years_experience or 'Not specified'} years
        Key Skills: {', '.join(resume.skills[:10]) if resume.skills else 'Not specified'}

        Career Stage: {request.career_stage or 'Not specified'}
        Industry Preference: {request.industry_preference or 'Open to opportunities'}

        Provide recommendations for:
        1. Immediate career opportunities (next 6-12 months)
        2. Medium-term career paths (2-3 years)
        3. Long-term growth trajectory (5+ years)
        4. Skills to develop for advancement
        5. Industry trends and emerging opportunities
        6. Networking and professional development advice
        """

        llm_service = get_llm_service()
        response = await llm_service.generate_response(
            prompt=prompt,
            use_case=LLMUseCase.CAREER_SUGGESTIONS,
            context=context,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )

        if not response:
            raise HTTPException(status_code=503, detail="LLM service unavailable or request blocked by cost controls")

        return LLMResponseModel(
            success=True,
            content=response.content,
            provider=response.provider.value,
            model=response.model,
            tokens_used=response.tokens_used,
            cost_estimate=response.cost_estimate,
            processing_time_ms=response.processing_time_ms,
            cached=response.cached,
            timestamp=response.timestamp
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate career suggestions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate suggestions: {str(e)}")

@router.post("/enhance-job", response_model=LLMResponseModel)
async def enhance_job_description(request: JobEnhancementRequest):
    """
    Enhance job description for better clarity and appeal

    - **job_id**: ID of the job to enhance
    - **focus_improvements**: Areas to improve
    """
    if not is_feature_enabled('llm_integration'):
        raise HTTPException(
            status_code=503,
            detail="LLM integration feature is currently disabled"
        )

    try:
        data_manager = DataManager()

        # Get job data
        job = data_manager.get_job(request.job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        # Prepare context
        context = {
            'job_details': {
                'title': job.title,
                'company': job.company,
                'description': job.description,
                'required_skills': job.required_skills,
                'preferred_skills': job.preferred_skills,
                'experience_level': job.experience_level,
                'employment_type': job.employment_type,
                'location': job.location
            },
            'focus_improvements': request.focus_improvements
        }

        # Generate prompt
        prompt = f"""
        Enhance this job description to make it more effective and appealing:

        Position: {job.title}
        Company: {job.company}
        Location: {job.location or 'Not specified'}

        Current Description:
        {job.description}

        Required Skills: {', '.join(job.required_skills) if job.required_skills else 'Not specified'}

        Focus improvements on: {', '.join(request.focus_improvements) if request.focus_improvements else 'Overall enhancement'}

        Please enhance:
        1. Job title and role clarity
        2. Responsibilities and requirements organization
        3. Company and role benefits highlighting
        4. Inclusive and engaging language
        5. Skills and qualifications clarity
        6. Call-to-action effectiveness
        """

        llm_service = get_llm_service()
        response = await llm_service.generate_response(
            prompt=prompt,
            use_case=LLMUseCase.JOB_DESCRIPTION_ENHANCEMENT,
            context=context,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )

        if not response:
            raise HTTPException(status_code=503, detail="LLM service unavailable or request blocked by cost controls")

        return LLMResponseModel(
            success=True,
            content=response.content,
            provider=response.provider.value,
            model=response.model,
            tokens_used=response.tokens_used,
            cost_estimate=response.cost_estimate,
            processing_time_ms=response.processing_time_ms,
            cached=response.cached,
            timestamp=response.timestamp
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to enhance job description: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to enhance job: {str(e)}")

# HTML template for LLM interface
LLM_INTERFACE_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LLM Integration - AI-Powered Insights</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1000px;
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

        .tabs {
            display: flex;
            border-bottom: 2px solid #e5e7eb;
            background: #f9fafb;
        }

        .tab {
            flex: 1;
            padding: 15px;
            text-align: center;
            cursor: pointer;
            border-bottom: 3px solid transparent;
            transition: all 0.3s;
        }

        .tab.active {
            border-bottom-color: #4f46e5;
            background: white;
            color: #4f46e5;
        }

        .tab-content {
            display: none;
            padding: 30px;
        }

        .tab-content.active { display: block; }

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

        .response-area {
            margin-top: 30px;
            padding: 20px;
            background: #f9fafb;
            border-radius: 8px;
            border: 1px solid #e5e7eb;
            min-height: 200px;
            white-space: pre-wrap;
            display: none;
        }

        .response-area.show { display: block; }

        .message { padding: 15px; border-radius: 8px; margin: 20px 0; }
        .success { background: #d1fae5; color: #065f46; }
        .error { background: #fee2e2; color: #991b1b; }

        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }

        .stat-card {
            background: #f3f4f6;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }

        .stat-value {
            font-size: 1.5rem;
            font-weight: bold;
            color: #4f46e5;
        }

        .stat-label {
            font-size: 0.9rem;
            color: #6b7280;
            margin-top: 5px;
        }

        @media (max-width: 768px) {
            .form-grid { grid-template-columns: 1fr; }
            .tabs { flex-direction: column; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 AI-Powered Career Insights</h1>
            <p>Get intelligent recommendations and detailed analysis powered by advanced language models</p>
        </div>

        <div class="tabs">
            <div class="tab active" onclick="switchTab('match-justification')">Match Justification</div>
            <div class="tab" onclick="switchTab('resume-improvement')">Resume Improvement</div>
            <div class="tab" onclick="switchTab('skills-gap')">Skills Gap Analysis</div>
            <div class="tab" onclick="switchTab('career-suggestions')">Career Suggestions</div>
            <div class="tab" onclick="switchTab('stats')">Usage Stats</div>
        </div>

        <!-- Match Justification Tab -->
        <div id="match-justification" class="tab-content active">
            <h2>Match Justification</h2>
            <p>Get detailed AI-powered explanation of why a resume matches a job opportunity.</p>

            <form id="justificationForm">
                <div class="form-grid">
                    <div class="form-group">
                        <label for="matchResumeId">Resume ID</label>
                        <input type="text" id="matchResumeId" required placeholder="Enter resume ID">
                    </div>
                    <div class="form-group">
                        <label for="matchJobId">Job ID</label>
                        <input type="text" id="matchJobId" required placeholder="Enter job ID">
                    </div>
                    <div class="form-group">
                        <label for="similarityScore">Similarity Score (optional)</label>
                        <input type="number" id="similarityScore" step="0.01" min="0" max="1" placeholder="0.85">
                    </div>
                    <div class="form-group">
                        <label>
                            <input type="checkbox" id="includeImprovements"> Include improvement suggestions
                        </label>
                    </div>
                </div>
                <button type="submit" class="submit-btn">Generate Justification</button>
            </form>

            <div id="justificationResponse" class="response-area"></div>
        </div>

        <!-- Resume Improvement Tab -->
        <div id="resume-improvement" class="tab-content">
            <h2>Resume Improvement</h2>
            <p>Get AI-powered suggestions to enhance your resume and increase match potential.</p>

            <form id="improvementForm">
                <div class="form-grid">
                    <div class="form-group">
                        <label for="improveResumeId">Resume ID</label>
                        <input type="text" id="improveResumeId" required placeholder="Enter resume ID">
                    </div>
                    <div class="form-group">
                        <label for="targetJobId">Target Job ID (optional)</label>
                        <input type="text" id="targetJobId" placeholder="Enter target job ID">
                    </div>
                </div>
                <button type="submit" class="submit-btn">Get Improvement Suggestions</button>
            </form>

            <div id="improvementResponse" class="response-area"></div>
        </div>

        <!-- Skills Gap Analysis Tab -->
        <div id="skills-gap" class="tab-content">
            <h2>Skills Gap Analysis</h2>
            <p>Identify skill gaps between your profile and target positions with learning recommendations.</p>

            <form id="skillsGapForm">
                <div class="form-grid">
                    <div class="form-group">
                        <label for="skillsResumeId">Resume ID</label>
                        <input type="text" id="skillsResumeId" required placeholder="Enter resume ID">
                    </div>
                    <div class="form-group">
                        <label for="skillsJobId">Target Job ID</label>
                        <input type="text" id="skillsJobId" required placeholder="Enter job ID">
                    </div>
                    <div class="form-group full-width">
                        <label>
                            <input type="checkbox" id="includeLearningPath" checked> Include learning path recommendations
                        </label>
                    </div>
                </div>
                <button type="submit" class="submit-btn">Analyze Skills Gap</button>
            </form>

            <div id="skillsGapResponse" class="response-area"></div>
        </div>

        <!-- Career Suggestions Tab -->
        <div id="career-suggestions" class="tab-content">
            <h2>Career Suggestions</h2>
            <p>Get personalized career advancement recommendations and growth opportunities.</p>

            <form id="careerForm">
                <div class="form-grid">
                    <div class="form-group">
                        <label for="careerResumeId">Resume ID</label>
                        <input type="text" id="careerResumeId" required placeholder="Enter resume ID">
                    </div>
                    <div class="form-group">
                        <label for="careerStage">Career Stage</label>
                        <select id="careerStage">
                            <option value="">Select career stage</option>
                            <option value="entry">Entry Level</option>
                            <option value="mid">Mid Level</option>
                            <option value="senior">Senior Level</option>
                            <option value="executive">Executive Level</option>
                        </select>
                    </div>
                    <div class="form-group full-width">
                        <label for="industryPreference">Industry Preference (optional)</label>
                        <input type="text" id="industryPreference" placeholder="e.g., Technology, Healthcare, Finance">
                    </div>
                </div>
                <button type="submit" class="submit-btn">Get Career Suggestions</button>
            </form>

            <div id="careerResponse" class="response-area"></div>
        </div>

        <!-- Stats Tab -->
        <div id="stats" class="tab-content">
            <h2>Usage Statistics</h2>
            <p>Monitor LLM usage and cost controls.</p>

            <button onclick="loadStats()" class="submit-btn" style="width: auto; margin: 20px 0;">Refresh Stats</button>

            <div id="statsContainer">
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-value" id="tokensToday">-</div>
                        <div class="stat-label">Tokens Today</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="requestsToday">-</div>
                        <div class="stat-label">Requests Today</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="costToday">-</div>
                        <div class="stat-label">Cost Today</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="providers">-</div>
                        <div class="stat-label">Available Providers</div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        function switchTab(tabId) {
            // Hide all tab contents
            document.querySelectorAll('.tab-content').forEach(content => {
                content.classList.remove('active');
            });

            // Remove active class from all tabs
            document.querySelectorAll('.tab').forEach(tab => {
                tab.classList.remove('active');
            });

            // Show selected tab content
            document.getElementById(tabId).classList.add('active');

            // Add active class to clicked tab
            event.target.classList.add('active');
        }

        async function submitForm(endpoint, formData, responseElementId) {
            const responseElement = document.getElementById(responseElementId);
            responseElement.innerHTML = 'Processing...';
            responseElement.classList.add('show');

            try {
                const response = await fetch(endpoint, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(formData)
                });

                const result = await response.json();

                if (response.ok && result.success) {
                    responseElement.innerHTML = result.content;
                } else {
                    throw new Error(result.detail || result.error || 'Request failed');
                }

            } catch (error) {
                responseElement.innerHTML = `Error: ${error.message}`;
            }
        }

        async function loadStats() {
            try {
                const response = await fetch('/api/v1/llm/stats');
                const stats = await response.json();

                document.getElementById('tokensToday').textContent = stats.tokens_today;
                document.getElementById('requestsToday').textContent = stats.requests_today;
                document.getElementById('costToday').textContent = '$' + stats.total_cost_today.toFixed(4);
                document.getElementById('providers').textContent = stats.available_providers.join(', ') || 'None';

            } catch (error) {
                console.error('Failed to load stats:', error);
            }
        }

        // Form handlers
        document.getElementById('justificationForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            const formData = {
                resume_id: document.getElementById('matchResumeId').value,
                job_id: document.getElementById('matchJobId').value,
                similarity_score: parseFloat(document.getElementById('similarityScore').value) || null,
                include_improvement_suggestions: document.getElementById('includeImprovements').checked
            };
            await submitForm('/api/v1/llm/justify-match', formData, 'justificationResponse');
        });

        document.getElementById('improvementForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            const formData = {
                resume_id: document.getElementById('improveResumeId').value,
                target_job_id: document.getElementById('targetJobId').value || null
            };
            await submitForm('/api/v1/llm/improve-resume', formData, 'improvementResponse');
        });

        document.getElementById('skillsGapForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            const formData = {
                resume_id: document.getElementById('skillsResumeId').value,
                job_id: document.getElementById('skillsJobId').value,
                include_learning_path: document.getElementById('includeLearningPath').checked
            };
            await submitForm('/api/v1/llm/analyze-skills-gap', formData, 'skillsGapResponse');
        });

        document.getElementById('careerForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            const formData = {
                resume_id: document.getElementById('careerResumeId').value,
                career_stage: document.getElementById('careerStage').value || null,
                industry_preference: document.getElementById('industryPreference').value || null
            };
            await submitForm('/api/v1/llm/career-suggestions', formData, 'careerResponse');
        });

        // Load stats on page load
        document.addEventListener('DOMContentLoaded', loadStats);
    </script>
</body>
</html>
'''