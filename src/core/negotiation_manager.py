"""
Negotiation Manager - Centralized Negotiation Coordination

This module implements the NegotiationManager that coordinates multi-agent
negotiations between job seekers and employers, with mediator oversight.
It handles message routing, state management, and protocol enforcement.

Features:
- Multi-agent negotiation orchestration
- Real-time message routing between agents
- Negotiation lifecycle management
- Protocol enforcement and validation
- Deadlock detection and resolution
- Session state persistence
"""

import asyncio
import uuid
from typing import Dict, Any, List, Optional, Set, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, deque
from enum import Enum

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.data.models.legacy_schemas import (
    AgentType, NegotiationMessage, MessageType, NegotiationStatus,
    EnhancedJob, EnhancedResume, BiasDetectionResult
)
from src.core.agents.base_agent import BaseAgent
from src.core.agents.job_seeker_agent import JobSeekerAgent
from src.core.agents.employer_agent import EmployerAgent
from src.core.agents.mediator_agent import MediatorAgent
from src.utils.logger import get_logger, StatusReporter

logger = get_logger(__name__, "agents")
status = StatusReporter(__name__, "agents")

class NegotiationPhase(str, Enum):
    """Phases of negotiation lifecycle."""
    INITIALIZATION = "initialization"
    MATCHING = "matching"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    MEDIATION = "mediation"
    RESOLUTION = "resolution"
    COMPLETION = "completion"

class ProtocolViolation(Exception):
    """Raised when negotiation protocol is violated."""
    pass

class NegotiationSession:
    """Represents an active negotiation session."""

    def __init__(self, session_id: str, job_data: EnhancedJob, candidate_data: EnhancedResume,
                 job_seeker_agent: JobSeekerAgent, employer_agent: EmployerAgent):
        self.session_id = session_id
        self.job_data = job_data
        self.candidate_data = candidate_data

        # Participants
        self.job_seeker_agent = job_seeker_agent
        self.employer_agent = employer_agent
        self.mediator_agent: Optional[MediatorAgent] = None

        # Session state
        self.phase = NegotiationPhase.INITIALIZATION
        self.status = NegotiationStatus.PENDING
        self.created_at = datetime.now()
        self.last_activity = datetime.now()

        # Communication
        self.message_history: List[NegotiationMessage] = []
        self.round_number = 0
        self.max_rounds = 10  # Configurable limit

        # Protocol tracking
        self.expected_responses: Set[str] = set()
        self.timeout_deadline: Optional[datetime] = None
        self.protocol_violations: List[Dict[str, Any]] = []

        # Negotiation state
        self.current_proposal: Optional[Dict[str, Any]] = None
        self.negotiation_points: Dict[str, Any] = {}
        self.deadlock_counter = 0
        self.max_deadlock_attempts = 3

