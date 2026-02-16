"""
Unit Tests for Data Models

This module contains comprehensive unit tests for data models,
legacy schemas, and model validation.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from pydantic import ValidationError
from typing import List, Optional, Dict, Any
from datetime import datetime

from src.data.models.legacy_schemas import (
    Resume, Job, NegotiationMessage, MessageType, AgentType,
    NegotiationSession, Match, MatchResult
)
from tests.conftest import AsyncTestCase


class TestResumeModel:
    """Test cases for Resume model."""

    def test_resume_model_creation(self):
        """Test Resume model creation with valid data."""
        resume_data = {
            "resume_id": "resume_001",
            "name": "John Doe",
            "email": "john@example.com",
            "location": "San Francisco, CA",
            "years_experience": 5,
            "skills": ["Python", "JavaScript", "React"],
            "experience_text": "Senior software engineer with full-stack experience",
            "education": "BS Computer Science",
            "salary_expectation_min": 120000,
            "salary_expectation_max": 160000
        }

        resume = Resume(**resume_data)

        assert resume.resume_id == "resume_001"
        assert resume.name == "John Doe"
        assert resume.email == "john@example.com"
        assert resume.skills == ["Python", "JavaScript", "React"]
        assert resume.years_experience == 5
        assert resume.salary_expectation_min == 120000

    def test_resume_model_validation_errors(self):
        """Test Resume model validation errors."""
        # Missing required fields
        with pytest.raises(ValidationError) as exc_info:
            Resume(resume_id="", name="John Doe")

        errors = exc_info.value.errors()
        assert len(errors) > 0

        # Invalid email format
        with pytest.raises(ValidationError):
            Resume(
                resume_id="resume_001",
                name="John Doe",
                email="invalid-email",
                years_experience=5,
                skills=["Python"]
            )

        # Negative experience
        with pytest.raises(ValidationError):
            Resume(
                resume_id="resume_001",
                name="John Doe",
                email="john@example.com",
                years_experience=-1,
                skills=["Python"]
            )

    def test_resume_salary_validation(self):
        """Test Resume salary range validation."""
        # Valid salary range
        resume = Resume(
            resume_id="resume_001",
            name="John Doe",
            email="john@example.com",
            years_experience=5,
            skills=["Python"],
            salary_expectation_min=100000,
            salary_expectation_max=150000
        )
        assert resume.salary_expectation_min == 100000
        assert resume.salary_expectation_max == 150000

        # Invalid salary range (min > max)
        with pytest.raises(ValidationError):
            Resume(
                resume_id="resume_001",
                name="John Doe",
                email="john@example.com",
                years_experience=5,
                skills=["Python"],
                salary_expectation_min=150000,
                salary_expectation_max=100000
            )

    def test_resume_skills_validation(self):
        """Test Resume skills validation."""
        # Valid skills
        resume = Resume(
            resume_id="resume_001",
            name="John Doe",
            email="john@example.com",
            years_experience=5,
            skills=["Python", "JavaScript", "React"]
        )
        assert len(resume.skills) == 3

        # Empty skills should not be allowed
        with pytest.raises(ValidationError):
            Resume(
                resume_id="resume_001",
                name="John Doe",
                email="john@example.com",
                years_experience=5,
                skills=[]
            )

    def test_resume_optional_fields(self):
        """Test Resume with optional fields."""
        # Minimal resume
        resume = Resume(
            resume_id="resume_001",
            name="John Doe",
            email="john@example.com",
            years_experience=5,
            skills=["Python"]
        )

        # Optional fields should have default values
        assert resume.location is None or resume.location == ""
        assert resume.experience_text is None or resume.experience_text == ""
        assert resume.education is None or resume.education == ""
        assert resume.salary_expectation_min is None
        assert resume.salary_expectation_max is None

    def test_resume_serialization(self):
        """Test Resume serialization and deserialization."""
        resume_data = {
            "resume_id": "resume_001",
            "name": "John Doe",
            "email": "john@example.com",
            "years_experience": 5,
            "skills": ["Python", "JavaScript"]
        }

        resume = Resume(**resume_data)

        # Test dict conversion
        resume_dict = resume.dict()
        assert resume_dict["resume_id"] == "resume_001"
        assert resume_dict["skills"] == ["Python", "JavaScript"]

        # Test JSON serialization
        resume_json = resume.json()
        assert isinstance(resume_json, str)
        assert "resume_001" in resume_json


class TestJobModel:
    """Test cases for Job model."""

    def test_job_model_creation(self):
        """Test Job model creation with valid data."""
        job_data = {
            "job_id": "job_001",
            "title": "Senior Software Engineer",
            "company": "TechCorp Inc.",
            "location": "San Francisco, CA",
            "description": "Looking for an experienced software engineer",
            "required_skills": ["Python", "React", "AWS"],
            "experience_required": 4,
            "salary_range_min": 130000,
            "salary_range_max": 170000
        }

        job = Job(**job_data)

        assert job.job_id == "job_001"
        assert job.title == "Senior Software Engineer"
        assert job.company == "TechCorp Inc."
        assert job.required_skills == ["Python", "React", "AWS"]
        assert job.experience_required == 4
        assert job.salary_range_min == 130000

    def test_job_model_validation_errors(self):
        """Test Job model validation errors."""
        # Missing required fields
        with pytest.raises(ValidationError):
            Job(job_id="", title="Engineer")

        # Invalid salary range
        with pytest.raises(ValidationError):
            Job(
                job_id="job_001",
                title="Engineer",
                company="TechCorp",
                required_skills=["Python"],
                experience_required=3,
                salary_range_min=150000,
                salary_range_max=100000  # Max < Min
            )

        # Negative experience requirement
        with pytest.raises(ValidationError):
            Job(
                job_id="job_001",
                title="Engineer",
                company="TechCorp",
                required_skills=["Python"],
                experience_required=-1
            )

    def test_job_required_skills_validation(self):
        """Test Job required skills validation."""
        # Valid skills
        job = Job(
            job_id="job_001",
            title="Engineer",
            company="TechCorp",
            required_skills=["Python", "React"],
            experience_required=3
        )
        assert len(job.required_skills) == 2

        # Empty required skills should not be allowed
        with pytest.raises(ValidationError):
            Job(
                job_id="job_001",
                title="Engineer",
                company="TechCorp",
                required_skills=[],
                experience_required=3
            )

    def test_job_optional_fields(self):
        """Test Job with optional fields."""
        # Minimal job
        job = Job(
            job_id="job_001",
            title="Engineer",
            company="TechCorp",
            required_skills=["Python"],
            experience_required=3
        )

        # Optional fields should have default values
        assert job.location is None or job.location == ""
        assert job.description is None or job.description == ""
        assert job.salary_range_min is None
        assert job.salary_range_max is None


class TestNegotiationMessage:
    """Test cases for NegotiationMessage model."""

    def test_negotiation_message_creation(self):
        """Test NegotiationMessage creation."""
        message_data = {
            "message_id": "msg_001",
            "negotiation_id": "neg_001",
            "sender_id": "sender_001",
            "recipient_id": "recipient_001",
            "sender_type": AgentType.EMPLOYER,
            "recipient_type": AgentType.JOB_SEEKER,
            "message_type": MessageType.PROPOSAL,
            "content": {"salary_offer": 150000, "benefits": ["health", "dental"]},
            "round_number": 1
        }

        message = NegotiationMessage(**message_data)

        assert message.message_id == "msg_001"
        assert message.sender_type == AgentType.EMPLOYER
        assert message.message_type == MessageType.PROPOSAL
        assert message.content["salary_offer"] == 150000
        assert message.round_number == 1

    def test_message_type_enum(self):
        """Test MessageType enum values."""
        assert MessageType.PROPOSAL == "proposal"
        assert MessageType.COUNTER_PROPOSAL == "counter_proposal"
        assert MessageType.ACCEPTANCE == "acceptance"
        assert MessageType.REJECTION == "rejection"
        assert MessageType.INFORMATION_REQUEST == "information_request"
        assert MessageType.CLARIFICATION == "clarification"

    def test_agent_type_enum(self):
        """Test AgentType enum values."""
        assert AgentType.EMPLOYER == "employer"
        assert AgentType.JOB_SEEKER == "job_seeker"
        assert AgentType.SYSTEM == "system"

    def test_negotiation_message_validation(self):
        """Test NegotiationMessage validation."""
        # Invalid message type
        with pytest.raises(ValidationError):
            NegotiationMessage(
                message_id="msg_001",
                negotiation_id="neg_001",
                sender_id="sender_001",
                recipient_id="recipient_001",
                sender_type="invalid_type",  # Invalid enum value
                recipient_type=AgentType.JOB_SEEKER,
                message_type=MessageType.PROPOSAL,
                content={},
                round_number=1
            )

        # Missing required fields
        with pytest.raises(ValidationError):
            NegotiationMessage(
                message_id="",  # Empty message ID
                negotiation_id="neg_001"
            )

    def test_negotiation_message_timestamp(self):
        """Test NegotiationMessage timestamp handling."""
        message = NegotiationMessage(
            message_id="msg_001",
            negotiation_id="neg_001",
            sender_id="sender_001",
            recipient_id="recipient_001",
            sender_type=AgentType.EMPLOYER,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.PROPOSAL,
            content={},
            round_number=1
        )

        # Should have timestamp set automatically
        assert message.timestamp is not None
        assert isinstance(message.timestamp, datetime)


class TestNegotiationSession:
    """Test cases for NegotiationSession model."""

    def test_negotiation_session_creation(self):
        """Test NegotiationSession creation."""
        session_data = {
            "session_id": "session_001",
            "resume_id": "resume_001",
            "job_id": "job_001",
            "employer_id": "emp_001",
            "job_seeker_id": "js_001",
            "status": "active",
            "current_round": 1,
            "max_rounds": 10
        }

        session = NegotiationSession(**session_data)

        assert session.session_id == "session_001"
        assert session.resume_id == "resume_001"
        assert session.job_id == "job_001"
        assert session.status == "active"
        assert session.current_round == 1

    def test_negotiation_session_validation(self):
        """Test NegotiationSession validation."""
        # Invalid round numbers
        with pytest.raises(ValidationError):
            NegotiationSession(
                session_id="session_001",
                resume_id="resume_001",
                job_id="job_001",
                employer_id="emp_001",
                job_seeker_id="js_001",
                status="active",
                current_round=0,  # Invalid round number
                max_rounds=10
            )

        # Current round > max rounds
        with pytest.raises(ValidationError):
            NegotiationSession(
                session_id="session_001",
                resume_id="resume_001",
                job_id="job_001",
                employer_id="emp_001",
                job_seeker_id="js_001",
                status="active",
                current_round=15,
                max_rounds=10  # Current > Max
            )

    def test_negotiation_session_status_validation(self):
        """Test NegotiationSession status validation."""
        valid_statuses = ["pending", "active", "completed", "cancelled"]

        for status in valid_statuses:
            session = NegotiationSession(
                session_id="session_001",
                resume_id="resume_001",
                job_id="job_001",
                employer_id="emp_001",
                job_seeker_id="js_001",
                status=status,
                current_round=1,
                max_rounds=10
            )
            assert session.status == status

        # Invalid status
        with pytest.raises(ValidationError):
            NegotiationSession(
                session_id="session_001",
                resume_id="resume_001",
                job_id="job_001",
                employer_id="emp_001",
                job_seeker_id="js_001",
                status="invalid_status",
                current_round=1,
                max_rounds=10
            )


class TestMatchModel:
    """Test cases for Match model."""

    def test_match_creation(self):
        """Test Match model creation."""
        match_data = {
            "match_id": "match_001",
            "resume_id": "resume_001",
            "job_id": "job_001",
            "match_score": 0.85,
            "scoring_profile": "balanced"
        }

        match = Match(**match_data)

        assert match.match_id == "match_001"
        assert match.resume_id == "resume_001"
        assert match.job_id == "job_001"
        assert match.match_score == 0.85
        assert match.scoring_profile == "balanced"

    def test_match_score_validation(self):
        """Test Match score validation."""
        # Valid score range (0.0 to 1.0)
        match = Match(
            match_id="match_001",
            resume_id="resume_001",
            job_id="job_001",
            match_score=0.75,
            scoring_profile="balanced"
        )
        assert match.match_score == 0.75

        # Invalid score (> 1.0)
        with pytest.raises(ValidationError):
            Match(
                match_id="match_001",
                resume_id="resume_001",
                job_id="job_001",
                match_score=1.5,  # Invalid score
                scoring_profile="balanced"
            )

        # Invalid score (< 0.0)
        with pytest.raises(ValidationError):
            Match(
                match_id="match_001",
                resume_id="resume_001",
                job_id="job_001",
                match_score=-0.1,  # Invalid score
                scoring_profile="balanced"
            )

    def test_match_breakdown_validation(self):
        """Test Match breakdown validation."""
        breakdown = {
            "skills_score": 0.9,
            "experience_score": 0.8,
            "location_score": 1.0,
            "salary_score": 0.7
        }

        match = Match(
            match_id="match_001",
            resume_id="resume_001",
            job_id="job_001",
            match_score=0.85,
            scoring_profile="balanced",
            breakdown=breakdown
        )

        assert match.breakdown["skills_score"] == 0.9
        assert match.breakdown["experience_score"] == 0.8


class TestMatchResult:
    """Test cases for MatchResult model."""

    def test_match_result_creation(self):
        """Test MatchResult creation."""
        result_data = {
            "result_id": "result_001",
            "match_id": "match_001",
            "status": "completed",
            "confidence_score": 0.92,
            "recommendations": ["Consider salary negotiation", "Skills alignment is excellent"]
        }

        result = MatchResult(**result_data)

        assert result.result_id == "result_001"
        assert result.match_id == "match_001"
        assert result.status == "completed"
        assert result.confidence_score == 0.92
        assert len(result.recommendations) == 2

    def test_match_result_validation(self):
        """Test MatchResult validation."""
        # Invalid confidence score
        with pytest.raises(ValidationError):
            MatchResult(
                result_id="result_001",
                match_id="match_001",
                status="completed",
                confidence_score=1.5  # Invalid confidence score
            )

        # Invalid status
        with pytest.raises(ValidationError):
            MatchResult(
                result_id="result_001",
                match_id="match_001",
                status="invalid_status",  # Invalid status
                confidence_score=0.9
            )


class TestModelIntegration:
    """Integration tests for model interactions."""

    def test_resume_job_match_workflow(self):
        """Test complete resume-job matching workflow."""
        # Create resume
        resume = Resume(
            resume_id="resume_001",
            name="John Doe",
            email="john@example.com",
            years_experience=5,
            skills=["Python", "JavaScript", "React"],
            location="San Francisco, CA",
            salary_expectation_min=120000,
            salary_expectation_max=160000
        )

        # Create job
        job = Job(
            job_id="job_001",
            title="Senior Software Engineer",
            company="TechCorp",
            required_skills=["Python", "React", "AWS"],
            experience_required=4,
            location="San Francisco, CA",
            salary_range_min=130000,
            salary_range_max=170000
        )

        # Create match
        match = Match(
            match_id="match_001",
            resume_id=resume.resume_id,
            job_id=job.job_id,
            match_score=0.85,
            scoring_profile="balanced",
            breakdown={
                "skills_score": 0.9,
                "experience_score": 0.8,
                "location_score": 1.0,
                "salary_score": 0.8
            }
        )

        # Create match result
        result = MatchResult(
            result_id="result_001",
            match_id=match.match_id,
            status="completed",
            confidence_score=0.92,
            recommendations=["Excellent match", "Consider discussing AWS experience"]
        )

        # Verify relationships
        assert match.resume_id == resume.resume_id
        assert match.job_id == job.job_id
        assert result.match_id == match.match_id

    def test_negotiation_workflow(self):
        """Test negotiation workflow with models."""
        # Create negotiation session
        session = NegotiationSession(
            session_id="session_001",
            resume_id="resume_001",
            job_id="job_001",
            employer_id="emp_001",
            job_seeker_id="js_001",
            status="active",
            current_round=1,
            max_rounds=5
        )

        # Create initial proposal message
        proposal = NegotiationMessage(
            message_id="msg_001",
            negotiation_id=session.session_id,
            sender_id="emp_001",
            recipient_id="js_001",
            sender_type=AgentType.EMPLOYER,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.PROPOSAL,
            content={"salary_offer": 150000, "benefits": ["health", "dental"]},
            round_number=1
        )

        # Create counter-proposal
        counter_proposal = NegotiationMessage(
            message_id="msg_002",
            negotiation_id=session.session_id,
            sender_id="js_001",
            recipient_id="emp_001",
            sender_type=AgentType.JOB_SEEKER,
            recipient_type=AgentType.EMPLOYER,
            message_type=MessageType.COUNTER_PROPOSAL,
            content={"salary_counter": 160000, "additional_benefits": ["401k"]},
            round_number=2
        )

        # Verify workflow integrity
        assert proposal.negotiation_id == session.session_id
        assert counter_proposal.negotiation_id == session.session_id
        assert counter_proposal.round_number > proposal.round_number

    def test_model_serialization_integration(self):
        """Test model serialization and deserialization."""
        # Create complex resume
        resume = Resume(
            resume_id="resume_001",
            name="John Doe",
            email="john@example.com",
            years_experience=5,
            skills=["Python", "JavaScript", "React"],
            location="San Francisco, CA"
        )

        # Serialize to dict
        resume_dict = resume.dict()

        # Create new resume from dict
        resume_copy = Resume(**resume_dict)

        # Verify equality
        assert resume_copy.resume_id == resume.resume_id
        assert resume_copy.name == resume.name
        assert resume_copy.skills == resume.skills

        # Test JSON serialization
        resume_json = resume.json()
        assert isinstance(resume_json, str)
        assert "resume_001" in resume_json


# Performance tests
@pytest.mark.performance
class TestModelPerformance:
    """Performance tests for data models."""

    def test_model_creation_performance(self):
        """Test model creation performance."""
        import time

        start_time = time.time()

        # Create many resume instances
        for i in range(1000):
            resume = Resume(
                resume_id=f"resume_{i}",
                name=f"User {i}",
                email=f"user{i}@example.com",
                years_experience=i % 20,
                skills=["Python", "JavaScript"]
            )

        end_time = time.time()
        total_time = end_time - start_time

        # Should create 1000 resumes in less than 1 second
        assert total_time < 1.0, f"Model creation too slow: {total_time:.3f}s"

    def test_model_validation_performance(self):
        """Test model validation performance."""
        import time

        # Create base data
        base_data = {
            "resume_id": "resume_test",
            "name": "John Doe",
            "email": "john@example.com",
            "years_experience": 5,
            "skills": ["Python", "JavaScript"]
        }

        start_time = time.time()

        # Validate many instances
        for i in range(500):
            data = base_data.copy()
            data["resume_id"] = f"resume_{i}"
            data["email"] = f"user{i}@example.com"

            try:
                resume = Resume(**data)
            except ValidationError:
                pass

        end_time = time.time()
        total_time = end_time - start_time

        # Should validate 500 instances in less than 1 second
        assert total_time < 1.0, f"Model validation too slow: {total_time:.3f}s"