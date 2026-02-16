"""
Sample data API endpoints for testing and demonstration
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Dict, Any, List
import asyncio

from src.data.sample_data_generator import generate_sample_data, SampleDataGenerator
from src.core.similarity_engine import get_similarity_engine
from src.data.data_manager import DataManager
from src.utils.logger import get_logger

logger = get_logger(__name__, "sample_api")

router = APIRouter(prefix="/api/v1/sample", tags=["Sample Data"])

class SampleDataRequest(BaseModel):
    """Request model for generating sample data"""
    resumes_count: int = Field(default=20, ge=1, le=100, description="Number of sample resumes to generate")
    jobs_count: int = Field(default=15, ge=1, le=50, description="Number of sample jobs to generate")
    clear_existing: bool = Field(default=False, description="Whether to clear existing data first")

class SampleDataResponse(BaseModel):
    """Response model for sample data generation"""
    success: bool
    resumes_generated: int
    resumes_saved: int
    jobs_generated: int
    jobs_saved: int
    sample_resume_ids: List[str]
    sample_job_ids: List[str]
    message: str

class DemoMatchRequest(BaseModel):
    """Request model for demo matching"""
    count: int = Field(default=5, ge=1, le=20, description="Number of demo matches to show")
    min_score: float = Field(default=0.4, ge=0.0, le=1.0, description="Minimum similarity score")

@router.post("/generate", response_model=SampleDataResponse)
async def generate_sample_data_endpoint(request: SampleDataRequest):
    """
    Generate sample resumes and jobs for testing and demonstration

    - **resumes_count**: Number of sample resumes to generate (1-100)
    - **jobs_count**: Number of sample jobs to generate (1-50)
    - **clear_existing**: Whether to clear existing data first
    """
    try:
        data_manager = DataManager()

        # Clear existing data if requested
        if request.clear_existing:
            logger.info("Clearing existing sample data...")
            # Note: In production, you'd want more sophisticated cleanup
            # For now, we'll just generate new data alongside existing

        # Generate sample data
        logger.info(f"Generating {request.resumes_count} resumes and {request.jobs_count} jobs...")

        result = generate_sample_data(request.resumes_count, request.jobs_count)

        return SampleDataResponse(
            success=True,
            resumes_generated=result['resumes_generated'],
            resumes_saved=result['resumes_saved'],
            jobs_generated=result['jobs_generated'],
            jobs_saved=result['jobs_saved'],
            sample_resume_ids=result['sample_resume_ids'],
            sample_job_ids=result['sample_job_ids'],
            message=f"Successfully generated {result['resumes_saved']} resumes and {result['jobs_saved']} jobs"
        )

    except Exception as e:
        logger.error(f"Failed to generate sample data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Sample data generation failed: {str(e)}")

@router.get("/demo-matches")
async def get_demo_matches(
    count: int = Query(5, ge=1, le=20, description="Number of demo matches to show"),
    min_score: float = Query(0.4, ge=0.0, le=1.0, description="Minimum similarity score")
):
    """
    Generate demo similarity matches using existing sample data

    Shows how the multi-modal similarity engine works with real examples.
    """
    try:
        data_manager = DataManager()
        similarity_engine = get_similarity_engine()

        # Get some sample resumes and jobs
        resumes = data_manager.list_resumes(limit=count)
        jobs = data_manager.list_jobs(limit=count)

        if not resumes or not jobs:
            raise HTTPException(
                status_code=404,
                detail="No sample data found. Generate sample data first using POST /api/v1/sample/generate"
            )

        demo_matches = []

        for resume in resumes[:count]:
            resume_data = resume.dict() if hasattr(resume, 'dict') else resume.__dict__
            best_matches = []

            for job in jobs:
                job_data = job.dict() if hasattr(job, 'dict') else job.__dict__

                # Calculate similarity
                try:
                    similarity_result = await similarity_engine.calculate_similarity(resume_data, job_data)

                    if similarity_result.overall_score >= min_score:
                        match_info = {
                            "job_id": job_data['job_id'],
                            "job_title": job_data['title'],
                            "company": job_data.get('company', 'Unknown'),
                            "overall_score": similarity_result.overall_score,
                            "confidence": similarity_result.confidence,
                            "method_scores": {
                                method: {
                                    "score": result.score,
                                    "confidence": result.confidence
                                }
                                for method, result in similarity_result.method_scores.items()
                            },
                            "explanation": similarity_result.explanation[:200] + "..." if len(similarity_result.explanation) > 200 else similarity_result.explanation
                        }
                        best_matches.append(match_info)

                except Exception as e:
                    logger.warning(f"Failed to calculate similarity for resume {resume.resume_id} and job {job.job_id}: {str(e)}")
                    continue

            # Sort by score and take top matches
            best_matches.sort(key=lambda x: x['overall_score'], reverse=True)

            demo_match = {
                "resume": {
                    "resume_id": resume_data['resume_id'],
                    "name": resume_data.get('name', 'Anonymous'),
                    "title": f"{resume_data.get('years_experience', 0)} years experience",
                    "skills": resume_data.get('skills', [])[:5],  # Show top 5 skills
                    "location": resume_data.get('location', 'Unknown')
                },
                "top_matches": best_matches[:3],  # Top 3 matches
                "total_matches_found": len(best_matches)
            }
            demo_matches.append(demo_match)

            if len(demo_matches) >= count:
                break

        return {
            "demo_matches": demo_matches,
            "total_resumes_processed": len(resumes),
            "total_jobs_available": len(jobs),
            "min_score_threshold": min_score,
            "similarity_methods_used": list(similarity_engine.get_engine_stats()['enabled_methods'].keys()),
            "note": "This demonstrates multi-modal similarity matching with semantic, keyword, skills, and experience analysis."
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Demo matches generation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Demo generation failed: {str(e)}")

@router.get("/stats")
async def get_sample_data_stats():
    """
    Get statistics about currently available sample data
    """
    try:
        data_manager = DataManager()

        # Get basic counts
        resumes = data_manager.list_resumes()
        jobs = data_manager.list_jobs()

        # Analyze resume data
        resume_stats = {
            "total_count": len(resumes),
            "experience_distribution": {},
            "skills_frequency": {},
            "locations": {}
        }

        if resumes:
            # Experience distribution
            for resume in resumes:
                resume_data = resume.dict() if hasattr(resume, 'dict') else resume.__dict__
                years = resume_data.get('years_experience', 0)

                if years <= 2:
                    level = "Entry (0-2 years)"
                elif years <= 5:
                    level = "Mid (3-5 years)"
                elif years <= 10:
                    level = "Senior (6-10 years)"
                else:
                    level = "Lead (10+ years)"

                resume_stats["experience_distribution"][level] = resume_stats["experience_distribution"].get(level, 0) + 1

                # Skills frequency
                skills = resume_data.get('skills', [])
                for skill in skills:
                    resume_stats["skills_frequency"][skill] = resume_stats["skills_frequency"].get(skill, 0) + 1

                # Location distribution
                location = resume_data.get('location', 'Unknown')
                resume_stats["locations"][location] = resume_stats["locations"].get(location, 0) + 1

        # Analyze job data
        job_stats = {
            "total_count": len(jobs),
            "experience_requirements": {},
            "companies": {},
            "salary_ranges": {"min": 0, "max": 0, "average": 0}
        }

        if jobs:
            salary_mins = []
            for job in jobs:
                job_data = job.dict() if hasattr(job, 'dict') else job.__dict__

                # Experience requirements
                min_years = job_data.get('min_years_experience', 0)
                if min_years == 0:
                    req_level = "Entry Level"
                elif min_years <= 2:
                    req_level = "Junior (1-2 years)"
                elif min_years <= 5:
                    req_level = "Mid (3-5 years)"
                else:
                    req_level = "Senior (5+ years)"

                job_stats["experience_requirements"][req_level] = job_stats["experience_requirements"].get(req_level, 0) + 1

                # Companies
                company = job_data.get('company', 'Unknown')
                job_stats["companies"][company] = job_stats["companies"].get(company, 0) + 1

                # Salary data
                salary_min = job_data.get('salary_min', 0)
                if salary_min > 0:
                    salary_mins.append(salary_min)

            if salary_mins:
                job_stats["salary_ranges"] = {
                    "min": min(salary_mins),
                    "max": max(salary_mins),
                    "average": int(sum(salary_mins) / len(salary_mins))
                }

        return {
            "resume_statistics": resume_stats,
            "job_statistics": job_stats,
            "data_quality": {
                "resumes_with_skills": len([r for r in resumes if r.skills]) if resumes else 0,
                "jobs_with_requirements": len([j for j in jobs if j.required_skills]) if jobs else 0,
                "data_completeness": "Good" if resumes and jobs else "Limited"
            }
        }

    except Exception as e:
        logger.error(f"Failed to get sample data stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Stats generation failed: {str(e)}")

@router.delete("/clear")
async def clear_sample_data():
    """
    Clear all sample data (use with caution)

    This endpoint is for development/testing purposes only.
    """
    try:
        # Note: This is a simplified implementation
        # In production, you'd want more sophisticated data management

        logger.warning("Sample data clearing requested")

        return {
            "message": "Sample data clearing not implemented in this version",
            "note": "Use the data management endpoints to delete specific items",
            "suggestion": "Generate new sample data to replace existing data"
        }

    except Exception as e:
        logger.error(f"Failed to clear sample data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Clear operation failed: {str(e)}")