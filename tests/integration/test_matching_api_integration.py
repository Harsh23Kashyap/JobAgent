"""
Integration Tests for Matching Engine and API

This module contains integration tests that verify the interaction between
the matching engine, API endpoints, and data models.
"""

import pytest
import asyncio
import json
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from src.api.api import app
from src.matching.matcher import ResumeJobMatcher, SkillsMatcher, ExperienceMatcher
from src.data.models.schemas import ModelFactory
from src.data.config_manager import ConfigurationManager
from tests.conftest import AsyncTestCase


@pytest.mark.integration
class TestMatchingEngineIntegration:
    """Integration tests for matching engine with real components."""

    @pytest.fixture
    def matching_system(self, temp_dir):
        """Create integrated matching system with config and models."""
        # Setup configuration
        config_dir = temp_dir / "config"
        config_dir.mkdir()

        # Create scoring configuration
        scoring_config = {
            "scoring_categories": {
                "skills_matching": {"weight": 35},
                "experience_matching": {"weight": 25},
                "location_compatibility": {"weight": 20},
                "salary_alignment": {"weight": 20}
            },
            "weighting_profiles": {
                "balanced": {
                    "skills_matching": 35,
                    "experience_matching": 25,
                    "location_compatibility": 20,
                    "salary_alignment": 20
                },
                "skills_focused": {
                    "skills_matching": 50,
                    "experience_matching": 30,
                    "location_compatibility": 10,
                    "salary_alignment": 10
                },
                "experience_focused": {
                    "skills_matching": 20,
                    "experience_matching": 40,
                    "location_compatibility": 20,
                    "salary_alignment": 20
                }
            },
            "threshold_settings": {
                "minimum_match_score": {"default": 60}
            },
            "metadata": {"version": "1.0"}
        }

        # Create resume fields configuration
        resume_config = {
            "fields": {
                "basic_info": {
                    "resume_id": {"type": "string", "required": True, "weight": 0},
                    "name": {"type": "string", "required": True, "weight": 5},
                    "email": {"type": "email", "required": True, "weight": 3},
                    "location": {"type": "string", "required": False, "weight": 8}
                },
                "experience": {
                    "skills": {"type": "array", "required": True, "weight": 30},
                    "years_experience": {"type": "integer", "required": True, "weight": 20}
                },
                "preferences": {
                    "salary_expectation_min": {"type": "integer", "required": False, "weight": 15},
                    "salary_expectation_max": {"type": "integer", "required": False, "weight": 15}
                }
            },
            "validation_rules": {},
            "scoring_weights": {"total_weight": 100},
            "metadata": {"version": "1.0"}
        }

        # Create job fields configuration
        job_config = {
            "fields": {
                "basic_info": {
                    "job_id": {"type": "string", "required": True, "weight": 0},
                    "title": {"type": "string", "required": True, "weight": 10},
                    "company": {"type": "string", "required": True, "weight": 8},
                    "location": {"type": "string", "required": True, "weight": 15}
                },
                "requirements": {
                    "required_skills": {"type": "array", "required": True, "weight": 35},
                    "experience_required": {"type": "integer", "required": True, "weight": 25}
                },
                "compensation": {
                    "salary_range_min": {"type": "integer", "required": True, "weight": 20},
                    "salary_range_max": {"type": "integer", "required": True, "weight": 20}
                }
            },
            "validation_rules": {},
            "scoring_weights": {"total_weight": 100},
            "metadata": {"version": "1.0"}
        }

        # Save configurations
        (config_dir / "scoring_weights.json").write_text(json.dumps(scoring_config, indent=2))
        (config_dir / "resume_fields.json").write_text(json.dumps(resume_config, indent=2))
        (config_dir / "job_fields.json").write_text(json.dumps(job_config, indent=2))

        # Create managers
        config_mgr = ConfigurationManager(str(config_dir))
        model_factory = ModelFactory()
        model_factory.config_manager = config_mgr

        # Create matcher
        matcher = ResumeJobMatcher()

        return config_mgr, model_factory, matcher

    def test_end_to_end_matching_workflow(self, matching_system):
        """Test complete end-to-end matching workflow."""
        config_mgr, model_factory, matcher = matching_system

        # Create resume using model factory
        resume = model_factory.create_resume(
            resume_id="resume_001",
            name="John Doe",
            email="john@example.com",
            location="San Francisco, CA",
            skills=["Python", "JavaScript", "React", "Docker"],
            years_experience=5,
            salary_expectation_min=120000,
            salary_expectation_max=160000
        )

        # Create job using model factory
        job = model_factory.create_job(
            job_id="job_001",
            title="Senior Software Engineer",
            company="TechCorp",
            location="San Francisco, CA",
            required_skills=["Python", "React", "AWS"],
            experience_required=4,
            salary_range_min=130000,
            salary_range_max=170000
        )

        # Convert to dictionaries for matching
        resume_dict = resume.dict()
        job_dict = job.dict()

        # Mock the individual matchers to control the test
        with patch.object(matcher.skills_matcher, 'match_skills', return_value=0.8), \
             patch.object(matcher.experience_matcher, 'match_experience', return_value=0.9), \
             patch.object(matcher.location_matcher, 'match_location', return_value=1.0), \
             patch.object(matcher.salary_matcher, 'match_salary_compatibility', return_value=0.7):

            # Calculate match score with balanced profile
            balanced_weights = config_mgr.get_scoring_profile("balanced")
            match_score = matcher.calculate_match_score(resume_dict, job_dict, balanced_weights)

            # Verify reasonable match score
            assert 0.7 <= match_score <= 0.9

            # Test with skills-focused profile
            skills_weights = config_mgr.get_scoring_profile("skills_focused")
            skills_focused_score = matcher.calculate_match_score(resume_dict, job_dict, skills_weights)

            # Skills-focused should potentially give different score
            assert isinstance(skills_focused_score, float)
            assert 0.0 <= skills_focused_score <= 1.0

    def test_matching_with_different_profiles(self, matching_system):
        """Test matching with different scoring profiles."""
        config_mgr, model_factory, matcher = matching_system

        # Create test data
        resume_dict = {
            'skills': ['Python', 'JavaScript', 'React'],
            'years_experience': 5,
            'location': 'San Francisco, CA',
            'salary_expectation_min': 100000,
            'salary_expectation_max': 120000
        }

        job_dict = {
            'required_skills': ['Python', 'React', 'AWS'],
            'experience_required': 4,
            'location': 'San Francisco, CA',
            'salary_range_min': 110000,
            'salary_range_max': 130000
        }

        # Mock individual matcher results
        with patch.object(matcher.skills_matcher, 'match_skills', return_value=0.7), \
             patch.object(matcher.experience_matcher, 'match_experience', return_value=0.8), \
             patch.object(matcher.location_matcher, 'match_location', return_value=1.0), \
             patch.object(matcher.salary_matcher, 'match_salary_compatibility', return_value=0.6):

            # Test different profiles
            profiles = ["balanced", "skills_focused", "experience_focused"]
            scores = {}

            for profile in profiles:
                weights = config_mgr.get_scoring_profile(profile)
                score = matcher.calculate_match_score(resume_dict, job_dict, weights)
                scores[profile] = score

            # Verify all scores are valid
            for profile, score in scores.items():
                assert 0.0 <= score <= 1.0, f"Invalid score for {profile}: {score}"

            # Skills-focused should weight skills more heavily
            # Experience-focused should weight experience more heavily
            # Balanced should be somewhere in between

    def test_batch_matching_integration(self, matching_system):
        """Test batch matching with multiple resumes."""
        config_mgr, model_factory, matcher = matching_system

        # Create multiple resumes
        resumes = []
        for i in range(5):
            resume = model_factory.create_resume(
                resume_id=f"resume_{i:03d}",
                name=f"Candidate {i}",
                email=f"candidate{i}@example.com",
                location="San Francisco, CA" if i % 2 == 0 else "Remote",
                skills=["Python", "JavaScript"] if i < 3 else ["Java", "Spring"],
                years_experience=i + 2,
                salary_expectation_min=80000 + (i * 10000),
                salary_expectation_max=100000 + (i * 10000)
            )
            resumes.append(resume.dict())

        # Create job
        job = model_factory.create_job(
            job_id="job_001",
            title="Software Engineer",
            company="TechCorp",
            location="San Francisco, CA",
            required_skills=["Python", "JavaScript", "React"],
            experience_required=3,
            salary_range_min=90000,
            salary_range_max=120000
        )
        job_dict = job.dict()

        # Mock individual matcher for consistent results
        with patch.object(matcher, 'calculate_match_score') as mock_calculate:
            # Return different scores for different resumes
            mock_calculate.side_effect = [0.85, 0.75, 0.65, 0.45, 0.35]

            # Perform batch matching
            results = matcher.batch_match_resumes_to_job(resumes, job_dict)

            # Verify results structure
            assert len(results) == 5
            for i, result in enumerate(results):
                assert result['resume_id'] == f"resume_{i:03d}"
                assert 'match_score' in result
                assert isinstance(result['match_score'], float)

            # Verify scores are in descending order (if sorted)
            scores = [result['match_score'] for result in results]
            assert scores == [0.85, 0.75, 0.65, 0.45, 0.35]

    def test_matching_with_missing_data(self, matching_system):
        """Test matching when some data is missing."""
        config_mgr, model_factory, matcher = matching_system

        # Create resume with minimal data
        incomplete_resume = {
            'resume_id': 'incomplete_001',
            'name': 'Minimal Candidate',
            'email': 'minimal@example.com',
            'skills': ['Python'],
            'years_experience': 3
            # Missing location and salary expectations
        }

        # Create complete job
        job = model_factory.create_job(
            job_id="job_001",
            title="Software Engineer",
            company="TechCorp",
            location="Remote",
            required_skills=["Python", "Django"],
            experience_required=2,
            salary_range_min=80000,
            salary_range_max=100000
        )
        job_dict = job.dict()

        # Mock individual matchers to handle missing data
        with patch.object(matcher.skills_matcher, 'match_skills', return_value=0.6), \
             patch.object(matcher.experience_matcher, 'match_experience', return_value=0.8), \
             patch.object(matcher.location_matcher, 'match_location', return_value=0.5), \
             patch.object(matcher.salary_matcher, 'match_salary_compatibility', return_value=0.0):

            # Should handle missing data gracefully
            weights = config_mgr.get_scoring_profile("balanced")
            match_score = matcher.calculate_match_score(incomplete_resume, job_dict, weights)

            # Should return a valid score even with missing data
            assert 0.0 <= match_score <= 1.0

    def test_matching_threshold_filtering(self, matching_system):
        """Test filtering matches by threshold settings."""
        config_mgr, model_factory, matcher = matching_system

        # Get threshold settings
        threshold_config = config_mgr.get_config("scoring_weights")
        min_threshold = threshold_config["threshold_settings"]["minimum_match_score"]["default"] / 100.0

        # Create test resume and job
        resume_dict = {
            'resume_id': 'test_001',
            'name': 'Test Candidate',
            'email': 'test@example.com',
            'skills': ['Python'],
            'years_experience': 2,
            'location': 'Remote'
        }

        job_dict = {
            'job_id': 'job_001',
            'title': 'Engineer',
            'company': 'TechCorp',
            'required_skills': ['Java', 'Spring'],  # Different skills
            'experience_required': 5,  # Higher experience required
            'location': 'New York, NY',  # Different location
            'salary_range_min': 120000,
            'salary_range_max': 150000
        }

        # Mock low match scores
        with patch.object(matcher.skills_matcher, 'match_skills', return_value=0.2), \
             patch.object(matcher.experience_matcher, 'match_experience', return_value=0.3), \
             patch.object(matcher.location_matcher, 'match_location', return_value=0.1), \
             patch.object(matcher.salary_matcher, 'match_salary_compatibility', return_value=0.0):

            weights = config_mgr.get_scoring_profile("balanced")
            match_score = matcher.calculate_match_score(resume_dict, job_dict, weights)

            # Score should be below threshold
            assert match_score < min_threshold

            # Test filtering logic (would be implemented in application layer)
            passes_threshold = match_score >= min_threshold
            assert passes_threshold is False


@pytest.mark.integration
class TestAPIMatchingIntegration:
    """Integration tests for API endpoints with matching engine."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    @pytest.fixture
    def api_matching_system(self, temp_dir):
        """Create API matching system with configurations."""
        # Setup similar to matching_system but focused on API integration
        config_dir = temp_dir / "config"
        config_dir.mkdir()

        # Create minimal configurations for API testing
        resume_config = {
            "fields": {
                "basic_info": {
                    "resume_id": {"type": "string", "required": True, "weight": 0},
                    "name": {"type": "string", "required": True, "weight": 5},
                    "email": {"type": "email", "required": True, "weight": 3}
                },
                "skills": {
                    "skills": {"type": "array", "required": True, "weight": 30},
                    "years_experience": {"type": "integer", "required": True, "weight": 20}
                }
            },
            "validation_rules": {},
            "scoring_weights": {"total_weight": 100},
            "metadata": {"version": "1.0"}
        }

        job_config = {
            "fields": {
                "basic_info": {
                    "job_id": {"type": "string", "required": True, "weight": 0},
                    "title": {"type": "string", "required": True, "weight": 10},
                    "company": {"type": "string", "required": True, "weight": 8}
                },
                "requirements": {
                    "required_skills": {"type": "array", "required": True, "weight": 35},
                    "experience_required": {"type": "integer", "required": True, "weight": 25}
                }
            },
            "validation_rules": {},
            "scoring_weights": {"total_weight": 100},
            "metadata": {"version": "1.0"}
        }

        scoring_config = {
            "weighting_profiles": {
                "balanced": {
                    "skills_matching": 35,
                    "experience_matching": 25,
                    "location_compatibility": 20,
                    "salary_alignment": 20
                }
            },
            "metadata": {"version": "1.0"}
        }

        # Save configurations
        (config_dir / "resume_fields.json").write_text(json.dumps(resume_config, indent=2))
        (config_dir / "job_fields.json").write_text(json.dumps(job_config, indent=2))
        (config_dir / "scoring_weights.json").write_text(json.dumps(scoring_config, indent=2))

        return config_dir

    def test_api_resume_job_matching_workflow(self, client, api_matching_system):
        """Test complete API workflow from resume/job creation to matching."""
        config_dir = api_matching_system

        # Mock the configuration and model systems
        with patch('src.api.api.get_model_factory') as mock_get_factory, \
             patch('src.matching.matcher.ResumeJobMatcher') as mock_matcher_class:

            # Setup mock factory
            mock_factory = MagicMock()
            mock_get_factory.return_value = mock_factory

            # Mock resume and job creation
            mock_resume = MagicMock()
            mock_resume.dict.return_value = {
                "resume_id": "api_resume_001",
                "name": "API Test User",
                "email": "apitest@example.com",
                "skills": ["Python", "FastAPI"],
                "years_experience": 3
            }
            mock_factory.create_resume.return_value = mock_resume

            mock_job = MagicMock()
            mock_job.dict.return_value = {
                "job_id": "api_job_001",
                "title": "API Developer",
                "company": "API Corp",
                "required_skills": ["Python", "FastAPI", "REST"],
                "experience_required": 2
            }
            mock_factory.create_job.return_value = mock_job

            # Setup mock matcher
            mock_matcher = MagicMock()
            mock_matcher.calculate_detailed_match_breakdown.return_value = {
                "overall_score": 0.82,
                "skills_score": 0.85,
                "experience_score": 0.9,
                "location_score": 0.8,
                "salary_score": 0.7
            }
            mock_matcher_class.return_value = mock_matcher

            # Mock model retrieval for matching
            mock_factory.get_resume_by_id.return_value = mock_resume
            mock_factory.get_job_by_id.return_value = mock_job

            # Step 1: Create resume via API
            resume_data = {
                "resume_id": "api_resume_001",
                "name": "API Test User",
                "email": "apitest@example.com",
                "skills": ["Python", "FastAPI"],
                "years_experience": 3
            }

            resume_response = client.post("/api/v1/resumes", json=resume_data)
            assert resume_response.status_code == 201

            # Step 2: Create job via API
            job_data = {
                "job_id": "api_job_001",
                "title": "API Developer",
                "company": "API Corp",
                "required_skills": ["Python", "FastAPI", "REST"],
                "experience_required": 2
            }

            job_response = client.post("/api/v1/jobs", json=job_data)
            assert job_response.status_code == 201

            # Step 3: Calculate match score via API
            match_request = {
                "resume_id": "api_resume_001",
                "job_id": "api_job_001",
                "scoring_profile": "balanced"
            }

            match_response = client.post("/api/v1/match", json=match_request)
            assert match_response.status_code == 200

            # Verify match response structure
            match_data = match_response.json()
            assert "match_score" in match_data
            assert "resume_id" in match_data
            assert "job_id" in match_data
            assert "breakdown" in match_data

            # Verify match score value
            assert match_data["match_score"] == 0.82
            assert match_data["resume_id"] == "api_resume_001"
            assert match_data["job_id"] == "api_job_001"

            # Verify breakdown structure
            breakdown = match_data["breakdown"]
            assert "skills_score" in breakdown
            assert "experience_score" in breakdown
            assert breakdown["skills_score"] == 0.85

    def test_api_batch_matching_workflow(self, client, api_matching_system):
        """Test API batch matching workflow."""
        config_dir = api_matching_system

        with patch('src.api.api.get_model_factory') as mock_get_factory, \
             patch('src.matching.matcher.ResumeJobMatcher') as mock_matcher_class:

            # Setup mocks
            mock_factory = MagicMock()
            mock_get_factory.return_value = mock_factory

            # Mock multiple resumes
            mock_resumes = []
            for i in range(3):
                mock_resume = MagicMock()
                mock_resume.dict.return_value = {
                    "resume_id": f"batch_resume_{i:03d}",
                    "name": f"Batch User {i}",
                    "skills": ["Python"] if i < 2 else ["Java"],
                    "years_experience": i + 2
                }
                mock_resumes.append(mock_resume)

            # Mock job
            mock_job = MagicMock()
            mock_job.dict.return_value = {
                "job_id": "batch_job_001",
                "title": "Developer",
                "required_skills": ["Python"],
                "experience_required": 2
            }

            # Setup matcher with different scores for different resumes
            mock_matcher = MagicMock()
            mock_matcher.calculate_detailed_match_breakdown.side_effect = [
                {"overall_score": 0.85, "skills_score": 0.9, "experience_score": 0.8, "location_score": 1.0, "salary_score": 0.7},
                {"overall_score": 0.75, "skills_score": 0.8, "experience_score": 0.7, "location_score": 1.0, "salary_score": 0.7},
                {"overall_score": 0.45, "skills_score": 0.3, "experience_score": 0.6, "location_score": 1.0, "salary_score": 0.7}
            ]
            mock_matcher_class.return_value = mock_matcher

            # Mock factory methods to return appropriate resumes/jobs
            mock_factory.get_job_by_id.return_value = mock_job
            mock_factory.get_resume_by_id.side_effect = mock_resumes

            # Create resumes via API
            for i in range(3):
                resume_data = {
                    "resume_id": f"batch_resume_{i:03d}",
                    "name": f"Batch User {i}",
                    "email": f"batch{i}@example.com",
                    "skills": ["Python"] if i < 2 else ["Java"],
                    "years_experience": i + 2
                }
                response = client.post("/api/v1/resumes", json=resume_data)
                assert response.status_code == 201

            # Create job via API
            job_data = {
                "job_id": "batch_job_001",
                "title": "Python Developer",
                "company": "BatchCorp",
                "required_skills": ["Python"],
                "experience_required": 2
            }
            response = client.post("/api/v1/jobs", json=job_data)
            assert response.status_code == 201

            # Perform batch matching (simulated via multiple individual matches)
            match_results = []
            for i in range(3):
                match_request = {
                    "resume_id": f"batch_resume_{i:03d}",
                    "job_id": "batch_job_001",
                    "scoring_profile": "balanced"
                }
                response = client.post("/api/v1/match", json=match_request)
                assert response.status_code == 200
                match_results.append(response.json())

            # Verify batch results
            assert len(match_results) == 3

            # First two resumes (Python skills) should score higher than third (Java skills)
            assert match_results[0]["match_score"] == 0.85
            assert match_results[1]["match_score"] == 0.75
            assert match_results[2]["match_score"] == 0.45

            # All should have proper structure
            for result in match_results:
                assert "match_score" in result
                assert "breakdown" in result
                assert "resume_id" in result
                assert "job_id" in result

    def test_api_error_handling_in_matching(self, client, api_matching_system):
        """Test API error handling during matching process."""
        config_dir = api_matching_system

        # Test matching with non-existent resume
        match_request = {
            "resume_id": "nonexistent_resume",
            "job_id": "some_job_001",
            "scoring_profile": "balanced"
        }

        with patch('src.api.api.get_model_factory') as mock_get_factory:
            mock_factory = MagicMock()
            mock_factory.get_resume_by_id.side_effect = KeyError("Resume not found")
            mock_get_factory.return_value = mock_factory

            response = client.post("/api/v1/match", json=match_request)
            assert response.status_code == 404

        # Test matching with non-existent job
        match_request = {
            "resume_id": "some_resume_001",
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

        # Test matching with invalid scoring profile
        match_request = {
            "resume_id": "some_resume_001",
            "job_id": "some_job_001",
            "scoring_profile": "nonexistent_profile"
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

    def test_api_matching_performance(self, client, api_matching_system):
        """Test API matching performance with multiple concurrent requests."""
        import threading
        import time

        config_dir = api_matching_system

        with patch('src.api.api.get_model_factory') as mock_get_factory, \
             patch('src.matching.matcher.ResumeJobMatcher') as mock_matcher_class:

            # Setup fast mocks
            mock_factory = MagicMock()
            mock_resume = MagicMock()
            mock_resume.dict.return_value = {"resume_id": "perf_resume", "skills": ["Python"]}
            mock_job = MagicMock()
            mock_job.dict.return_value = {"job_id": "perf_job", "required_skills": ["Python"]}

            mock_factory.get_resume_by_id.return_value = mock_resume
            mock_factory.get_job_by_id.return_value = mock_job
            mock_get_factory.return_value = mock_factory

            mock_matcher = MagicMock()
            mock_matcher.calculate_detailed_match_breakdown.return_value = {
                "overall_score": 0.8, "skills_score": 0.8, "experience_score": 0.8,
                "location_score": 0.8, "salary_score": 0.8
            }
            mock_matcher_class.return_value = mock_matcher

            # Perform concurrent matching requests
            results = []
            errors = []

            def make_match_request(thread_id):
                try:
                    match_request = {
                        "resume_id": f"resume_{thread_id}",
                        "job_id": f"job_{thread_id}",
                        "scoring_profile": "balanced"
                    }
                    response = client.post("/api/v1/match", json=match_request)
                    results.append(response.status_code)
                except Exception as e:
                    errors.append(str(e))

            # Create multiple threads
            threads = []
            for i in range(10):
                thread = threading.Thread(target=make_match_request, args=(i,))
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

            # Verify performance
            assert len(errors) == 0, f"Errors in concurrent matching: {errors}"
            assert len(results) == 10
            assert all(status == 200 for status in results), f"Some requests failed: {results}"
            assert total_time < 5.0, f"Concurrent matching too slow: {total_time:.3f}s"