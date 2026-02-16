"""
Enhanced Web Dashboard for Resume Matcher System

This module provides a comprehensive web dashboard with modern UI components
for all implemented features including:
- Resume/Job management with drag-and-drop upload
- Multi-modal similarity matching with interactive results
- Job URL scraping with real-time progress
- Interview rating system with visual feedback
- LLM integration with AI-powered insights
- System analytics and monitoring
"""

from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from typing import Dict, Any, Optional
import os
from pathlib import Path

from src.core.enhanced_config import is_feature_enabled, get_enhanced_config_manager
from src.data.data_manager import DataManager
from src.utils.logger import get_logger

logger = get_logger(__name__, "dashboard")

router = APIRouter(prefix="/dashboard", tags=["Web Dashboard"])

# Initialize templates
templates_dir = Path(__file__).parent / "templates"
templates_dir.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_dir))

def get_data_manager():
    return DataManager()

@router.get("/", response_class=HTMLResponse)
async def dashboard_home(request: Request, data_manager: DataManager = Depends(get_data_manager)):
    """Main dashboard home page"""

    # Get system statistics
    resumes = data_manager.list_resumes()
    jobs = data_manager.list_jobs()

    context = {
        "request": request,
        "page_title": "Resume Matcher Dashboard",
        "features": {
            "pdf_processing": is_feature_enabled('pdf_processing'),
            "multi_modal_similarity": is_feature_enabled('multi_modal_similarity'),
            "job_url_parsing": is_feature_enabled('job_url_parsing'),
            "llm_integration": is_feature_enabled('llm_integration'),
            "interview_ratings": is_feature_enabled('interview_ratings'),
            "job_suggestions": is_feature_enabled('job_suggestions'),
        },
        "stats": {
            "total_resumes": len(resumes),
            "total_jobs": len(jobs),
            "recent_matches": 0,  # Would be calculated from match history
            "active_sessions": 0   # Would be from negotiation manager
        },
        "recent_resumes": resumes[:5],
        "recent_jobs": jobs[:5]
    }

    return templates.TemplateResponse("dashboard_home.html", context)

@router.get("/resumes", response_class=HTMLResponse)
async def resume_management(request: Request, data_manager: DataManager = Depends(get_data_manager)):
    """Resume management interface"""

    resumes = data_manager.list_resumes()

    context = {
        "request": request,
        "page_title": "Resume Management",
        "resumes": resumes,
        "pdf_processing_enabled": is_feature_enabled('pdf_processing'),
        "can_upload": is_feature_enabled('pdf_processing')
    }

    return templates.TemplateResponse("resume_management.html", context)

@router.get("/jobs", response_class=HTMLResponse)
async def job_management(request: Request, data_manager: DataManager = Depends(get_data_manager)):
    """Job management interface"""

    jobs = data_manager.list_jobs()

    context = {
        "request": request,
        "page_title": "Job Management",
        "jobs": jobs,
        "job_scraping_enabled": is_feature_enabled('job_url_parsing'),
        "can_scrape": is_feature_enabled('job_url_parsing')
    }

    return templates.TemplateResponse("job_management.html", context)

@router.get("/matching", response_class=HTMLResponse)
async def matching_interface(request: Request, data_manager: DataManager = Depends(get_data_manager)):
    """Interactive matching interface"""

    resumes = data_manager.list_resumes()
    jobs = data_manager.list_jobs()

    context = {
        "request": request,
        "page_title": "Intelligent Matching",
        "resumes": resumes,
        "jobs": jobs,
        "similarity_enabled": is_feature_enabled('multi_modal_similarity'),
        "llm_enabled": is_feature_enabled('llm_integration'),
        "interview_enabled": is_feature_enabled('interview_ratings')
    }

    return templates.TemplateResponse("matching_interface.html", context)

@router.get("/analytics", response_class=HTMLResponse)
async def analytics_dashboard(request: Request):
    """System analytics and monitoring dashboard"""

    context = {
        "request": request,
        "page_title": "Analytics Dashboard",
        "features_enabled": {
            "pdf_processing": is_feature_enabled('pdf_processing'),
            "multi_modal_similarity": is_feature_enabled('multi_modal_similarity'),
            "job_url_parsing": is_feature_enabled('job_url_parsing'),
            "llm_integration": is_feature_enabled('llm_integration'),
            "interview_ratings": is_feature_enabled('interview_ratings'),
        }
    }

    return templates.TemplateResponse("analytics_dashboard.html", context)