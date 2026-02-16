"""
Simplified API Startup Script for Testing Interview Rating System

This script starts the API server without the negotiation features to test
the interview rating integration.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import sys
import os

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.utils.logger import get_logger

logger = get_logger(__name__, "api_simple")

# Global application state
app_state = {
    "matcher": None
}

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Simple application lifespan management."""
    logger.info("Starting Simple Resume Matcher API...")

    try:
        # Initialize basic matching service without negotiation features
        from src.matching.matcher import MatchingService
        app_state["matcher"] = MatchingService()
        logger.info("Simple Resume Matcher API started successfully")
    except Exception as e:
        logger.error(f"Failed to initialize matcher: {str(e)}")
        # Continue without matcher for testing other features

    yield

    logger.info("Simple Resume Matcher API shutdown complete")

# Create FastAPI app
app = FastAPI(
    title="Resume Matcher API (Simple)",
    description="Simple resume-job matcher API with interview rating integration",
    version="1.0.0-simple",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes (skip problematic ones)
try:
    from src.api.interview_routes import router as interview_router
    app.include_router(interview_router)
    logger.info("Interview routes included successfully")
except Exception as e:
    logger.error(f"Failed to include interview routes: {str(e)}")

try:
    from src.api.upload_routes import router as upload_router
    app.include_router(upload_router)
    logger.info("Upload routes included successfully")
except Exception as e:
    logger.error(f"Failed to include upload routes: {str(e)}")

try:
    from src.api.similarity_routes import router as similarity_router
    app.include_router(similarity_router)
    logger.info("Similarity routes included successfully")
except Exception as e:
    logger.error(f"Failed to include similarity routes: {str(e)}")

try:
    from src.api.job_scraping_routes import router as job_scraping_router
    app.include_router(job_scraping_router)
    logger.info("Job scraping routes included successfully")
except Exception as e:
    logger.error(f"Failed to include job scraping routes: {str(e)}")

try:
    from src.api.sample_routes import router as sample_router
    app.include_router(sample_router)
    logger.info("Sample routes included successfully")
except Exception as e:
    logger.error(f"Failed to include sample routes: {str(e)}")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "message": "Simple Resume Matcher API is running",
        "features": {
            "interview_ratings": True,
            "similarity_matching": True,
            "pdf_processing": True,
            "job_scraping": True,
            "sample_data": True
        }
    }

@app.get("/")
async def root():
    """Root endpoint with feature information."""
    return {
        "message": "Resume Matcher API - Simple Version",
        "endpoints": [
            "/health - Health check",
            "/api/v1/interviews - Interview rating system",
            "/api/v1/similarity - Similarity matching",
            "/api/v1/upload - PDF processing",
            "/api/v1/jobs - Job scraping",
            "/api/v1/samples - Sample data generation"
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api_simple:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )