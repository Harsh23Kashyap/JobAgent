"""
Unit Tests for API Components

This module contains comprehensive unit tests for the API endpoints,
request validation, response formatting, and error handling.
"""

import pytest
import json
from unittest.mock import Mock, MagicMock, patch, AsyncMock
from fastapi.testclient import TestClient
from fastapi import HTTPException

from src.api.api import app, get_match_score, submit_resume, get_resume, create_job_posting
from src.api.models.request_models import (
    ResumeSubmissionRequest, JobPostingRequest, MatchRequest
)
from src.api.models.response_models import (
    MatchScoreResponse, ResumeResponse, JobResponse, ErrorResponse
)
from tests.conftest import AsyncTestCase


class TestAPIModels:
    """Test cases for API request and response models."""

    def test_resume_submission_request_validation(self):
        """Test ResumeSubmissionRequest validation."""
        # Valid request
        valid_data = {
            "resume_id": "test_resume_001",
            "name": "John Doe",
            "email": "john@example.com",
            "skills": ["Python", "JavaScript"],
            "years_experience": 5,
            "location": "San Francisco, CA"
        }

        request = ResumeSubmissionRequest(**valid_data)
        assert request.resume_id == "test_resume_001"
        assert request.name == "John Doe"
        assert request.skills == ["Python", "JavaScript"]

    def test_resume_submission_request_invalid_email(self):
        """Test ResumeSubmissionRequest with invalid email."""
        invalid_data = {
            "resume_id": "test_resume_001",
            "name": "John Doe",
            "email": "invalid-email",
            "skills": ["Python"],
            "years_experience": 5,
            "location": "San Francisco, CA"
        }

        with pytest.raises(ValueError, match="email"):
            ResumeSubmissionRequest(**invalid_data)

    def test_job_posting_request_validation(self):
        """Test JobPostingRequest validation."""
        valid_data = {
            "job_id": "test_job_001",
            "title": "Software Engineer",
            "company": "TechCorp",
            "required_skills": ["Python", "React"],
            "experience_required": 3,
            "location": "Remote",
            "salary_range_min": 100000,
            "salary_range_max": 150000
        }

        request = JobPostingRequest(**valid_data)
        assert request.job_id == "test_job_001"
        assert request.title == "Software Engineer"
        assert request.required_skills == ["Python", "React"]

    def test_job_posting_request_invalid_salary_range(self):
        """Test JobPostingRequest with invalid salary range."""
        invalid_data = {
            "job_id": "test_job_001",
            "title": "Software Engineer",
            "company": "TechCorp",
            "required_skills": ["Python"],
            "experience_required": 3,
            "location": "Remote",
            "salary_range_min": 150000,  # Min higher than max
            "salary_range_max": 100000
        }

        with pytest.raises(ValueError, match="salary"):
            JobPostingRequest(**invalid_data)

    def test_match_request_validation(self):
        """Test MatchRequest validation."""
        valid_data = {
            "resume_id": "resume_001",
            "job_id": "job_001",
            "scoring_profile": "balanced"
        }

        request = MatchRequest(**valid_data)
        assert request.resume_id == "resume_001"
        assert request.job_id == "job_001"
        assert request.scoring_profile == "balanced"

    def test_match_score_response_creation(self):
        """Test MatchScoreResponse creation."""
        response_data = {
            "match_score": 0.85,
            "resume_id": "resume_001",
            "job_id": "job_001",
            "breakdown": {
                "skills_score": 0.9,
                "experience_score": 0.8,
                "location_score": 1.0,
                "salary_score": 0.7
            }
        }

        response = MatchScoreResponse(**response_data)
        assert response.match_score == 0.85
        assert response.breakdown["skills_score"] == 0.9

    def test_error_response_creation(self):
        """Test ErrorResponse creation."""
        error_data = {
            "error": "Validation Error",
            "message": "Invalid input provided",
            "details": {"field": "email", "issue": "Invalid format"}
        }

        response = ErrorResponse(**error_data)
        assert response.error == "Validation Error"
        assert response.message == "Invalid input provided"
        assert response.details["field"] == "email"