class NegotiationManager:
    """
    Central coordinator for multi-agent negotiations.

    This class orchestrates negotiations between job seekers and employers,
    with optional mediator oversight for bias detection and fairness.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the Negotiation Manager."""
        self.config = config or {}

        # Active sessions
        self.active_sessions: Dict[str, NegotiationSession] = {}
        self.session_queue: deque = deque()

        # Agent registry
        self.registered_agents: Dict[str, BaseAgent] = {}
        self.agent_availability: Dict[str, bool] = {}

        # Mediator pool
        self.mediator_pool: List[MediatorAgent] = []
        self.bias_threshold = self.config.get("bias_intervention_threshold", 0.6)

        # Message routing
        self.message_queue: List[NegotiationMessage] = []
        self.routing_rules: Dict[str, Dict[str, Any]] = {}

        # Performance tracking
        self.session_metrics = {
            "total_sessions": 0,
            "successful_negotiations": 0,
            "failed_negotiations": 0,
            "mediations_triggered": 0,
            "average_session_duration": 0.0,
            "protocol_violations": 0
        }

        # Protocol configuration
        self.protocol_config = {
            "max_session_duration_hours": 24,
            "message_timeout_minutes": 30,
            "max_rounds_per_session": 10,
            "require_mediator_for_bias": True,
            "auto_escalation_enabled": True
        }

        logger.info("NegotiationManager initialized")

    async def start(self) -> None:
        """Start the negotiation manager."""
        logger.info("Starting NegotiationManager")

        # Start background tasks
        asyncio.create_task(self._process_message_queue())
        asyncio.create_task(self._monitor_session_timeouts())
        asyncio.create_task(self._cleanup_expired_sessions())

    async def stop(self) -> None:
        """Stop the negotiation manager and cleanup resources."""
        logger.info("Stopping NegotiationManager")

        # Complete all active sessions
        for session in list(self.active_sessions.values()):
            await self._terminate_session(session.session_id, "system_shutdown")

        self.active_sessions.clear()
        self.registered_agents.clear()

    def register_agent(self, agent: BaseAgent) -> bool:
        """Register an agent with the manager."""
        try:
            self.registered_agents[agent.agent_id] = agent
            self.agent_availability[agent.agent_id] = True

            # Add to mediator pool if it's a mediator
            if isinstance(agent, MediatorAgent):
                self.mediator_pool.append(agent)

            logger.info(f"Registered agent {agent.agent_id} ({agent.agent_type})")
            return True

        except Exception as e:
            logger.error(f"Failed to register agent {agent.agent_id}: {str(e)}")
            return False

    def unregister_agent(self, agent_id: str) -> bool:
        """Unregister an agent from the manager."""
        try:
            if agent_id in self.registered_agents:
                agent = self.registered_agents[agent_id]

                # Remove from mediator pool if applicable
                if isinstance(agent, MediatorAgent):
                    self.mediator_pool = [m for m in self.mediator_pool if m.agent_id != agent_id]

                del self.registered_agents[agent_id]
                del self.agent_availability[agent_id]

                logger.info(f"Unregistered agent {agent_id}")
                return True

            return False

        except Exception as e:
            logger.error(f"Failed to unregister agent {agent_id}: {str(e)}")
            return False

    async def create_negotiation_session(self, job_data: EnhancedJob, candidate_data: EnhancedResume,
                                       job_seeker_agent_id: str, employer_agent_id: str,
                                       require_mediator: bool = True) -> Optional[str]:
        """Create a new negotiation session between specified agents."""

        try:
            # Validate agents exist and are available
            if job_seeker_agent_id not in self.registered_agents:
                logger.error(f"Job seeker agent {job_seeker_agent_id} not registered")
                return None

            if employer_agent_id not in self.registered_agents:
                logger.error(f"Employer agent {employer_agent_id} not registered")
                return None

            if not self.agent_availability.get(job_seeker_agent_id, False):
                logger.error(f"Job seeker agent {job_seeker_agent_id} not available")
                return None

            if not self.agent_availability.get(employer_agent_id, False):
                logger.error(f"Employer agent {employer_agent_id} not available")
                return None

            # Get agents
            job_seeker_agent = self.registered_agents[job_seeker_agent_id]
            employer_agent = self.registered_agents[employer_agent_id]

            # Create session
            session_id = str(uuid.uuid4())
            session = NegotiationSession(
                session_id=session_id,
                job_data=job_data,
                candidate_data=candidate_data,
                job_seeker_agent=job_seeker_agent,
                employer_agent=employer_agent
            )

            # Assign mediator if required or requested
            if require_mediator and self.mediator_pool:
                available_mediator = next((m for m in self.mediator_pool
                                         if m.is_available_for_negotiation()), None)
                if available_mediator:
                    session.mediator_agent = available_mediator
                    await available_mediator.monitor_negotiation(
                        session_id, job_seeker_agent_id, employer_agent_id,
                        job_data, candidate_data
                    )

            # Initialize session participants
            await job_seeker_agent.join_negotiation(session_id, {"job": job_data})
            await employer_agent.join_negotiation(session_id, {"candidate": candidate_data})

            # Register session
            self.active_sessions[session_id] = session
            self.session_metrics["total_sessions"] += 1

            # Update agent availability
            self.agent_availability[job_seeker_agent_id] = False
            self.agent_availability[employer_agent_id] = False

            logger.info(f"Created negotiation session {session_id}")
            return session_id

        except Exception as e:
            logger.error(f"Failed to create negotiation session: {str(e)}")
            return None

    async def send_message(self, message: NegotiationMessage) -> bool:
        """Send a message in a negotiation session."""

        try:
            session_id = message.negotiation_id

            if session_id not in self.active_sessions:
                logger.error(f"Session {session_id} not found")
                return False

            session = self.active_sessions[session_id]

            # Validate message protocol
            if not self._validate_message_protocol(message, session):
                return False

            # Update session state
            session.message_history.append(message)
            session.last_activity = datetime.now()

            # Route message to recipient
            success = await self._route_message(message, session)

            if success:
                # Check for bias if mediator is present
                if session.mediator_agent:
                    bias_result = await session.mediator_agent.analyze_negotiation_message(message)

                    if bias_result and bias_result.confidence >= self.bias_threshold:
                        await self._handle_bias_detection(session, bias_result)

                # Update negotiation phase based on message type
                await self._update_negotiation_phase(session, message)

                # Check for deadlock or completion
                await self._check_session_status(session)

            return success

        except Exception as e:
            logger.error(f"Failed to send message: {str(e)}")
            return False

    def _validate_message_protocol(self, message: NegotiationMessage, session: NegotiationSession) -> bool:
        """Validate that message follows negotiation protocol."""

        # Check if sender is part of the session
        valid_senders = {
            session.job_seeker_agent.agent_id,
            session.employer_agent.agent_id
        }

        if session.mediator_agent:
            valid_senders.add(session.mediator_agent.agent_id)

        if message.sender_id not in valid_senders:
            violation = {
                "type": "invalid_sender",
                "message_id": message.message_id,
                "sender_id": message.sender_id,
                "timestamp": datetime.now()
            }
            session.protocol_violations.append(violation)
            self.session_metrics["protocol_violations"] += 1
            logger.warning(f"Protocol violation: Invalid sender {message.sender_id} in session {session.session_id}")
            return False

        # Check round limits
        if session.round_number >= session.max_rounds:
            logger.warning(f"Session {session.session_id} exceeded max rounds ({session.max_rounds})")
            asyncio.create_task(self._terminate_session(session.session_id, "max_rounds_exceeded"))
            return False

        # Check session timeout
        session_duration = datetime.now() - session.created_at
        max_duration = timedelta(hours=self.protocol_config["max_session_duration_hours"])

        if session_duration > max_duration:
            logger.warning(f"Session {session.session_id} exceeded max duration")
            asyncio.create_task(self._terminate_session(session.session_id, "timeout"))
            return False

        return True

    async def _route_message(self, message: NegotiationMessage, session: NegotiationSession) -> bool:
        """Route message to the appropriate recipient agent."""

        recipient_id = message.recipient_id

        # Find recipient agent
        recipient_agent = None

        if recipient_id == session.job_seeker_agent.agent_id:
            recipient_agent = session.job_seeker_agent
        elif recipient_id == session.employer_agent.agent_id:
            recipient_agent = session.employer_agent
        elif session.mediator_agent and recipient_id == session.mediator_agent.agent_id:
            recipient_agent = session.mediator_agent

        if not recipient_agent:
            logger.error(f"Recipient agent {recipient_id} not found in session {session.session_id}")
            return False

        try:
            # Send message to recipient
            await recipient_agent.receive_message(message)
            return True

        except Exception as e:
            logger.error(f"Failed to route message to {recipient_id}: {str(e)}")
            return False

    async def _update_negotiation_phase(self, session: NegotiationSession, message: NegotiationMessage) -> None:
        """Update negotiation phase based on message content and type."""

        current_phase = session.phase
        message_type = message.message_type

        # Phase transition logic
        if current_phase == NegotiationPhase.INITIALIZATION:
            if message_type == MessageType.PROPOSAL:
                session.phase = NegotiationPhase.PROPOSAL
                session.current_proposal = message.content

        elif current_phase == NegotiationPhase.PROPOSAL:
            if message_type in [MessageType.COUNTER_PROPOSAL, MessageType.CLARIFICATION]:
                session.phase = NegotiationPhase.NEGOTIATION
                session.round_number += 1
            elif message_type == MessageType.ACCEPTANCE:
                session.phase = NegotiationPhase.RESOLUTION
                session.status = NegotiationStatus.AGREEMENT
            elif message_type == MessageType.REJECTION:
                session.phase = NegotiationPhase.RESOLUTION
                session.status = NegotiationStatus.NO_AGREEMENT

        elif current_phase == NegotiationPhase.NEGOTIATION:
            if message_type == MessageType.INTERVENTION:
                session.phase = NegotiationPhase.MEDIATION
            elif message_type == MessageType.ACCEPTANCE:
                session.phase = NegotiationPhase.RESOLUTION
                session.status = NegotiationStatus.AGREEMENT
            elif message_type == MessageType.REJECTION:
                session.phase = NegotiationPhase.RESOLUTION
                session.status = NegotiationStatus.NO_AGREEMENT
            else:
                session.round_number += 1

        # Log phase transitions
        if session.phase != current_phase:
            logger.info(f"Session {session.session_id} transitioned from {current_phase} to {session.phase}")

    async def _check_session_status(self, session: NegotiationSession) -> None:
        """Check if session should be completed or requires intervention."""

        # Check for completion
        if session.status in [NegotiationStatus.AGREEMENT, NegotiationStatus.NO_AGREEMENT]:
            await self._complete_session(session)
            return

        # Check for deadlock (repeated similar messages)
        if len(session.message_history) >= 4:
            recent_messages = session.message_history[-4:]
            if self._detect_deadlock(recent_messages):
                session.deadlock_counter += 1

                if session.deadlock_counter >= session.max_deadlock_attempts:
                    if session.mediator_agent:
                        await self._escalate_to_mediation(session)
                    else:
                        await self._terminate_session(session.session_id, "deadlock")

    def _detect_deadlock(self, messages: List[NegotiationMessage]) -> bool:
        """Detect if messages indicate a negotiation deadlock."""

        if len(messages) < 4:
            return False

        # Simple deadlock detection: alternating rejections/counter-proposals
        # without significant changes in content
        message_types = [msg.message_type for msg in messages]

        # Pattern: repeated counter-proposals or rejections
        counter_proposals = sum(1 for mt in message_types if mt == MessageType.COUNTER_PROPOSAL)
        rejections = sum(1 for mt in message_types if mt == MessageType.REJECTION)

        return (counter_proposals >= 3 or rejections >= 2)

    async def _handle_bias_detection(self, session: NegotiationSession, bias_result: BiasDetectionResult) -> None:
        """Handle detected bias in negotiation."""

        logger.warning(f"Bias detected in session {session.session_id}: {bias_result.bias_type}")

        session.phase = NegotiationPhase.MEDIATION
        self.session_metrics["mediations_triggered"] += 1

        # Bias was already handled by the mediator agent during analyze_negotiation_message
        # Additional escalation logic could go here if needed

    async def _escalate_to_mediation(self, session: NegotiationSession) -> None:
        """Escalate session to mediation due to deadlock."""

        logger.info(f"Escalating session {session.session_id} to mediation")

        if not session.mediator_agent and self.mediator_pool:
            # Assign available mediator
            available_mediator = next((m for m in self.mediator_pool
                                     if m.is_available_for_negotiation()), None)
            if available_mediator:
                session.mediator_agent = available_mediator
                await available_mediator.monitor_negotiation(
                    session.session_id,
                    session.job_seeker_agent.agent_id,
                    session.employer_agent.agent_id,
                    session.job_data,
                    session.candidate_data
                )

        session.phase = NegotiationPhase.MEDIATION
        session.deadlock_counter = 0  # Reset counter

    async def _complete_session(self, session: NegotiationSession) -> None:
        """Complete a negotiation session."""

        session.phase = NegotiationPhase.COMPLETION

        # Update metrics
        if session.status == NegotiationStatus.AGREEMENT:
            self.session_metrics["successful_negotiations"] += 1
        else:
            self.session_metrics["failed_negotiations"] += 1

        # Calculate session duration
        duration = (datetime.now() - session.created_at).total_seconds()

        # Update average duration
        total_completed = (self.session_metrics["successful_negotiations"] +
                          self.session_metrics["failed_negotiations"])
        current_avg = self.session_metrics["average_session_duration"]

        self.session_metrics["average_session_duration"] = (
            (current_avg * (total_completed - 1) + duration) / total_completed
        )

        # Cleanup session
        await self._cleanup_session(session)

        logger.info(f"Completed session {session.session_id} with status {session.status}")

    async def _terminate_session(self, session_id: str, reason: str) -> None:
        """Terminate a session for the given reason."""

        if session_id not in self.active_sessions:
            return

        session = self.active_sessions[session_id]
        session.status = NegotiationStatus.TERMINATED
        session.phase = NegotiationPhase.COMPLETION

        logger.info(f"Terminated session {session_id}: {reason}")

        await self._cleanup_session(session)

    async def _cleanup_session(self, session: NegotiationSession) -> None:
        """Clean up session resources."""

        # Leave negotiation for all participants
        await session.job_seeker_agent.leave_negotiation(session.session_id, "session_completed")
        await session.employer_agent.leave_negotiation(session.session_id, "session_completed")

        if session.mediator_agent:
            # Mediator cleanup is handled internally
            pass

        # Mark agents as available
        self.agent_availability[session.job_seeker_agent.agent_id] = True
        self.agent_availability[session.employer_agent.agent_id] = True

        # Remove from active sessions
        if session.session_id in self.active_sessions:
            del self.active_sessions[session.session_id]

    async def _process_message_queue(self) -> None:
        """Process queued messages continuously."""
        while True:
            try:
                if self.message_queue:
                    message = self.message_queue.pop(0)
                    await self.send_message(message)

                await asyncio.sleep(0.1)  # Small delay to prevent busy waiting

            except Exception as e:
                logger.error(f"Error processing message queue: {str(e)}")

    async def _monitor_session_timeouts(self) -> None:
        """Monitor sessions for timeouts."""
        while True:
            try:
                current_time = datetime.now()
                timeout_threshold = timedelta(minutes=self.protocol_config["message_timeout_minutes"])

                for session in list(self.active_sessions.values()):
                    if current_time - session.last_activity > timeout_threshold:
                        logger.warning(f"Session {session.session_id} timed out")
                        await self._terminate_session(session.session_id, "inactivity_timeout")

                await asyncio.sleep(60)  # Check every minute

            except Exception as e:
                logger.error(f"Error monitoring timeouts: {str(e)}")

    async def _cleanup_expired_sessions(self) -> None:
        """Clean up expired sessions periodically."""
        while True:
            try:
                current_time = datetime.now()
                max_duration = timedelta(hours=self.protocol_config["max_session_duration_hours"])

                for session in list(self.active_sessions.values()):
                    if current_time - session.created_at > max_duration:
                        logger.warning(f"Session {session.session_id} exceeded maximum duration")
                        await self._terminate_session(session.session_id, "max_duration_exceeded")

                await asyncio.sleep(3600)  # Check every hour

            except Exception as e:
                logger.error(f"Error cleaning up sessions: {str(e)}")

    def get_session_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific session."""

        if session_id not in self.active_sessions:
            return None

        session = self.active_sessions[session_id]

        return {
            "session_id": session_id,
            "phase": session.phase.value,
            "status": session.status.value,
            "created_at": session.created_at.isoformat(),
            "last_activity": session.last_activity.isoformat(),
            "round_number": session.round_number,
            "message_count": len(session.message_history),
            "has_mediator": session.mediator_agent is not None,
            "protocol_violations": len(session.protocol_violations),
            "deadlock_counter": session.deadlock_counter,
            "participants": {
                "job_seeker": session.job_seeker_agent.agent_id,
                "employer": session.employer_agent.agent_id,
                "mediator": session.mediator_agent.agent_id if session.mediator_agent else None
            }
        }

    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status and metrics."""

        return {
            "active_sessions": len(self.active_sessions),
            "registered_agents": len(self.registered_agents),
            "available_agents": sum(1 for available in self.agent_availability.values() if available),
            "mediator_pool_size": len(self.mediator_pool),
            "metrics": self.session_metrics.copy(),
            "protocol_config": self.protocol_config.copy(),
            "queue_size": len(self.message_queue)
        }

    def __repr__(self) -> str:
        return f"NegotiationManager(sessions={len(self.active_sessions)}, agents={len(self.registered_agents)})"


