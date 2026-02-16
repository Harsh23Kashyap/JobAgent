"""
Enhanced FastAPI Application for Resume-Job Matching with Multi-Agent Negotiation

This module provides comprehensive REST API endpoints for the intelligent
resume-job matching system with multi-agent negotiation capabilities.

Features:
- Resume and job management endpoints
- Intelligent matching with explainable AI
- Multi-agent negotiation orchestration
- Real-time bias detection and fairness monitoring
- Session management and analytics
- WebSocket support for real-time updates
"""

import asyncio
import uuid
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

import sys
import os
# Add project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.data.models.legacy_schemas import (
    EnhancedResume, EnhancedJob, NegotiationMessage, MessageType,
    AgentType, NegotiationStatus, BiasDetectionResult
)
from src.matching.matcher import MatchingService
from src.core.negotiation_manager import NegotiationManager
from src.core.agents.job_seeker_agent import JobSeekerAgent
from src.core.agents.employer_agent import EmployerAgent
from src.core.agents.mediator_agent import MediatorAgent
from src.utils.logger import get_logger, StatusReporter

# Configure logging
logger = get_logger(__name__, "api")
status = StatusReporter(__name__, "api")

# Global application state
app_state = {
    "matcher": None,
    "negotiation_manager": None,
    "websocket_connections": {},
    "active_sessions": {}
}

# Request/Response Models
class MatchRequest(BaseModel):
    resume_id: str
    limit: int = Field(default=10, ge=1, le=50)
    min_score: float = Field(default=0.5, ge=0.0, le=1.0)
    include_explanation: bool = True

class MatchResponse(BaseModel):
    matches: List[Dict[str, Any]]
    total_count: int
    processing_time_ms: float
    timestamp: datetime

class NegotiationRequest(BaseModel):
    job_id: str
    resume_id: str
    require_mediator: bool = True
    negotiation_strategy: str = "balanced"  # balanced, aggressive, conservative, collaborative

class NegotiationResponse(BaseModel):
    session_id: str
    status: str
    participants: Dict[str, str]
    created_at: datetime
    message: str

class MessageRequest(BaseModel):
    session_id: str
    message_type: MessageType
    content: Dict[str, Any]
    recipient_type: AgentType

class SessionAnalytics(BaseModel):
    session_id: str
    phase: str
    status: str
    duration_minutes: float
    message_count: int
    round_number: int
    has_bias_alerts: bool
    fairness_score: Optional[float] = None

class SystemMetrics(BaseModel):
    active_sessions: int
    total_negotiations: int
    success_rate: float
    average_duration_minutes: float
    bias_detection_rate: float
    mediations_triggered: int
    agent_utilization: Dict[str, float]

class WebSocketManager:
    """Manage WebSocket connections for real-time updates."""

    def __init__(self):
        self.connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, session_id: str):
        """Connect a WebSocket to a specific negotiation session."""
        await websocket.accept()

        if session_id not in self.connections:
            self.connections[session_id] = []

        self.connections[session_id].append(websocket)
        logger.info(f"WebSocket connected to session {session_id}")

    def disconnect(self, websocket: WebSocket, session_id: str):
        """Disconnect a WebSocket from a session."""
        if session_id in self.connections:
            if websocket in self.connections[session_id]:
                self.connections[session_id].remove(websocket)

            if not self.connections[session_id]:
                del self.connections[session_id]

        logger.info(f"WebSocket disconnected from session {session_id}")

    async def broadcast_to_session(self, session_id: str, message: dict):
        """Broadcast a message to all WebSockets connected to a session."""
        if session_id in self.connections:
            disconnected = []

            for websocket in self.connections[session_id]:
                try:
                    await websocket.send_json(message)
                except:
                    disconnected.append(websocket)

            # Clean up disconnected WebSockets
            for websocket in disconnected:
                self.disconnect(websocket, session_id)

