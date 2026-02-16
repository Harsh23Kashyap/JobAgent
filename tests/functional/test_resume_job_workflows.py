"""
Functional Tests for Resume-Job Matching Workflows

This module contains functional tests that verify complete user scenarios
and business requirements from an end-user perspective.
"""

import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from src.api.api import app
from tests.conftest import AsyncTestCase


@pytest.mark.functional
class TestResumeManagementWorkflow:
    """Functional tests for resume management workflows."""

    @pytest.fixture
    def client(self):
        """Create test client for functional testing."""
        return TestClient(app)

    def test_complete_resume_lifecycle(self, client):
        """Test complete resume lifecycle: create, retrieve, update, list."""
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            # Setup mock factory
            mock_factory = MagicMock()
            mock_get_factory.return_value = mock_factory

            # Mock resume creation
            mock_resume = MagicMock()
            mock_resume.dict.return_value = {
                "resume_id": "func_resume_001",
                "name": "Alice Johnson",
                "email": "alice.johnson@example.com",
                "skills": ["Python", "Django", "React"],
                "years_experience": 5,
                "location": "San Francisco, CA",
                "salary_expectation_min": 120000,
                "salary_expectation_max": 150000
            }
            mock_factory.create_resume.return_value = mock_resume

            # Step 1: Create resume
            resume_data = {
                "resume_id": "func_resume_001",
                "name": "Alice Johnson",
                "email": "alice.johnson@example.com",
                "skills": ["Python", "Django", "React"],
                "years_experience": 5,
                "location": "San Francisco, CA",
                "salary_expectation_min": 120000,
                "salary_expectation_max": 150000
            }

            create_response = client.post("/api/v1/resumes", json=resume_data)
            assert create_response.status_code == 201

            created_resume = create_response.json()
            assert created_resume["resume_id"] == "func_resume_001"
            assert created_resume["name"] == "Alice Johnson"
            assert created_resume["skills"] == ["Python", "Django", "React"]

            # Step 2: Retrieve resume
            mock_factory.get_resume_by_id.return_value = mock_resume

            get_response = client.get("/api/v1/resumes/func_resume_001")
            assert get_response.status_code == 200

            retrieved_resume = get_response.json()
            assert retrieved_resume["resume_id"] == "func_resume_001"
            assert retrieved_resume["email"] == "alice.johnson@example.com"

            # Step 3: List resumes
            mock_factory.list_resumes.return_value = [mock_resume]

            list_response = client.get("/api/v1/resumes")
            assert list_response.status_code == 200

            resume_list = list_response.json()
            assert "resumes" in resume_list
            assert "total" in resume_list
            assert resume_list["total"] >= 1

    def test_resume_validation_scenarios(self, client):
        """Test various resume validation scenarios that users might encounter."""

        # Test 1: Valid resume with all fields
        valid_resume = {
            "resume_id": "valid_001",
            "name": "John Developer",
            "email": "john.dev@email.com",
            "skills": ["JavaScript", "Node.js", "MongoDB"],
            "years_experience": 3,
            "location": "Remote",
            "salary_expectation_min": 80000,
            "salary_expectation_max": 100000
        }

        with patch('src.api.api.get_model_factory'):
            response = client.post("/api/v1/resumes", json=valid_resume)
            assert response.status_code == 201

        # Test 2: Invalid email format
        invalid_email_resume = valid_resume.copy()
        invalid_email_resume["email"] = "not-an-email"
        invalid_email_resume["resume_id"] = "invalid_email"

        response = client.post("/api/v1/resumes", json=invalid_email_resume)
        assert response.status_code == 422

        # Test 3: Negative experience
        negative_exp_resume = valid_resume.copy()
        negative_exp_resume["years_experience"] = -1
        negative_exp_resume["resume_id"] = "negative_exp"

        response = client.post("/api/v1/resumes", json=negative_exp_resume)
        assert response.status_code == 422

        # Test 4: Empty skills array
        empty_skills_resume = valid_resume.copy()
        empty_skills_resume["skills"] = []
        empty_skills_resume["resume_id"] = "empty_skills"

        response = client.post("/api/v1/resumes", json=empty_skills_resume)
        assert response.status_code == 422

        # Test 5: Invalid salary range (min > max)
        invalid_salary_resume = valid_resume.copy()
        invalid_salary_resume["salary_expectation_min"] = 120000
        invalid_salary_resume["salary_expectation_max"] = 80000
        invalid_salary_resume["resume_id"] = "invalid_salary"

        response = client.post("/api/v1/resumes", json=invalid_salary_resume)
        assert response.status_code == 422

    def test_resume_search_and_filtering(self, client):
        """Test resume search and filtering functionality."""
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_get_factory.return_value = mock_factory

            # Create multiple test resumes
            resumes = [
                {
                    "resume_id": f"search_resume_{i:03d}",
                    "name": f"Developer {i}",
                    "email": f"dev{i}@example.com",
                    "skills": ["Python"] if i < 3 else ["JavaScript"],
                    "years_experience": i + 1,
                    "location": "San Francisco" if i % 2 == 0 else "Remote"
                }
                for i in range(5)
            ]

            # Mock resume listing with different filters
            mock_factory.list_resumes.return_value = [
                MagicMock(dict=lambda r=resume: r) for resume in resumes
            ]

            # Test basic listing
            response = client.get("/api/v1/resumes")
            assert response.status_code == 200

            resume_list = response.json()
            assert len(resume_list["resumes"]) == 5

            # Test pagination
            response = client.get("/api/v1/resumes?skip=0&limit=3")
            assert response.status_code == 200

            # Verify pagination parameters were passed
            mock_factory.list_resumes.assert_called_with(skip=0, limit=3)

            # Test filtering by skills (would need to be implemented)
            # response = client.get("/api/v1/resumes?skills=Python")
            # This would require additional API implementation

    def test_resume_error_handling(self, client):
        """Test resume-related error handling scenarios."""

        # Test 1: Retrieve non-existent resume
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_factory.get_resume_by_id.side_effect = KeyError("Resume not found")
            mock_get_factory.return_value = mock_factory

            response = client.get("/api/v1/resumes/nonexistent_resume")
            assert response.status_code == 404

        # Test 2: Duplicate resume ID
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_factory.create_resume.side_effect = ValueError("Resume ID already exists")
            mock_get_factory.return_value = mock_factory

            duplicate_resume = {
                "resume_id": "duplicate_001",
                "name": "Duplicate User",
                "email": "duplicate@example.com",
                "skills": ["Python"],
                "years_experience": 2
            }

            response = client.post("/api/v1/resumes", json=duplicate_resume)
            assert response.status_code == 400

        # Test 3: Server error during resume creation
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_get_factory.side_effect = Exception("Database connection failed")

            test_resume = {
                "resume_id": "server_error_001",
                "name": "Server Error User",
                "email": "error@example.com",
                "skills": ["Java"],
                "years_experience": 3
            }

            response = client.post("/api/v1/resumes", json=test_resume)
            assert response.status_code == 500


@pytest.mark.functional
class TestJobManagementWorkflow:
    """Functional tests for job management workflows."""

    @pytest.fixture
    def client(self):
        """Create test client for functional testing."""
        return TestClient(app)

    def test_complete_job_lifecycle(self, client):
        """Test complete job lifecycle: create, retrieve, update, list."""
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            # Setup mock factory
            mock_factory = MagicMock()
            mock_get_factory.return_value = mock_factory

            # Mock job creation
            mock_job = MagicMock()
            mock_job.dict.return_value = {
                "job_id": "func_job_001",
                "title": "Senior Python Developer",
                "company": "TechCorp Solutions",
                "location": "San Francisco, CA",
                "description": "Looking for an experienced Python developer",
                "required_skills": ["Python", "Django", "PostgreSQL"],
                "experience_required": 5,
                "salary_range_min": 130000,
                "salary_range_max": 160000
            }
            mock_factory.create_job.return_value = mock_job

            # Step 1: Create job
            job_data = {
                "job_id": "func_job_001",
                "title": "Senior Python Developer",
                "company": "TechCorp Solutions",
                "location": "San Francisco, CA",
                "description": "Looking for an experienced Python developer",
                "required_skills": ["Python", "Django", "PostgreSQL"],
                "experience_required": 5,
                "salary_range_min": 130000,
                "salary_range_max": 160000
            }

            create_response = client.post("/api/v1/jobs", json=job_data)
            assert create_response.status_code == 201

            created_job = create_response.json()
            assert created_job["job_id"] == "func_job_001"
            assert created_job["title"] == "Senior Python Developer"
            assert created_job["required_skills"] == ["Python", "Django", "PostgreSQL"]

            # Step 2: Retrieve job
            mock_factory.get_job_by_id.return_value = mock_job

            get_response = client.get("/api/v1/jobs/func_job_001")
            assert get_response.status_code == 200

            retrieved_job = get_response.json()
            assert retrieved_job["job_id"] == "func_job_001"
            assert retrieved_job["company"] == "TechCorp Solutions"

            # Step 3: List jobs
            mock_factory.list_jobs.return_value = [mock_job]

            list_response = client.get("/api/v1/jobs")
            assert list_response.status_code == 200

            job_list = list_response.json()
            assert "jobs" in job_list
            assert "total" in job_list

    def test_job_validation_scenarios(self, client):
        """Test various job validation scenarios."""

        # Test 1: Valid job with all fields
        valid_job = {
            "job_id": "valid_job_001",
            "title": "Full Stack Developer",
            "company": "Innovative Tech",
            "location": "Remote",
            "description": "Join our dynamic team",
            "required_skills": ["React", "Node.js", "AWS"],
            "experience_required": 3,
            "salary_range_min": 90000,
            "salary_range_max": 120000
        }

        with patch('src.api.api.get_model_factory'):
            response = client.post("/api/v1/jobs", json=valid_job)
            assert response.status_code == 201

        # Test 2: Empty job title
        empty_title_job = valid_job.copy()
        empty_title_job["title"] = ""
        empty_title_job["job_id"] = "empty_title"

        response = client.post("/api/v1/jobs", json=empty_title_job)
        assert response.status_code == 422

        # Test 3: Negative experience requirement
        negative_exp_job = valid_job.copy()
        negative_exp_job["experience_required"] = -1
        negative_exp_job["job_id"] = "negative_exp"

        response = client.post("/api/v1/jobs", json=negative_exp_job)
        assert response.status_code == 422

        # Test 4: Invalid salary range
        invalid_salary_job = valid_job.copy()
        invalid_salary_job["salary_range_min"] = 150000
        invalid_salary_job["salary_range_max"] = 100000
        invalid_salary_job["job_id"] = "invalid_salary"

        response = client.post("/api/v1/jobs", json=invalid_salary_job)
        assert response.status_code == 422

        # Test 5: Empty required skills
        empty_skills_job = valid_job.copy()
        empty_skills_job["required_skills"] = []
        empty_skills_job["job_id"] = "empty_skills"

        response = client.post("/api/v1/jobs", json=empty_skills_job)
        assert response.status_code == 422

    def test_job_search_and_filtering(self, client):
        """Test job search and filtering functionality."""
        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_get_factory.return_value = mock_factory

            # Create test jobs with different characteristics
            jobs = [
                {
                    "job_id": f"search_job_{i:03d}",
                    "title": f"Developer {i}",
                    "company": f"Company {i}",
                    "required_skills": ["Python"] if i < 3 else ["JavaScript"],
                    "experience_required": i + 1,
                    "location": "San Francisco" if i % 2 == 0 else "Remote",
                    "salary_range_min": 80000 + (i * 10000),
                    "salary_range_max": 120000 + (i * 10000)
                }
                for i in range(5)
            ]

            # Mock job listing
            mock_factory.list_jobs.return_value = [
                MagicMock(dict=lambda j=job: j) for job in jobs
            ]

            # Test basic listing
            response = client.get("/api/v1/jobs")
            assert response.status_code == 200

            job_list = response.json()
            assert len(job_list["jobs"]) == 5

            # Test pagination
            response = client.get("/api/v1/jobs?skip=2&limit=2")
            assert response.status_code == 200


@pytest.mark.functional
class TestMatchingWorkflow:
    """Functional tests for resume-job matching workflows."""

    @pytest.fixture
    def client(self):
        """Create test client for functional testing."""
        return TestClient(app)

    def test_complete_matching_workflow(self, client):
        """Test complete matching workflow from resume/job creation to score calculation."""
        with patch('src.api.api.get_model_factory') as mock_get_factory, \
             patch('src.matching.matcher.ResumeJobMatcher') as mock_matcher_class, \
             patch('src.data.config_manager.get_config_manager') as mock_get_config:

            # Setup mocks
            mock_factory = MagicMock()
            mock_get_factory.return_value = mock_factory

            mock_config_manager = MagicMock()
            mock_config_manager.get_scoring_profile.return_value = {
                "skills_matching": 35,
                "experience_matching": 25,
                "location_compatibility": 20,
                "salary_alignment": 20
            }
            mock_get_config.return_value = mock_config_manager

            # Create test resume
            resume_data = {
                "resume_id": "match_resume_001",
                "name": "Sarah Williams",
                "email": "sarah.williams@example.com",
                "skills": ["Python", "Django", "React", "AWS"],
                "years_experience": 4,
                "location": "San Francisco, CA",
                "salary_expectation_min": 110000,
                "salary_expectation_max": 140000
            }

            mock_resume = MagicMock()
            mock_resume.dict.return_value = resume_data
            mock_factory.create_resume.return_value = mock_resume
            mock_factory.get_resume_by_id.return_value = mock_resume

            resume_response = client.post("/api/v1/resumes", json=resume_data)
            assert resume_response.status_code == 201

            # Create test job
            job_data = {
                "job_id": "match_job_001",
                "title": "Full Stack Python Developer",
                "company": "InnovateTech",
                "location": "San Francisco, CA",
                "description": "Exciting opportunity for a Python developer",
                "required_skills": ["Python", "Django", "JavaScript"],
                "experience_required": 3,
                "salary_range_min": 115000,
                "salary_range_max": 145000
            }

            mock_job = MagicMock()
            mock_job.dict.return_value = job_data
            mock_factory.create_job.return_value = mock_job
            mock_factory.get_job_by_id.return_value = mock_job

            job_response = client.post("/api/v1/jobs", json=job_data)
            assert job_response.status_code == 201

            # Setup matcher mock
            mock_matcher = MagicMock()
            mock_matcher.calculate_detailed_match_breakdown.return_value = {
                "overall_score": 0.85,
                "skills_score": 0.88,
                "experience_score": 0.90,
                "location_score": 1.0,
                "salary_score": 0.82
            }
            mock_matcher_class.return_value = mock_matcher

            # Calculate match score
            match_request = {
                "resume_id": "match_resume_001",
                "job_id": "match_job_001",
                "scoring_profile": "balanced"
            }

            match_response = client.post("/api/v1/match", json=match_request)
            assert match_response.status_code == 200

            match_result = match_response.json()
            assert match_result["match_score"] == 0.85
            assert match_result["resume_id"] == "match_resume_001"
            assert match_result["job_id"] == "match_job_001"

            # Verify breakdown
            breakdown = match_result["breakdown"]
            assert breakdown["skills_score"] == 0.88
            assert breakdown["experience_score"] == 0.90
            assert breakdown["location_score"] == 1.0
            assert breakdown["salary_score"] == 0.82

    def test_different_scoring_profiles(self, client):
        """Test matching with different scoring profiles."""
        with patch('src.api.api.get_model_factory') as mock_get_factory, \
             patch('src.matching.matcher.ResumeJobMatcher') as mock_matcher_class, \
             patch('src.data.config_manager.get_config_manager') as mock_get_config:

            # Setup base mocks
            mock_factory = MagicMock()
            mock_resume = MagicMock()
            mock_resume.dict.return_value = {"resume_id": "profile_resume", "skills": ["Python"]}
            mock_job = MagicMock()
            mock_job.dict.return_value = {"job_id": "profile_job", "required_skills": ["Python"]}

            mock_factory.get_resume_by_id.return_value = mock_resume
            mock_factory.get_job_by_id.return_value = mock_job
            mock_get_factory.return_value = mock_factory

            mock_config_manager = MagicMock()
            mock_get_config.return_value = mock_config_manager

            # Test different profiles
            profiles_to_test = [
                ("balanced", {"skills_matching": 35, "experience_matching": 25, "location_compatibility": 20, "salary_alignment": 20}),
                ("skills_focused", {"skills_matching": 50, "experience_matching": 30, "location_compatibility": 10, "salary_alignment": 10}),
                ("experience_focused", {"skills_matching": 20, "experience_matching": 45, "location_compatibility": 15, "salary_alignment": 20})
            ]

            for profile_name, profile_weights in profiles_to_test:
                mock_config_manager.get_scoring_profile.return_value = profile_weights

                # Setup matcher with different scores for different profiles
                mock_matcher = MagicMock()
                if profile_name == "skills_focused":
                    mock_matcher.calculate_detailed_match_breakdown.return_value = {
                        "overall_score": 0.90, "skills_score": 0.95, "experience_score": 0.85,
                        "location_score": 0.8, "salary_score": 0.7
                    }
                elif profile_name == "experience_focused":
                    mock_matcher.calculate_detailed_match_breakdown.return_value = {
                        "overall_score": 0.82, "skills_score": 0.80, "experience_score": 0.95,
                        "location_score": 0.8, "salary_score": 0.7
                    }
                else:  # balanced
                    mock_matcher.calculate_detailed_match_breakdown.return_value = {
                        "overall_score": 0.85, "skills_score": 0.88, "experience_score": 0.90,
                        "location_score": 0.8, "salary_score": 0.75
                    }
                mock_matcher_class.return_value = mock_matcher

                # Test matching with this profile
                match_request = {
                    "resume_id": "profile_resume",
                    "job_id": "profile_job",
                    "scoring_profile": profile_name
                }

                response = client.post("/api/v1/match", json=match_request)
                assert response.status_code == 200

                result = response.json()
                assert "match_score" in result
                assert "breakdown" in result
                assert 0.0 <= result["match_score"] <= 1.0

    def test_batch_matching_scenario(self, client):
        """Test batch matching scenario with multiple resumes against one job."""
        with patch('src.api.api.get_model_factory') as mock_get_factory, \
             patch('src.matching.matcher.ResumeJobMatcher') as mock_matcher_class, \
             patch('src.data.config_manager.get_config_manager') as mock_get_config:

            # Setup mocks
            mock_factory = MagicMock()
            mock_get_factory.return_value = mock_factory

            mock_config_manager = MagicMock()
            mock_config_manager.get_scoring_profile.return_value = {
                "skills_matching": 35, "experience_matching": 25,
                "location_compatibility": 20, "salary_alignment": 20
            }
            mock_get_config.return_value = mock_config_manager

            # Create job first
            job_data = {
                "job_id": "batch_job_001",
                "title": "Python Developer",
                "company": "BatchTech",
                "location": "Remote",
                "required_skills": ["Python", "Django"],
                "experience_required": 3,
                "salary_range_min": 90000,
                "salary_range_max": 120000
            }

            mock_job = MagicMock()
            mock_job.dict.return_value = job_data
            mock_factory.create_job.return_value = mock_job
            mock_factory.get_job_by_id.return_value = mock_job

            job_response = client.post("/api/v1/jobs", json=job_data)
            assert job_response.status_code == 201

            # Create multiple resumes with different match qualities
            resumes_data = [
                {
                    "resume_id": "batch_resume_001",
                    "name": "Excellent Match",
                    "email": "excellent@example.com",
                    "skills": ["Python", "Django", "PostgreSQL"],
                    "years_experience": 4,
                    "location": "Remote"
                },
                {
                    "resume_id": "batch_resume_002",
                    "name": "Good Match",
                    "email": "good@example.com",
                    "skills": ["Python", "Flask"],
                    "years_experience": 3,
                    "location": "Remote"
                },
                {
                    "resume_id": "batch_resume_003",
                    "name": "Poor Match",
                    "email": "poor@example.com",
                    "skills": ["JavaScript", "React"],
                    "years_experience": 1,
                    "location": "New York"
                }
            ]

            # Create resumes and perform matching
            expected_scores = [0.92, 0.75, 0.35]  # Expected match scores
            match_results = []

            for i, resume_data in enumerate(resumes_data):
                # Create resume
                mock_resume = MagicMock()
                mock_resume.dict.return_value = resume_data
                mock_factory.create_resume.return_value = mock_resume
                mock_factory.get_resume_by_id.return_value = mock_resume

                resume_response = client.post("/api/v1/resumes", json=resume_data)
                assert resume_response.status_code == 201

                # Setup matcher with different scores
                mock_matcher = MagicMock()
                mock_matcher.calculate_detailed_match_breakdown.return_value = {
                    "overall_score": expected_scores[i],
                    "skills_score": expected_scores[i] + 0.05,
                    "experience_score": expected_scores[i] - 0.05,
                    "location_score": 1.0 if "Remote" in resume_data["location"] else 0.3,
                    "salary_score": 0.8
                }
                mock_matcher_class.return_value = mock_matcher

                # Perform matching
                match_request = {
                    "resume_id": resume_data["resume_id"],
                    "job_id": "batch_job_001",
                    "scoring_profile": "balanced"
                }

                match_response = client.post("/api/v1/match", json=match_request)
                assert match_response.status_code == 200

                match_result = match_response.json()
                match_results.append(match_result)

            # Verify batch results
            assert len(match_results) == 3

            # Excellent match should score highest
            assert match_results[0]["match_score"] > match_results[1]["match_score"]
            assert match_results[1]["match_score"] > match_results[2]["match_score"]

            # All should have proper structure
            for result in match_results:
                assert "match_score" in result
                assert "breakdown" in result
                assert "resume_id" in result
                assert "job_id" in result

    def test_matching_edge_cases(self, client):
        """Test matching edge cases and error scenarios."""

        # Test 1: Matching with non-existent resume
        match_request = {
            "resume_id": "nonexistent_resume",
            "job_id": "some_job",
            "scoring_profile": "balanced"
        }

        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_factory.get_resume_by_id.side_effect = KeyError("Resume not found")
            mock_get_factory.return_value = mock_factory

            response = client.post("/api/v1/match", json=match_request)
            assert response.status_code == 404

        # Test 2: Matching with non-existent job
        match_request = {
            "resume_id": "some_resume",
            "job_id": "nonexistent_job",
            "scoring_profile": "balanced"
        }

        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_factory.get_resume_by_id.return_value = MagicMock()
            mock_factory.get_job_by_id.side_effect = KeyError("Job not found")
            mock_get_factory.return_value = mock_factory

            response = client.post("/api/v1/match", json=match_request)
            assert response.status_code == 404

        # Test 3: Invalid scoring profile
        match_request = {
            "resume_id": "some_resume",
            "job_id": "some_job",
            "scoring_profile": "invalid_profile"
        }

        with patch('src.api.api.get_model_factory') as mock_get_factory, \
             patch('src.data.config_manager.get_config_manager') as mock_get_config:

            mock_factory = MagicMock()
            mock_factory.get_resume_by_id.return_value = MagicMock()
            mock_factory.get_job_by_id.return_value = MagicMock()
            mock_get_factory.return_value = mock_factory

            mock_config_manager = MagicMock()
            mock_config_manager.get_scoring_profile.side_effect = ValueError("Profile not found")
            mock_get_config.return_value = mock_config_manager

            response = client.post("/api/v1/match", json=match_request)
            assert response.status_code == 400

        # Test 4: Matching engine failure
        match_request = {
            "resume_id": "some_resume",
            "job_id": "some_job",
            "scoring_profile": "balanced"
        }

        with patch('src.api.api.get_model_factory') as mock_get_factory, \
             patch('src.matching.matcher.ResumeJobMatcher') as mock_matcher_class, \
             patch('src.data.config_manager.get_config_manager') as mock_get_config:

            mock_factory = MagicMock()
            mock_factory.get_resume_by_id.return_value = MagicMock()
            mock_factory.get_job_by_id.return_value = MagicMock()
            mock_get_factory.return_value = mock_factory

            mock_config_manager = MagicMock()
            mock_config_manager.get_scoring_profile.return_value = {"skills_matching": 100}
            mock_get_config.return_value = mock_config_manager

            mock_matcher = MagicMock()
            mock_matcher.calculate_detailed_match_breakdown.side_effect = Exception("Matching engine error")
            mock_matcher_class.return_value = mock_matcher

            response = client.post("/api/v1/match", json=match_request)
            assert response.status_code == 500