# Test and demonstration code
if __name__ == "__main__":
    import logging

    async def test_negotiation_manager():
        """Test the NegotiationManager implementation."""
        status.info("Testing NegotiationManager...")

        # Create manager
        manager = NegotiationManager()
        await manager.start()
        status.success("Created and started NegotiationManager")

        # Create test data
        from src.data.models.schemas import RemoteWorkPolicy, RemoteWorkPreference

        job_data = EnhancedJob(
            job_id="test_job",
            title="Software Engineer",
            company="TestCorp",
            location="Test City",
            required_experience=3,
            required_skills=["Python", "JavaScript"],
            description="Test job",
            salary_range="$70k-100k",
            salary_budget_min=70000,
            salary_budget_max=100000,
            benefits=["health"],
            remote_work_policy=RemoteWorkPolicy.HYBRID,
            company_culture=["innovation"],
            growth_opportunities=["growth"],
            hiring_urgency="normal",
            negotiation_style="standard"
        )

        candidate_data = EnhancedResume(
            resume_id="test_resume",
            name="Test Candidate",
            email="test@email.com",
            location="Test City",
            years_experience=4,
            skills=["Python", "Java"],
            experience_text="Software developer",
            education="BS Computer Science",
            salary_expectation_min=75000,
            salary_expectation_max=95000,
            remote_work_preference=RemoteWorkPreference.PREFERRED,
            cultural_values=["innovation"],
            career_goals="Software engineering",
            negotiation_priorities=["salary", "growth"]
        )

        # Create and register agents
        job_seeker = JobSeekerAgent("jsa_test_001", candidate_data, "balanced")
        employer = EmployerAgent("ea_test_001", job_data)
        mediator = MediatorAgent("mediator_test_001")

        await job_seeker.start()
        await employer.start()
        await mediator.start()

        success = (manager.register_agent(job_seeker) and
                  manager.register_agent(employer) and
                  manager.register_agent(mediator))

        status.success(f"Registered agents: {success}")

        # Create negotiation session
        session_id = await manager.create_negotiation_session(
            job_data, candidate_data, "jsa_test_001", "ea_test_001", require_mediator=True
        )

        if session_id:
            status.success(f"Created negotiation session: {session_id}")

            # Test session info
            session_info = manager.get_session_info(session_id)
            status.info(f"Session info: Phase={session_info['phase']}, Participants={len(session_info['participants'])}")

            # Test system status
            system_status = manager.get_system_status()
            status.info(f"System status: {system_status['active_sessions']} active sessions, {system_status['registered_agents']} agents")

            # Create and send a simple test message directly
            test_message = NegotiationMessage(
                message_id="test_msg_001",
                negotiation_id=session_id,
                sender_id="ea_test_001",
                recipient_id="jsa_test_001",
                sender_type=AgentType.EMPLOYER,
                recipient_type=AgentType.JOB_SEEKER,
                message_type=MessageType.PROPOSAL,
                content={
                    "salary_offer": 80000,
                    "benefits": ["health", "dental"],
                    "start_date": "2024-03-01"
                },
                round_number=1
            )

            success = await manager.send_message(test_message)
            if success:
                status.success("Sent test proposal message")

                # Brief delay for processing
                await asyncio.sleep(0.5)

                # Check updated session info
                updated_info = manager.get_session_info(session_id)
                status.info(f"After message: Phase={updated_info['phase']}, Messages={updated_info['message_count']}")
            else:
                status.error("Failed to send test message")

        # Cleanup
        await job_seeker.stop()
        await employer.stop()
        await mediator.stop()
        await manager.stop()

        status.success("NegotiationManager tests completed successfully!")

    # Run the test
    try:
        asyncio.run(test_negotiation_manager())
    except Exception as e:
        status.error(f"Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()