# Initialize WebSocket manager
websocket_manager = WebSocketManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    # Startup
    logger.info("Starting Resume Matcher API...")

    # Initialize core components
    app_state["matcher"] = MatchingService()
    app_state["negotiation_manager"] = NegotiationManager()

    await app_state["negotiation_manager"].start()

    # Create and register some default agents for demonstration
    await setup_default_agents()

    logger.info("Resume Matcher API started successfully")

    yield

    # Shutdown
    logger.info("Shutting down Resume Matcher API...")

    if app_state["negotiation_manager"]:
        await app_state["negotiation_manager"].stop()

    logger.info("Resume Matcher API shutdown complete")

async def setup_default_agents():
    """Set up default agents for demonstration purposes."""
    try:
        # Create some mediator agents
        for i in range(3):
            mediator = MediatorAgent(f"mediator_{i+1}")
            await mediator.start()
            app_state["negotiation_manager"].register_agent(mediator)

        logger.info("Default agents set up successfully")

    except Exception as e:
        logger.error(f"Failed to set up default agents: {str(e)}")

# Create FastAPI app
app = FastAPI(
    title="Intelligent Resume-Job Matcher API",
    description="Multi-agent negotiation system for fair and transparent job matching",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include upload, similarity, sample, job scraping, interview, llm, and dashboard routes
from src.api.upload_routes import router as upload_router
from src.api.similarity_routes import router as similarity_router
from src.api.sample_routes import router as sample_router
from src.api.job_scraping_routes import router as job_scraping_router
from src.api.interview_routes import router as interview_router
from src.api.llm_routes import router as llm_router
from src.web.dashboard import router as dashboard_router
app.include_router(upload_router)
app.include_router(similarity_router)
app.include_router(sample_router)
app.include_router(job_scraping_router)
app.include_router(interview_router)
app.include_router(llm_router)
app.include_router(dashboard_router)

# Dependency to get matcher instance
def get_matcher() -> MatchingService:
    if not app_state["matcher"]:
        raise HTTPException(status_code=503, detail="Matcher service not available")
    return app_state["matcher"]

# Dependency to get negotiation manager
def get_negotiation_manager() -> NegotiationManager:
    if not app_state["negotiation_manager"]:
        raise HTTPException(status_code=503, detail="Negotiation manager not available")
    return app_state["negotiation_manager"]

# ============================================================================
# RESUME MANAGEMENT ENDPOINTS
# ============================================================================

@app.post("/api/v1/resumes", response_model=Dict[str, str])
async def create_resume(resume: EnhancedResume, matcher: MatchingService = Depends(get_matcher)):
    """Create a new enhanced resume."""
    try:
        success = await matcher.add_resume(resume)

        if success:
            return {"message": "Resume created successfully", "resume_id": resume.resume_id}
        else:
            raise HTTPException(status_code=400, detail="Failed to create resume")

    except Exception as e:
        logger.error(f"Error creating resume: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/resumes/{resume_id}", response_model=EnhancedResume)
async def get_resume(resume_id: str, matcher: MatchingService = Depends(get_matcher)):
    """Get a specific resume by ID."""
    try:
        resume = await matcher.get_resume(resume_id)

        if resume:
            return resume
        else:
            raise HTTPException(status_code=404, detail="Resume not found")

    except Exception as e:
        logger.error(f"Error getting resume {resume_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/resumes", response_model=List[Dict[str, Any]])
async def list_resumes(
    limit: int = 50,
    offset: int = 0,
    matcher: MatchingService = Depends(get_matcher)
):
    """List all resumes with pagination."""
    try:
        resumes = await matcher.list_resumes(limit=limit, offset=offset)
        return resumes

    except Exception as e:
        logger.error(f"Error listing resumes: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# JOB MANAGEMENT ENDPOINTS
# ============================================================================

@app.post("/api/v1/jobs", response_model=Dict[str, str])
async def create_job(job: EnhancedJob, matcher: MatchingService = Depends(get_matcher)):
    """Create a new enhanced job posting."""
    try:
        success = await matcher.add_job(job)

        if success:
            return {"message": "Job created successfully", "job_id": job.job_id}
        else:
            raise HTTPException(status_code=400, detail="Failed to create job")

    except Exception as e:
        logger.error(f"Error creating job: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/jobs/{job_id}", response_model=EnhancedJob)
async def get_job(job_id: str, matcher: MatchingService = Depends(get_matcher)):
    """Get a specific job by ID."""
    try:
        job = await matcher.get_job(job_id)

        if job:
            return job
        else:
            raise HTTPException(status_code=404, detail="Job not found")

    except Exception as e:
        logger.error(f"Error getting job {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/jobs", response_model=List[Dict[str, Any]])
async def list_jobs(
    limit: int = 50,
    offset: int = 0,
    matcher: MatchingService = Depends(get_matcher)
):
    """List all job postings with pagination."""
    try:
        jobs = await matcher.list_jobs(limit=limit, offset=offset)
        return jobs

    except Exception as e:
        logger.error(f"Error listing jobs: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# MATCHING ENDPOINTS
# ============================================================================

@app.post("/api/v1/match", response_model=MatchResponse)
async def find_matches(
    request: MatchRequest,
    matcher: MatchingService = Depends(get_matcher)
):
    """Find job matches for a given resume."""
    start_time = datetime.now()

    try:
        # Get the resume
        resume = await matcher.get_resume(request.resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        # Find matches
        matches = await matcher.find_matches(
            resume,
            top_k=request.limit,
            min_score=request.min_score,
            include_explanation=request.include_explanation
        )

        processing_time = (datetime.now() - start_time).total_seconds() * 1000

        return MatchResponse(
            matches=[match.model_dump() if hasattr(match, 'model_dump') else match for match in matches],
            total_count=len(matches),
            processing_time_ms=processing_time,
            timestamp=datetime.now()
        )

    except Exception as e:
        logger.error(f"Error finding matches: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/match/reverse", response_model=MatchResponse)
async def find_reverse_matches(
    job_id: str,
    limit: int = 10,
    min_score: float = 0.5,
    include_explanation: bool = True,
    matcher: MatchingService = Depends(get_matcher)
):
    """Find candidate matches for a given job posting."""
    start_time = datetime.now()

    try:
        # Get the job
        job = await matcher.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        # Find candidate matches
        matches = await matcher.find_candidate_matches(
            job,
            top_k=limit,
            min_score=min_score,
            include_explanation=include_explanation
        )

        processing_time = (datetime.now() - start_time).total_seconds() * 1000

        return MatchResponse(
            matches=[match.model_dump() if hasattr(match, 'model_dump') else match for match in matches],
            total_count=len(matches),
            processing_time_ms=processing_time,
            timestamp=datetime.now()
        )

    except Exception as e:
        logger.error(f"Error finding reverse matches: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# NEGOTIATION ENDPOINTS
# ============================================================================

@app.post("/api/v1/negotiations", response_model=NegotiationResponse)
async def start_negotiation(
    request: NegotiationRequest,
    background_tasks: BackgroundTasks,
    matcher: MatchingService = Depends(get_matcher),
    negotiation_manager: NegotiationManager = Depends(get_negotiation_manager)
):
    """Start a new negotiation session between a candidate and employer."""
    try:
        # Get job and resume data
        job = await matcher.get_job(request.job_id)
        resume = await matcher.get_resume(request.resume_id)

        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        # Create agents for this negotiation
        job_seeker_id = f"jsa_{uuid.uuid4().hex[:8]}"
        employer_id = f"ea_{uuid.uuid4().hex[:8]}"

        job_seeker_agent = JobSeekerAgent(job_seeker_id, resume, request.negotiation_strategy)
        employer_agent = EmployerAgent(employer_id, job)

        await job_seeker_agent.start()
        await employer_agent.start()

        # Register agents
        negotiation_manager.register_agent(job_seeker_agent)
        negotiation_manager.register_agent(employer_agent)

        # Create negotiation session
        session_id = await negotiation_manager.create_negotiation_session(
            job, resume, job_seeker_id, employer_id, request.require_mediator
        )

        if not session_id:
            raise HTTPException(status_code=400, detail="Failed to create negotiation session")

        # Store session info for cleanup
        app_state["active_sessions"][session_id] = {
            "job_seeker_agent": job_seeker_agent,
            "employer_agent": employer_agent,
            "created_at": datetime.now()
        }

        # Schedule cleanup task
        background_tasks.add_task(cleanup_session_after_delay, session_id, 3600)  # 1 hour

        return NegotiationResponse(
            session_id=session_id,
            status="active",
            participants={
                "job_seeker": job_seeker_id,
                "employer": employer_id,
                "mediator": "assigned" if request.require_mediator else "none"
            },
            created_at=datetime.now(),
            message="Negotiation session started successfully"
        )

    except Exception as e:
        logger.error(f"Error starting negotiation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/negotiations/{session_id}/messages")
async def send_message(
    session_id: str,
    request: MessageRequest,
    negotiation_manager: NegotiationManager = Depends(get_negotiation_manager)
):
    """Send a message in a negotiation session."""
    try:
        # Get session info
        session_info = negotiation_manager.get_session_info(session_id)
        if not session_info:
            raise HTTPException(status_code=404, detail="Negotiation session not found")

        # Determine sender and recipient IDs
        participants = session_info["participants"]

        if request.recipient_type == AgentType.JOB_SEEKER:
            sender_id = participants["employer"]
            recipient_id = participants["job_seeker"]
            sender_type = AgentType.EMPLOYER
        elif request.recipient_type == AgentType.EMPLOYER:
            sender_id = participants["job_seeker"]
            recipient_id = participants["employer"]
            sender_type = AgentType.JOB_SEEKER
        else:
            raise HTTPException(status_code=400, detail="Invalid recipient type")

        # Create message
        message = NegotiationMessage(
            message_id=str(uuid.uuid4()),
            negotiation_id=session_id,
            sender_id=sender_id,
            recipient_id=recipient_id,
            sender_type=sender_type,
            recipient_type=request.recipient_type,
            message_type=request.message_type,
            content=request.content,
            round_number=session_info.get("round_number", 1)
        )

        # Send message
        success = await negotiation_manager.send_message(message)

        if not success:
            raise HTTPException(status_code=400, detail="Failed to send message")

        # Broadcast to WebSocket connections
        await websocket_manager.broadcast_to_session(session_id, {
            "type": "message",
            "data": message.model_dump()
        })

        return {"message": "Message sent successfully", "message_id": message.message_id}

    except Exception as e:
        logger.error(f"Error sending message: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/negotiations/{session_id}", response_model=SessionAnalytics)
async def get_session_info(
    session_id: str,
    negotiation_manager: NegotiationManager = Depends(get_negotiation_manager)
):
    """Get detailed information about a negotiation session."""
    try:
        session_info = negotiation_manager.get_session_info(session_id)

        if not session_info:
            raise HTTPException(status_code=404, detail="Session not found")

        # Calculate duration
        created_at = datetime.fromisoformat(session_info["created_at"])
        duration = (datetime.now() - created_at).total_seconds() / 60

        return SessionAnalytics(
            session_id=session_id,
            phase=session_info["phase"],
            status=session_info["status"],
            duration_minutes=duration,
            message_count=session_info["message_count"],
            round_number=session_info["round_number"],
            has_bias_alerts=session_info["protocol_violations"] > 0,
            fairness_score=None  # Would be calculated from mediator data
        )

    except Exception as e:
        logger.error(f"Error getting session info: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/negotiations", response_model=List[Dict[str, Any]])
async def list_active_sessions(
    negotiation_manager: NegotiationManager = Depends(get_negotiation_manager)
):
    """List all active negotiation sessions."""
    try:
        system_status = negotiation_manager.get_system_status()

        # Get session info for all active sessions
        active_sessions = []
        if hasattr(negotiation_manager, 'active_sessions'):
            for session_id in negotiation_manager.active_sessions:
                session_info = negotiation_manager.get_session_info(session_id)
                if session_info:
                    active_sessions.append(session_info)

        return active_sessions

    except Exception as e:
        logger.error(f"Error listing sessions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# ANALYTICS AND MONITORING ENDPOINTS
# ============================================================================

@app.get("/api/v1/analytics/system", response_model=SystemMetrics)
async def get_system_metrics(
    negotiation_manager: NegotiationManager = Depends(get_negotiation_manager)
):
    """Get comprehensive system analytics and metrics."""
    try:
        system_status = negotiation_manager.get_system_status()
        metrics = system_status["metrics"]

        # Calculate derived metrics
        total_completed = metrics["successful_negotiations"] + metrics["failed_negotiations"]
        success_rate = metrics["successful_negotiations"] / max(1, total_completed)

        # Calculate agent utilization
        agent_utilization = {}
        if system_status["registered_agents"] > 0:
            available_agents = system_status["available_agents"]
            utilization_rate = (system_status["registered_agents"] - available_agents) / system_status["registered_agents"]
            agent_utilization = {
                "overall": utilization_rate,
                "job_seekers": utilization_rate,  # Simplified
                "employers": utilization_rate,
                "mediators": 0.2  # Assume low mediator utilization
            }

        return SystemMetrics(
            active_sessions=system_status["active_sessions"],
            total_negotiations=metrics["total_negotiations"],
            success_rate=success_rate,
            average_duration_minutes=metrics["average_session_duration"] / 60,
            bias_detection_rate=0.05,  # Placeholder
            mediations_triggered=metrics.get("mediations_triggered", 0),
            agent_utilization=agent_utilization
        )

    except Exception as e:
        logger.error(f"Error getting system metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/analytics/bias", response_model=List[Dict[str, Any]])
async def get_bias_analytics():
    """Get bias detection analytics across all negotiations."""
    try:
        # This would integrate with the mediator agents to get bias statistics
        # Placeholder implementation
        return [
            {
                "bias_type": "salary",
                "detection_count": 5,
                "confidence_avg": 0.75,
                "interventions_triggered": 3
            },
            {
                "bias_type": "experience",
                "detection_count": 2,
                "confidence_avg": 0.60,
                "interventions_triggered": 1
            }
        ]

    except Exception as e:
        logger.error(f"Error getting bias analytics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# WEBSOCKET ENDPOINTS
# ============================================================================

@app.websocket("/ws/negotiations/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time negotiation updates."""
    try:
        await websocket_manager.connect(websocket, session_id)

        # Send initial session info
        negotiation_manager = get_negotiation_manager()
        session_info = negotiation_manager.get_session_info(session_id)

        if session_info:
            await websocket.send_json({
                "type": "session_info",
                "data": session_info
            })

        # Keep connection alive
        while True:
            try:
                # Wait for client messages (ping/pong for keepalive)
                message = await websocket.receive_text()

                if message == "ping":
                    await websocket.send_text("pong")

            except WebSocketDisconnect:
                break

    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
    finally:
        websocket_manager.disconnect(websocket, session_id)

# ============================================================================
# UTILITY ENDPOINTS
# ============================================================================

@app.get("/api/v1/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(),
        "services": {
            "matcher": app_state["matcher"] is not None,
            "negotiation_manager": app_state["negotiation_manager"] is not None
        }
    }

@app.get("/api/v1/status")
async def get_status(negotiation_manager: NegotiationManager = Depends(get_negotiation_manager)):
    """Get current system status."""
    system_status = negotiation_manager.get_system_status()

    return {
        "active_sessions": system_status["active_sessions"],
        "registered_agents": system_status["registered_agents"],
        "queue_size": system_status["queue_size"],
        "uptime_seconds": 0,  # Would track actual uptime
        "version": "1.0.0"
    }

# ============================================================================
# BACKGROUND TASKS
# ============================================================================

async def cleanup_session_after_delay(session_id: str, delay_seconds: int):
    """Clean up a negotiation session after a delay."""
    await asyncio.sleep(delay_seconds)

    try:
        if session_id in app_state["active_sessions"]:
            session_data = app_state["active_sessions"][session_id]

            # Stop agents
            await session_data["job_seeker_agent"].stop()
            await session_data["employer_agent"].stop()

            # Unregister agents
            negotiation_manager = app_state["negotiation_manager"]
            negotiation_manager.unregister_agent(session_data["job_seeker_agent"].agent_id)
            negotiation_manager.unregister_agent(session_data["employer_agent"].agent_id)

            # Remove from active sessions
            del app_state["active_sessions"][session_id]

            logger.info(f"Cleaned up session {session_id} after timeout")

    except Exception as e:
        logger.error(f"Error cleaning up session {session_id}: {str(e)}")

# ============================================================================
# APPLICATION ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )