"""
Enhanced Matching API endpoints with multi-modal similarity
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional, Union
import asyncio
from datetime import datetime

from src.core.similarity_engine import (
    get_similarity_engine, calculate_multimodal_similarity,
    AggregatedSimilarityResult, SimilarityResult
)
from src.core.enhanced_config import is_feature_enabled
from src.data.data_manager import DataManager
from src.data.models import ResumeModel, JobModel
from src.utils.logger import get_logger

logger = get_logger(__name__, "matching_api")

router = APIRouter(prefix="/api/v1/matching", tags=["Advanced Matching"])

class AdvancedMatchRequest(BaseModel):
    """Request model for advanced multi-modal matching"""
    resume_id: str
    job_ids: Optional[List[str]] = None  # If None, match against all jobs
    limit: int = Field(default=10, ge=1, le=100)
    min_score: float = Field(default=0.3, ge=0.0, le=1.0)
    methods: Optional[List[str]] = None  # Override enabled methods
    explanation_detail: str = Field(default="standard", pattern="^(minimal|standard|detailed)$")

class BatchMatchRequest(BaseModel):
    """Request model for batch matching"""
    resume_ids: List[str]
    job_ids: List[str]
    min_score: float = Field(default=0.5, ge=0.0, le=1.0)
    parallel_processing: bool = True

class SimilarityMethodResult(BaseModel):
    """Individual similarity method result"""
    method: str
    score: float
    confidence: float
    processing_time_ms: float
    details: Dict[str, Any]

class AdvancedMatchResult(BaseModel):
    """Advanced match result with multi-modal scoring"""
    job_id: str
    job_title: str
    overall_score: float
    confidence: float
    method_scores: Dict[str, SimilarityMethodResult]
    explanation: str
    match_strengths: List[str]
    improvement_areas: List[str]
    metadata: Dict[str, Any]

class AdvancedMatchResponse(BaseModel):
    """Response model for advanced matching"""
    resume_id: str
    matches: List[AdvancedMatchResult]
    total_candidates: int
    processing_time_ms: float
    similarity_stats: Dict[str, Any]
    timestamp: datetime

class SimilarityEngineStats(BaseModel):
    """Statistics about the similarity engine"""
    feature_enabled: bool
    available_methods: Dict[str, bool]
    enabled_methods: Dict[str, bool]
    method_weights: Dict[str, float]
    cache_enabled: bool
    aggregation_method: str

@router.get("/stats", response_model=SimilarityEngineStats)
async def get_similarity_engine_stats():
    """Get statistics and configuration of the similarity engine"""
    try:
        engine = get_similarity_engine()
        stats = engine.get_engine_stats()

        config = stats['config']
        methods = config.get('methods', {})

        return SimilarityEngineStats(
            feature_enabled=stats['feature_enabled'],
            available_methods=stats['available_methods'],
            enabled_methods=stats['enabled_methods'],
            method_weights={method: config.get('weight', 0.25) for method, config in methods.items()},
            cache_enabled=config.get('cache_similarities', True),
            aggregation_method=config.get('aggregation_method', 'weighted_average')
        )
    except Exception as e:
        logger.error(f"Failed to get similarity engine stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get engine statistics: {str(e)}")

@router.post("/advanced", response_model=AdvancedMatchResponse)
async def advanced_matching(request: AdvancedMatchRequest):
    """
    Advanced multi-modal matching with detailed analysis

    - **resume_id**: ID of the resume to match
    - **job_ids**: Optional list of specific job IDs to match against
    - **limit**: Maximum number of matches to return
    - **min_score**: Minimum similarity score threshold
    - **methods**: Override which similarity methods to use
    - **explanation_detail**: Level of explanation detail
    """
    if not is_feature_enabled('multi_modal_similarity'):
        raise HTTPException(
            status_code=503,
            detail="Multi-modal similarity feature is currently disabled"
        )

    start_time = datetime.now()

    try:
        data_manager = DataManager()

        # Get resume data
        resume = data_manager.get_resume(request.resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        # Get jobs to match against
        if request.job_ids:
            jobs = []
            for job_id in request.job_ids:
                job = data_manager.get_job(job_id)
                if job:
                    jobs.append(job)
                else:
                    logger.warning(f"Job {job_id} not found")
        else:
            jobs = data_manager.list_jobs()

        if not jobs:
            return AdvancedMatchResponse(
                resume_id=request.resume_id,
                matches=[],
                total_candidates=0,
                processing_time_ms=0.0,
                similarity_stats={},
                timestamp=datetime.now()
            )

        # Calculate similarities
        similarity_engine = get_similarity_engine()
        match_results = []
        similarity_scores = []

        for job in jobs:
            try:
                # Convert models to dictionaries for similarity calculation
                resume_data = resume.dict() if hasattr(resume, 'dict') else resume.__dict__
                job_data = job.dict() if hasattr(job, 'dict') else job.__dict__

                # Calculate multi-modal similarity
                similarity_result = await similarity_engine.calculate_similarity(resume_data, job_data)

                # Apply interview rating multiplier if enabled
                base_score = similarity_result.overall_score
                adjusted_score = base_score
                interview_multiplier = 1.0

                if is_feature_enabled('interview_ratings'):
                    from src.core.interview_rating import apply_interview_multiplier
                    adjusted_score, interview_multiplier = apply_interview_multiplier(base_score, request.resume_id)
                    similarity_result.overall_score = adjusted_score

                # Filter by minimum score (using adjusted score)
                if adjusted_score < request.min_score:
                    continue

                similarity_scores.append(similarity_result.overall_score)

                # Create match result
                match_result = _create_match_result(
                    job, similarity_result, request.explanation_detail,
                    base_score=base_score, interview_multiplier=interview_multiplier
                )
                match_results.append(match_result)

            except Exception as e:
                logger.error(f"Failed to calculate similarity for job {job.job_id}: {str(e)}")
                continue

        # Sort by overall score
        match_results.sort(key=lambda x: x.overall_score, reverse=True)

        # Limit results
        match_results = match_results[:request.limit]

        processing_time = (datetime.now() - start_time).total_seconds() * 1000

        # Generate similarity statistics
        similarity_stats = _generate_similarity_stats(similarity_scores, len(jobs))

        response = AdvancedMatchResponse(
            resume_id=request.resume_id,
            matches=match_results,
            total_candidates=len(jobs),
            processing_time_ms=processing_time,
            similarity_stats=similarity_stats,
            timestamp=datetime.now()
        )

        logger.info(f"Advanced matching completed: {len(match_results)} matches from {len(jobs)} candidates in {processing_time:.1f}ms")

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Advanced matching failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Matching failed: {str(e)}")

@router.post("/batch", response_model=List[AdvancedMatchResponse])
async def batch_matching(request: BatchMatchRequest):
    """
    Batch processing for multiple resume-job combinations

    - **resume_ids**: List of resume IDs to process
    - **job_ids**: List of job IDs to match against
    - **min_score**: Minimum similarity score threshold
    - **parallel_processing**: Whether to process in parallel
    """
    if not is_feature_enabled('multi_modal_similarity'):
        raise HTTPException(
            status_code=503,
            detail="Multi-modal similarity feature is currently disabled"
        )

    try:
        data_manager = DataManager()

        # Validate all resumes exist
        resumes = []
        for resume_id in request.resume_ids:
            resume = data_manager.get_resume(resume_id)
            if not resume:
                raise HTTPException(status_code=404, detail=f"Resume {resume_id} not found")
            resumes.append(resume)

        # Validate all jobs exist
        jobs = []
        for job_id in request.job_ids:
            job = data_manager.get_job(job_id)
            if not job:
                raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
            jobs.append(job)

        # Process matches
        if request.parallel_processing:
            # Parallel processing
            tasks = []
            for resume in resumes:
                match_request = AdvancedMatchRequest(
                    resume_id=resume.resume_id,
                    job_ids=request.job_ids,
                    min_score=request.min_score,
                    limit=len(jobs)
                )
                tasks.append(advanced_matching(match_request))

            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Filter out exceptions
            successful_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Batch processing failed for resume {request.resume_ids[i]}: {str(result)}")
                else:
                    successful_results.append(result)

            return successful_results

        else:
            # Sequential processing
            results = []
            for resume in resumes:
                try:
                    match_request = AdvancedMatchRequest(
                        resume_id=resume.resume_id,
                        job_ids=request.job_ids,
                        min_score=request.min_score,
                        limit=len(jobs)
                    )
                    result = await advanced_matching(match_request)
                    results.append(result)
                except Exception as e:
                    logger.error(f"Batch processing failed for resume {resume.resume_id}: {str(e)}")
                    continue

            return results

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Batch matching failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Batch processing failed: {str(e)}")

@router.post("/compare/{resume_id}/{job_id}")
async def detailed_comparison(
    resume_id: str,
    job_id: str,
    include_suggestions: bool = Query(True, description="Include improvement suggestions")
):
    """
    Get detailed similarity comparison between a specific resume and job

    - **resume_id**: ID of the resume
    - **job_id**: ID of the job
    - **include_suggestions**: Whether to include improvement suggestions
    """
    if not is_feature_enabled('multi_modal_similarity'):
        raise HTTPException(
            status_code=503,
            detail="Multi-modal similarity feature is currently disabled"
        )

    try:
        data_manager = DataManager()

        # Get resume and job
        resume = data_manager.get_resume(resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        job = data_manager.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        # Calculate detailed similarity
        similarity_engine = get_similarity_engine()

        resume_data = resume.dict() if hasattr(resume, 'dict') else resume.__dict__
        job_data = job.dict() if hasattr(job, 'dict') else job.__dict__

        similarity_result = await similarity_engine.calculate_similarity(resume_data, job_data)

        # Generate detailed analysis
        analysis = _generate_detailed_analysis(
            resume_data, job_data, similarity_result, include_suggestions
        )

        return {
            "resume_id": resume_id,
            "job_id": job_id,
            "job_title": job_data.get('title', 'Unknown'),
            "overall_similarity": {
                "score": similarity_result.overall_score,
                "confidence": similarity_result.confidence,
                "explanation": similarity_result.explanation
            },
            "method_breakdown": {
                method: {
                    "score": result.score,
                    "confidence": result.confidence,
                    "processing_time_ms": result.processing_time_ms,
                    "details": result.details
                }
                for method, result in similarity_result.method_scores.items()
            },
            "detailed_analysis": analysis,
            "metadata": similarity_result.metadata
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Detailed comparison failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")

def _create_match_result(job: JobModel, similarity_result: AggregatedSimilarityResult,
                        explanation_detail: str, base_score: float = None,
                        interview_multiplier: float = 1.0) -> AdvancedMatchResult:
    """Create an AdvancedMatchResult from similarity calculation"""

    # Convert SimilarityResult objects to SimilarityMethodResult models
    method_scores = {}
    for method, result in similarity_result.method_scores.items():
        method_scores[method] = SimilarityMethodResult(
            method=result.method,
            score=result.score,
            confidence=result.confidence,
            processing_time_ms=result.processing_time_ms,
            details=result.details
        )

    # Generate match strengths and improvement areas
    match_strengths, improvement_areas = _analyze_match_quality(similarity_result)

    # Add interview adjustment information if applicable
    if interview_multiplier != 1.0:
        if interview_multiplier > 1.0:
            match_strengths.append(f"Positive interview feedback (×{interview_multiplier:.2f} score boost)")
        else:
            improvement_areas.append(f"Interview concerns identified (×{interview_multiplier:.2f} score impact)")

    # Adjust explanation based on detail level
    explanation = similarity_result.explanation
    if explanation_detail == "minimal":
        explanation = f"Overall match: {similarity_result.overall_score:.1%}"
        if interview_multiplier != 1.0:
            explanation += f" (interview-adjusted from {base_score:.1%})"
    elif explanation_detail == "detailed":
        explanation += f" | Top method: {max(similarity_result.method_scores.items(), key=lambda x: x[1].score)[0]}"
        if interview_multiplier != 1.0:
            explanation += f" | Interview multiplier: ×{interview_multiplier:.2f}"

    # Add interview metadata
    metadata = similarity_result.metadata.copy() if similarity_result.metadata else {}
    if base_score is not None and interview_multiplier != 1.0:
        metadata.update({
            'base_similarity_score': base_score,
            'interview_multiplier': interview_multiplier,
            'interview_adjusted': True
        })

    return AdvancedMatchResult(
        job_id=job.job_id,
        job_title=job.title,
        overall_score=similarity_result.overall_score,
        confidence=similarity_result.confidence,
        method_scores=method_scores,
        explanation=explanation,
        match_strengths=match_strengths,
        improvement_areas=improvement_areas,
        metadata=metadata
    )

def _analyze_match_quality(similarity_result: AggregatedSimilarityResult) -> Tuple[List[str], List[str]]:
    """Analyze match quality to generate strengths and improvement areas"""
    strengths = []
    improvements = []

    for method, result in similarity_result.method_scores.items():
        score = result.score
        confidence = result.confidence

        if score >= 0.8 and confidence >= 0.7:
            strengths.append(f"Strong {method} match ({score:.1%})")
        elif score >= 0.6 and confidence >= 0.5:
            strengths.append(f"Good {method} alignment ({score:.1%})")
        elif score < 0.4 or confidence < 0.4:
            improvements.append(f"Improve {method} compatibility (current: {score:.1%})")

    # Add specific suggestions based on method details
    for method, result in similarity_result.method_scores.items():
        details = result.details

        if method == "skills":
            common_skills = details.get("common_keywords", [])
            if len(common_skills) < 3:
                improvements.append("Add more relevant technical skills")
            elif len(common_skills) >= 5:
                strengths.append(f"Strong skills overlap: {', '.join(common_skills[:3])}")

        elif method == "experience":
            exp_match = details.get("experience_match", "")
            if exp_match == "under":
                improvements.append("Consider highlighting transferable experience")
            elif exp_match == "exceeds":
                strengths.append("Extensive relevant experience")

    return strengths[:5], improvements[:5]  # Limit to top 5 each

def _generate_similarity_stats(scores: List[float], total_candidates: int) -> Dict[str, Any]:
    """Generate statistics about similarity scores"""
    if not scores:
        return {
            "total_candidates": total_candidates,
            "matches_found": 0,
            "average_score": 0.0,
            "score_distribution": {}
        }

    avg_score = sum(scores) / len(scores)

    # Score distribution
    distribution = {
        "excellent": len([s for s in scores if s >= 0.8]),
        "good": len([s for s in scores if 0.6 <= s < 0.8]),
        "fair": len([s for s in scores if 0.4 <= s < 0.6]),
        "poor": len([s for s in scores if s < 0.4])
    }

    return {
        "total_candidates": total_candidates,
        "matches_found": len(scores),
        "average_score": avg_score,
        "highest_score": max(scores),
        "lowest_score": min(scores),
        "score_distribution": distribution
    }

def _generate_detailed_analysis(resume_data: Dict[str, Any], job_data: Dict[str, Any],
                              similarity_result: AggregatedSimilarityResult,
                              include_suggestions: bool) -> Dict[str, Any]:
    """Generate detailed analysis of the match"""
    analysis = {
        "overall_assessment": _assess_overall_match(similarity_result.overall_score),
        "method_analysis": {}
    }

    # Analyze each method
    for method, result in similarity_result.method_scores.items():
        method_analysis = {
            "score": result.score,
            "confidence": result.confidence,
            "assessment": _assess_method_score(result.score),
            "key_factors": _extract_key_factors(method, result.details)
        }

        if include_suggestions:
            method_analysis["suggestions"] = _generate_method_suggestions(
                method, result, resume_data, job_data
            )

        analysis["method_analysis"][method] = method_analysis

    if include_suggestions:
        analysis["overall_suggestions"] = _generate_overall_suggestions(
            similarity_result, resume_data, job_data
        )

    return analysis

def _assess_overall_match(score: float) -> str:
    """Assess overall match quality"""
    if score >= 0.9:
        return "Exceptional match - highly recommended"
    elif score >= 0.8:
        return "Excellent match - strong candidate"
    elif score >= 0.7:
        return "Good match - worth considering"
    elif score >= 0.6:
        return "Fair match - some alignment"
    elif score >= 0.4:
        return "Weak match - limited alignment"
    else:
        return "Poor match - significant gaps"

def _assess_method_score(score: float) -> str:
    """Assess individual method score"""
    if score >= 0.8:
        return "Strong alignment"
    elif score >= 0.6:
        return "Good alignment"
    elif score >= 0.4:
        return "Moderate alignment"
    else:
        return "Limited alignment"

def _extract_key_factors(method: str, details: Dict[str, Any]) -> List[str]:
    """Extract key factors from method details"""
    factors = []

    if method == "semantic":
        common_words = details.get("common_words", [])
        if common_words:
            factors.append(f"Common concepts: {', '.join(common_words[:5])}")

    elif method == "keyword":
        common_keywords = details.get("common_keywords", [])
        if common_keywords:
            factors.append(f"Matching keywords: {', '.join(common_keywords[:5])}")

    elif method == "skills":
        exact_matches = details.get("exact_matches", [])
        if exact_matches:
            factors.append(f"Exact skill matches: {', '.join(exact_matches[:5])}")

        fuzzy_matches = details.get("fuzzy_matches", [])
        if fuzzy_matches:
            factors.append(f"Similar skills: {len(fuzzy_matches)} fuzzy matches")

    elif method == "experience":
        years = details.get("resume_years", 0)
        min_years = details.get("job_years_min", 0)
        factors.append(f"Experience: {years} years (required: {min_years})")

    return factors[:3]  # Limit to top 3 factors

def _generate_method_suggestions(method: str, result: SimilarityResult,
                               resume_data: Dict[str, Any], job_data: Dict[str, Any]) -> List[str]:
    """Generate suggestions for improving specific method scores"""
    suggestions = []

    if result.score >= 0.8:
        return ["Excellent performance - no improvements needed"]

    if method == "skills":
        job_skills = job_data.get('required_skills', job_data.get('skills', []))
        resume_skills = resume_data.get('skills', [])
        missing_skills = set(job_skills) - set(resume_skills)
        if missing_skills:
            suggestions.append(f"Consider adding skills: {', '.join(list(missing_skills)[:3])}")

    elif method == "experience":
        job_years = job_data.get('min_years_experience', 0)
        resume_years = resume_data.get('years_experience', 0)
        if resume_years < job_years:
            suggestions.append("Highlight transferable experience and achievements")

    elif method == "keyword":
        suggestions.append("Use more job-relevant keywords in summary and descriptions")

    elif method == "semantic":
        suggestions.append("Align resume language with job description terminology")

    return suggestions[:3]

def _generate_overall_suggestions(similarity_result: AggregatedSimilarityResult,
                                resume_data: Dict[str, Any], job_data: Dict[str, Any]) -> List[str]:
    """Generate overall suggestions for improving the match"""
    suggestions = []

    # Find lowest scoring method
    lowest_method = min(similarity_result.method_scores.items(), key=lambda x: x[1].score)
    method_name, method_result = lowest_method

    if method_result.score < 0.5:
        suggestions.append(f"Focus on improving {method_name} alignment")

    # Overall score suggestions
    if similarity_result.overall_score < 0.6:
        suggestions.append("Consider targeting roles that better match your background")
        suggestions.append("Tailor resume content to align with job requirements")

    return suggestions[:5]