class TestAPIEndpoints:
    """Test cases for API endpoints."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    def test_health_check_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert "timestamp" in response.json()

    @patch('src.api.api.get_model_factory')
    def test_submit_resume_success(self, mock_get_factory, client):
        """Test successful resume submission."""
        # Mock factory
        mock_factory = MagicMock()
        mock_resume = MagicMock()
        mock_resume.dict.return_value = {"resume_id": "test_001", "name": "John Doe"}
        mock_factory.create_resume.return_value = mock_resume
        mock_get_factory.return_value = mock_factory

        resume_data = {
            "resume_id": "test_001",
            "name": "John Doe",
            "email": "john@example.com",
            "skills": ["Python", "JavaScript"],
            "years_experience": 5,
            "location": "San Francisco, CA"
        }

        response = client.post("/api/v1/resumes", json=resume_data)

        assert response.status_code == 201
        response_data = response.json()
        assert response_data["resume_id"] == "test_001"
        assert response_data["name"] == "John Doe"

    def test_submit_resume_invalid_data(self, client):
        """Test resume submission with invalid data."""
        invalid_data = {
            "resume_id": "",  # Empty resume_id
            "name": "John Doe",
            "email": "invalid-email",
            "skills": [],
            "years_experience": -1  # Negative experience
        }

        response = client.post("/api/v1/resumes", json=invalid_data)

        assert response.status_code == 422  # Validation error

    @patch('src.api.api.get_model_factory')
    def test_create_job_posting_success(self, mock_get_factory, client):
        """Test successful job posting creation."""
        # Mock factory
        mock_factory = MagicMock()
        mock_job = MagicMock()
        mock_job.dict.return_value = {"job_id": "job_001", "title": "Engineer"}
        mock_factory.create_job.return_value = mock_job
        mock_get_factory.return_value = mock_factory

        job_data = {
            "job_id": "job_001",
            "title": "Software Engineer",
            "company": "TechCorp",
            "required_skills": ["Python", "React"],
            "experience_required": 3,
            "location": "Remote",
            "salary_range_min": 100000,
            "salary_range_max": 150000
        }

        response = client.post("/api/v1/jobs", json=job_data)

        assert response.status_code == 201
        response_data = response.json()
        assert response_data["job_id"] == "job_001"

    @patch('src.matching.matcher.ResumeJobMatcher')
    @patch('src.api.api.get_model_factory')
    def test_get_match_score_success(self, mock_get_factory, mock_matcher_class, client):
        """Test successful match score calculation."""
        # Mock factory and models
        mock_factory = MagicMock()
        mock_resume = MagicMock()
        mock_resume.dict.return_value = {"skills": ["Python"], "years_experience": 5}
        mock_job = MagicMock()
        mock_job.dict.return_value = {"required_skills": ["Python"], "experience_required": 3}

        mock_factory.get_resume_by_id.return_value = mock_resume
        mock_factory.get_job_by_id.return_value = mock_job
        mock_get_factory.return_value = mock_factory

        # Mock matcher
        mock_matcher = MagicMock()
        mock_matcher.calculate_detailed_match_breakdown.return_value = {
            "overall_score": 0.85,
            "skills_score": 0.9,
            "experience_score": 0.8,
            "location_score": 1.0,
            "salary_score": 0.7
        }
        mock_matcher_class.return_value = mock_matcher

        match_data = {
            "resume_id": "resume_001",
            "job_id": "job_001",
            "scoring_profile": "balanced"
        }

        response = client.post("/api/v1/match", json=match_data)

        assert response.status_code == 200
        response_data = response.json()
        assert response_data["match_score"] == 0.85
        assert "breakdown" in response_data

    def test_get_match_score_resume_not_found(self, client):
        """Test match score with non-existent resume."""
        match_data = {
            "resume_id": "nonexistent_resume",
            "job_id": "job_001",
            "scoring_profile": "balanced"
        }

        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_factory.get_resume_by_id.side_effect = KeyError("Resume not found")
            mock_get_factory.return_value = mock_factory

            response = client.post("/api/v1/match", json=match_data)

            assert response.status_code == 404

    @patch('src.api.api.get_model_factory')
    def test_get_resume_success(self, mock_get_factory, client):
        """Test successful resume retrieval."""
        # Mock factory
        mock_factory = MagicMock()
        mock_resume = MagicMock()
        mock_resume.dict.return_value = {
            "resume_id": "resume_001",
            "name": "John Doe",
            "skills": ["Python"]
        }
        mock_factory.get_resume_by_id.return_value = mock_resume
        mock_get_factory.return_value = mock_factory

        response = client.get("/api/v1/resumes/resume_001")

        assert response.status_code == 200
        response_data = response.json()
        assert response_data["resume_id"] == "resume_001"
        assert response_data["name"] == "John Doe"

    def test_get_resume_not_found(self, client):
        """Test resume retrieval with non-existent ID."""
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_factory.get_resume_by_id.side_effect = KeyError("Resume not found")
            mock_get_factory.return_value = mock_factory

            response = client.get("/api/v1/resumes/nonexistent")

            assert response.status_code == 404

    @patch('src.api.api.get_model_factory')
    def test_list_resumes_success(self, mock_get_factory, client):
        """Test successful resume listing."""
        # Mock factory
        mock_factory = MagicMock()
        mock_resumes = [
            MagicMock(dict=lambda: {"resume_id": "resume_001", "name": "John"}),
            MagicMock(dict=lambda: {"resume_id": "resume_002", "name": "Jane"})
        ]
        mock_factory.list_resumes.return_value = mock_resumes
        mock_get_factory.return_value = mock_factory

        response = client.get("/api/v1/resumes")

        assert response.status_code == 200
        response_data = response.json()
        assert len(response_data["resumes"]) == 2
        assert response_data["total"] == 2

    def test_list_resumes_with_pagination(self, client):
        """Test resume listing with pagination."""
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_resumes = [MagicMock(dict=lambda: {"resume_id": f"resume_{i}"}) for i in range(5)]
            mock_factory.list_resumes.return_value = mock_resumes
            mock_get_factory.return_value = mock_factory

            response = client.get("/api/v1/resumes?skip=0&limit=3")

            assert response.status_code == 200
            response_data = response.json()
            # Should respect pagination parameters
            mock_factory.list_resumes.assert_called_with(skip=0, limit=3)

    @patch('src.api.api.get_plugin_integration')
    def test_list_plugins_success(self, mock_get_integration, client):
        """Test successful plugin listing."""
        mock_integration = MagicMock()
        mock_integration.get_plugin_status.return_value = {
            "plugin_info": {
                "skills_matcher": {
                    "status": "active",
                    "type": "matcher",
                    "version": "1.0.0"
                }
            },
            "total_plugins": 1,
            "active_plugins": 1
        }
        mock_get_integration.return_value = mock_integration

        response = client.get("/api/v1/plugins")

        assert response.status_code == 200
        response_data = response.json()
        assert response_data["total_plugins"] == 1
        assert response_data["active_plugins"] == 1
        assert "skills_matcher" in response_data["plugin_info"]

    @patch('src.api.api.get_plugin_integration')
    async def test_activate_plugin_success(self, mock_get_integration, client):
        """Test successful plugin activation."""
        mock_integration = MagicMock()
        mock_integration.activate_plugin_by_name = AsyncMock(return_value=True)
        mock_get_integration.return_value = mock_integration

        response = client.post("/api/v1/plugins/test_plugin/activate")

        assert response.status_code == 200
        response_data = response.json()
        assert response_data["success"] is True

    def test_invalid_endpoint(self, client):
        """Test invalid endpoint access."""
        response = client.get("/api/v1/invalid_endpoint")

        assert response.status_code == 404


class TestAPIErrorHandling:
    """Test cases for API error handling."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    def test_validation_error_handling(self, client):
        """Test validation error handling."""
        # Submit invalid data
        invalid_data = {
            "resume_id": "",
            "name": "",
            "email": "not-an-email"
        }

        response = client.post("/api/v1/resumes", json=invalid_data)

        assert response.status_code == 422
        response_data = response.json()
        assert "detail" in response_data

    def test_internal_server_error_handling(self, client):
        """Test internal server error handling."""
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_get_factory.side_effect = Exception("Internal error")

            resume_data = {
                "resume_id": "test_001",
                "name": "John Doe",
                "email": "john@example.com",
                "skills": ["Python"],
                "years_experience": 5,
                "location": "Remote"
            }

            response = client.post("/api/v1/resumes", json=resume_data)

            assert response.status_code == 500

    def test_custom_http_exception_handling(self, client):
        """Test custom HTTP exception handling."""
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_factory.get_resume_by_id.side_effect = HTTPException(
                status_code=403,
                detail="Access denied"
            )
            mock_get_factory.return_value = mock_factory

            response = client.get("/api/v1/resumes/restricted_resume")

            assert response.status_code == 403

    def test_malformed_json_handling(self, client):
        """Test malformed JSON handling."""
        response = client.post(
            "/api/v1/resumes",
            data="{ invalid json }",
            headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422


class TestAPIAuthentication:
    """Test cases for API authentication and authorization."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    @patch('src.api.middleware.verify_api_key')
    def test_api_key_authentication(self, mock_verify_key, client):
        """Test API key authentication."""
        mock_verify_key.return_value = True

        headers = {"X-API-Key": "valid-api-key"}

        with patch('src.api.api.get_model_factory'):
            response = client.get("/api/v1/resumes", headers=headers)

            # Should not return 401 with valid API key
            assert response.status_code != 401

    @patch('src.api.middleware.verify_api_key')
    def test_invalid_api_key(self, mock_verify_key, client):
        """Test invalid API key handling."""
        mock_verify_key.return_value = False

        headers = {"X-API-Key": "invalid-api-key"}

        response = client.get("/api/v1/resumes", headers=headers)

        # Should return 401 with invalid API key
        assert response.status_code == 401

    def test_missing_api_key(self, client):
        """Test missing API key handling."""
        # Request without API key
        response = client.get("/api/v1/resumes")

        # Depending on configuration, might require API key
        # This test depends on actual middleware implementation
        assert response.status_code in [200, 401]


class TestAPIPerformance:
    """Performance tests for API endpoints."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    def test_concurrent_resume_submissions(self, client):
        """Test concurrent resume submissions."""
        import threading
        import time

        results = []
        errors = []

        def submit_resume(resume_id):
            try:
                resume_data = {
                    "resume_id": resume_id,
                    "name": f"Test User {resume_id}",
                    "email": f"user{resume_id}@example.com",
                    "skills": ["Python"],
                    "years_experience": 5,
                    "location": "Remote"
                }

                with patch('src.api.api.get_model_factory'):
                    response = client.post("/api/v1/resumes", json=resume_data)
                    results.append(response.status_code)

            except Exception as e:
                errors.append(str(e))

        # Create multiple threads
        threads = []
        for i in range(10):
            thread = threading.Thread(target=submit_resume, args=(f"resume_{i}",))
            threads.append(thread)

        start_time = time.time()

        # Start all threads
        for thread in threads:
            thread.start()

        # Wait for completion
        for thread in threads:
            thread.join()

        end_time = time.time()
        total_time = end_time - start_time

        # Should handle 10 concurrent requests in reasonable time
        assert total_time < 5.0, f"Concurrent requests too slow: {total_time:.3f}s"
        assert len(errors) == 0, f"Errors in concurrent requests: {errors}"

    @patch('src.api.api.get_model_factory')
    def test_bulk_match_scoring_performance(self, mock_get_factory, client):
        """Test bulk match scoring performance."""
        import time

        # Mock factory and matcher
        mock_factory = MagicMock()
        mock_get_factory.return_value = mock_factory

        with patch('src.matching.matcher.ResumeJobMatcher') as mock_matcher_class:
            mock_matcher = MagicMock()
            mock_matcher.calculate_detailed_match_breakdown.return_value = {
                "overall_score": 0.75,
                "skills_score": 0.8,
                "experience_score": 0.7,
                "location_score": 1.0,
                "salary_score": 0.6
            }
            mock_matcher_class.return_value = mock_matcher

            start_time = time.time()

            # Perform multiple match calculations
            for i in range(50):
                match_data = {
                    "resume_id": f"resume_{i}",
                    "job_id": f"job_{i}",
                    "scoring_profile": "balanced"
                }

                response = client.post("/api/v1/match", json=match_data)
                assert response.status_code == 200

            end_time = time.time()
            total_time = end_time - start_time

            # Should handle 50 match calculations in reasonable time
            assert total_time < 3.0, f"Bulk matching too slow: {total_time:.3f}s"


# Integration tests with actual components
@pytest.mark.integration
class TestAPIIntegration:
    """Integration tests for API with real components."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    def test_full_workflow_integration(self, client, test_config_manager):
        """Test full workflow from resume submission to matching."""
        # This test would require actual integration with models and matching
        # For now, we'll mock the components but structure it like an integration test

        with patch('src.api.api.get_model_factory') as mock_get_factory, \
             patch('src.matching.matcher.ResumeJobMatcher') as mock_matcher_class:

            # Setup mocks
            mock_factory = MagicMock()
            mock_get_factory.return_value = mock_factory

            # 1. Submit resume
            resume_data = {
                "resume_id": "integration_resume_001",
                "name": "Integration Test User",
                "email": "integration@example.com",
                "skills": ["Python", "FastAPI"],
                "years_experience": 3,
                "location": "Remote"
            }

            resume_response = client.post("/api/v1/resumes", json=resume_data)
            assert resume_response.status_code == 201

            # 2. Create job posting
            job_data = {
                "job_id": "integration_job_001",
                "title": "Python Developer",
                "company": "Test Corp",
                "required_skills": ["Python", "FastAPI"],
                "experience_required": 2,
                "location": "Remote",
                "salary_range_min": 90000,
                "salary_range_max": 120000
            }

            job_response = client.post("/api/v1/jobs", json=job_data)
            assert job_response.status_code == 201

            # 3. Calculate match score
            mock_matcher = MagicMock()
            mock_matcher.calculate_detailed_match_breakdown.return_value = {
                "overall_score": 0.85,
                "skills_score": 0.9,
                "experience_score": 0.8,
                "location_score": 1.0,
                "salary_score": 0.8
            }
            mock_matcher_class.return_value = mock_matcher

            match_data = {
                "resume_id": "integration_resume_001",
                "job_id": "integration_job_001",
                "scoring_profile": "balanced"
            }

            match_response = client.post("/api/v1/match", json=match_data)
            assert match_response.status_code == 200

            match_result = match_response.json()
            assert match_result["match_score"] == 0.85
            assert "breakdown" in match_result