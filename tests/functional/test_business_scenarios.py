"""
Functional Tests for End-to-End Business Scenarios

This module contains functional tests that verify complete business scenarios
from the perspective of different user types (HR managers, job seekers, admins).
"""

import pytest
import json
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from src.api.api import app
from tests.conftest import AsyncTestCase


@pytest.mark.functional
class TestHRManagerWorkflow:
    """Functional tests for HR Manager user scenarios."""

    @pytest.fixture
    def client(self):
        """Create test client for HR manager workflow testing."""
        return TestClient(app)

    def test_job_posting_and_candidate_screening_workflow(self, client):
        """Test complete workflow: post job, receive applications, screen candidates."""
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

            # Scenario: HR Manager at TechCorp needs to hire a Senior Python Developer

            # Step 1: HR Manager posts a job
            job_posting = {
                "job_id": "hr_job_001",
                "title": "Senior Python Developer",
                "company": "TechCorp Solutions",
                "location": "San Francisco, CA",
                "description": """
                We are looking for a Senior Python Developer to join our growing team.
                The ideal candidate will have strong experience with Django, REST APIs,
                and cloud deployment. This is a great opportunity to work on cutting-edge
                fintech applications.
                """,
                "required_skills": [
                    "Python", "Django", "REST API", "PostgreSQL",
                    "AWS", "Docker", "Git", "Agile"
                ],
                "experience_required": 5,
                "salary_range_min": 140000,
                "salary_range_max": 180000
            }

            mock_job = MagicMock()
            mock_job.dict.return_value = job_posting
            mock_factory.create_job.return_value = mock_job
            mock_factory.get_job_by_id.return_value = mock_job

            job_response = client.post("/api/v1/jobs", json=job_posting)
            assert job_response.status_code == 201

            # Step 2: Multiple candidates apply (simulate resume submissions)
            candidates = [
                {
                    "resume_id": "candidate_001",
                    "name": "Alice Chen",
                    "email": "alice.chen@email.com",
                    "skills": ["Python", "Django", "PostgreSQL", "AWS", "Docker", "React"],
                    "years_experience": 6,
                    "location": "San Francisco, CA",
                    "experience_text": "Senior developer with 6 years in fintech, expert in Python/Django",
                    "salary_expectation_min": 150000,
                    "salary_expectation_max": 175000,
                    "expected_score": 0.92  # Excellent match
                },
                {
                    "resume_id": "candidate_002",
                    "name": "Bob Rodriguez",
                    "email": "bob.rodriguez@email.com",
                    "skills": ["Python", "Flask", "MySQL", "Azure", "Jenkins"],
                    "years_experience": 4,
                    "location": "San Francisco, CA",
                    "experience_text": "Full-stack developer, strong Python skills, some Django experience",
                    "salary_expectation_min": 130000,
                    "salary_expectation_max": 155000,
                    "expected_score": 0.75  # Good match
                },
                {
                    "resume_id": "candidate_003",
                    "name": "Carol Kim",
                    "email": "carol.kim@email.com",
                    "skills": ["JavaScript", "Node.js", "MongoDB", "React", "AWS"],
                    "years_experience": 5,
                    "location": "Remote",
                    "experience_text": "Frontend-focused developer with some backend experience",
                    "salary_expectation_min": 120000,
                    "salary_expectation_max": 145000,
                    "expected_score": 0.45  # Poor match for Python role
                },
                {
                    "resume_id": "candidate_004",
                    "name": "David Patel",
                    "email": "david.patel@email.com",
                    "skills": ["Python", "Django", "PostgreSQL", "Kubernetes", "Redis"],
                    "years_experience": 8,
                    "location": "New York, NY",
                    "experience_text": "Senior engineer with extensive Python/Django experience, team lead",
                    "salary_expectation_min": 160000,
                    "salary_expectation_max": 190000,
                    "expected_score": 0.88  # Excellent match but location/salary concerns
                }
            ]

            screening_results = []

            # Step 3: HR Manager screens each candidate
            for i, candidate in enumerate(candidates):
                # Create resume
                mock_resume = MagicMock()
                mock_resume.dict.return_value = candidate
                mock_factory.create_resume.return_value = mock_resume
                mock_factory.get_resume_by_id.return_value = mock_resume

                resume_response = client.post("/api/v1/resumes", json=candidate)
                assert resume_response.status_code == 201

                # Setup matcher with expected score
                mock_matcher = MagicMock()
                expected_score = candidate["expected_score"]
                mock_matcher.calculate_detailed_match_breakdown.return_value = {
                    "overall_score": expected_score,
                    "skills_score": expected_score + 0.05 if expected_score > 0.8 else expected_score - 0.1,
                    "experience_score": expected_score,
                    "location_score": 1.0 if candidate["location"] == "San Francisco, CA" else 0.7,
                    "salary_score": 0.8 if candidate["salary_expectation_max"] <= 180000 else 0.6
                }
                mock_matcher_class.return_value = mock_matcher

                # Calculate match score
                match_request = {
                    "resume_id": candidate["resume_id"],
                    "job_id": "hr_job_001",
                    "scoring_profile": "balanced"
                }

                match_response = client.post("/api/v1/match", json=match_request)
                assert match_response.status_code == 200

                match_result = match_response.json()
                screening_results.append({
                    "candidate": candidate["name"],
                    "resume_id": candidate["resume_id"],
                    "match_score": match_result["match_score"],
                    "breakdown": match_result["breakdown"]
                })

            # Step 4: HR Manager reviews screening results
            # Sort candidates by match score (highest first)
            screening_results.sort(key=lambda x: x["match_score"], reverse=True)

            # Verify top candidates are correctly ranked
            assert screening_results[0]["candidate"] == "Alice Chen"  # Should be top match
            assert screening_results[0]["match_score"] == 0.92

            assert screening_results[1]["candidate"] == "David Patel"  # High skills but location/salary issues
            assert screening_results[1]["match_score"] == 0.88

            assert screening_results[2]["candidate"] == "Bob Rodriguez"  # Good match
            assert screening_results[2]["match_score"] == 0.75

            assert screening_results[3]["candidate"] == "Carol Kim"  # Poor match for Python role
            assert screening_results[3]["match_score"] == 0.45

            # Step 5: HR Manager applies business logic for final decisions
            # Filter candidates above threshold (e.g., 70% match)
            qualified_candidates = [r for r in screening_results if r["match_score"] >= 0.70]
            assert len(qualified_candidates) == 3  # Alice, David, Bob

            # Top tier candidates (>90% match) - immediate interview
            top_tier = [r for r in qualified_candidates if r["match_score"] >= 0.90]
            assert len(top_tier) == 1
            assert top_tier[0]["candidate"] == "Alice Chen"

            # Second tier (70-89% match) - phone screening first
            second_tier = [r for r in qualified_candidates if 0.70 <= r["match_score"] < 0.90]
            assert len(second_tier) == 2
            candidate_names = [r["candidate"] for r in second_tier]
            assert "David Patel" in candidate_names
            assert "Bob Rodriguez" in candidate_names

    def test_bulk_candidate_evaluation_workflow(self, client):
        """Test workflow for evaluating multiple candidates against multiple positions."""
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

            # Scenario: HR Manager has multiple open positions and a pool of candidates

            # Step 1: Create multiple job openings
            job_openings = [
                {
                    "job_id": "bulk_job_001",
                    "title": "Senior Python Developer",
                    "required_skills": ["Python", "Django", "AWS"],
                    "experience_required": 5,
                    "salary_range_min": 140000,
                    "salary_range_max": 170000
                },
                {
                    "job_id": "bulk_job_002",
                    "title": "Frontend Developer",
                    "required_skills": ["JavaScript", "React", "CSS"],
                    "experience_required": 3,
                    "salary_range_min": 100000,
                    "salary_range_max": 130000
                },
                {
                    "job_id": "bulk_job_003",
                    "title": "DevOps Engineer",
                    "required_skills": ["AWS", "Docker", "Kubernetes", "Python"],
                    "experience_required": 4,
                    "salary_range_min": 130000,
                    "salary_range_max": 160000
                }
            ]

            for job_data in job_openings:
                mock_job = MagicMock()
                mock_job.dict.return_value = job_data
                mock_factory.create_job.return_value = mock_job
                mock_factory.get_job_by_id.return_value = mock_job

                job_response = client.post("/api/v1/jobs", json=job_data)
                assert job_response.status_code == 201

            # Step 2: Create candidate pool
            candidates = [
                {
                    "resume_id": "bulk_candidate_001",
                    "name": "Full Stack Developer",
                    "skills": ["Python", "JavaScript", "React", "Django"],
                    "years_experience": 5
                },
                {
                    "resume_id": "bulk_candidate_002",
                    "name": "Frontend Specialist",
                    "skills": ["JavaScript", "React", "Vue.js", "CSS"],
                    "years_experience": 4
                },
                {
                    "resume_id": "bulk_candidate_003",
                    "name": "DevOps Expert",
                    "skills": ["AWS", "Docker", "Kubernetes", "Jenkins"],
                    "years_experience": 6
                }
            ]

            for candidate in candidates:
                mock_resume = MagicMock()
                mock_resume.dict.return_value = candidate
                mock_factory.create_resume.return_value = mock_resume
                mock_factory.get_resume_by_id.return_value = mock_resume

                resume_response = client.post("/api/v1/resumes", json=candidate)
                assert resume_response.status_code == 201

            # Step 3: Perform bulk matching (each candidate against each job)
            matching_matrix = []

            expected_scores = {
                ("bulk_candidate_001", "bulk_job_001"): 0.85,  # Full stack -> Python dev
                ("bulk_candidate_001", "bulk_job_002"): 0.75,  # Full stack -> Frontend
                ("bulk_candidate_001", "bulk_job_003"): 0.60,  # Full stack -> DevOps
                ("bulk_candidate_002", "bulk_job_001"): 0.45,  # Frontend -> Python dev
                ("bulk_candidate_002", "bulk_job_002"): 0.92,  # Frontend -> Frontend
                ("bulk_candidate_002", "bulk_job_003"): 0.30,  # Frontend -> DevOps
                ("bulk_candidate_003", "bulk_job_001"): 0.55,  # DevOps -> Python dev
                ("bulk_candidate_003", "bulk_job_002"): 0.35,  # DevOps -> Frontend
                ("bulk_candidate_003", "bulk_job_003"): 0.88,  # DevOps -> DevOps
            }

            for candidate in candidates:
                for job in job_openings:
                    # Setup matcher with expected score
                    expected_score = expected_scores.get((candidate["resume_id"], job["job_id"]), 0.5)
                    mock_matcher = MagicMock()
                    mock_matcher.calculate_detailed_match_breakdown.return_value = {
                        "overall_score": expected_score,
                        "skills_score": expected_score,
                        "experience_score": expected_score,
                        "location_score": 0.8,
                        "salary_score": 0.8
                    }
                    mock_matcher_class.return_value = mock_matcher

                    # Perform matching
                    match_request = {
                        "resume_id": candidate["resume_id"],
                        "job_id": job["job_id"],
                        "scoring_profile": "balanced"
                    }

                    match_response = client.post("/api/v1/match", json=match_request)
                    assert match_response.status_code == 200

                    match_result = match_response.json()
                    matching_matrix.append({
                        "candidate": candidate["name"],
                        "candidate_id": candidate["resume_id"],
                        "job": job["title"],
                        "job_id": job["job_id"],
                        "match_score": match_result["match_score"]
                    })

            # Step 4: Analyze matching matrix for optimal assignments
            # Find best candidate for each job
            job_best_matches = {}
            for job in job_openings:
                job_matches = [m for m in matching_matrix if m["job_id"] == job["job_id"]]
                best_match = max(job_matches, key=lambda x: x["match_score"])
                job_best_matches[job["job_id"]] = best_match

            # Verify optimal matches
            assert job_best_matches["bulk_job_001"]["candidate"] == "Full Stack Developer"  # 0.85 score
            assert job_best_matches["bulk_job_002"]["candidate"] == "Frontend Specialist"   # 0.92 score
            assert job_best_matches["bulk_job_003"]["candidate"] == "DevOps Expert"         # 0.88 score

            # Find best job for each candidate
            candidate_best_matches = {}
            for candidate in candidates:
                candidate_matches = [m for m in matching_matrix if m["candidate_id"] == candidate["resume_id"]]
                best_match = max(candidate_matches, key=lambda x: x["match_score"])
                candidate_best_matches[candidate["resume_id"]] = best_match

            # Verify candidates are matched to their best-fit roles
            assert candidate_best_matches["bulk_candidate_001"]["job"] == "Senior Python Developer"
            assert candidate_best_matches["bulk_candidate_002"]["job"] == "Frontend Developer"
            assert candidate_best_matches["bulk_candidate_003"]["job"] == "DevOps Engineer"


@pytest.mark.functional
class TestJobSeekerWorkflow:
    """Functional tests for Job Seeker user scenarios."""

    @pytest.fixture
    def client(self):
        """Create test client for job seeker workflow testing."""
        return TestClient(app)

    def test_job_search_and_application_workflow(self, client):
        """Test job seeker searching for and applying to positions."""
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

            # Scenario: Software developer looking for new opportunities

            # Step 1: Job seeker creates/updates their resume
            job_seeker_resume = {
                "resume_id": "jobseeker_001",
                "name": "Emma Johnson",
                "email": "emma.johnson@email.com",
                "skills": ["Python", "Django", "React", "PostgreSQL", "Git"],
                "years_experience": 3,
                "location": "Seattle, WA",
                "experience_text": "Full-stack developer with 3 years experience in web applications",
                "education": "BS Computer Science",
                "salary_expectation_min": 90000,
                "salary_expectation_max": 110000
            }

            mock_resume = MagicMock()
            mock_resume.dict.return_value = job_seeker_resume
            mock_factory.create_resume.return_value = mock_resume
            mock_factory.get_resume_by_id.return_value = mock_resume

            resume_response = client.post("/api/v1/resumes", json=job_seeker_resume)
            assert resume_response.status_code == 201

            # Step 2: Available job postings in the system
            available_jobs = [
                {
                    "job_id": "seeker_job_001",
                    "title": "Junior Python Developer",
                    "company": "StartupTech",
                    "location": "Seattle, WA",
                    "required_skills": ["Python", "Django"],
                    "experience_required": 2,
                    "salary_range_min": 80000,
                    "salary_range_max": 100000,
                    "expected_match": 0.88  # Great match
                },
                {
                    "job_id": "seeker_job_002",
                    "title": "Full Stack Developer",
                    "company": "MediumCorp",
                    "location": "Remote",
                    "required_skills": ["Python", "React", "PostgreSQL"],
                    "experience_required": 3,
                    "salary_range_min": 95000,
                    "salary_range_max": 115000,
                    "expected_match": 0.91  # Excellent match
                },
                {
                    "job_id": "seeker_job_003",
                    "title": "Senior Software Engineer",
                    "company": "BigTech",
                    "location": "San Francisco, CA",
                    "required_skills": ["Python", "Microservices", "AWS", "Docker"],
                    "experience_required": 5,
                    "salary_range_min": 140000,
                    "salary_range_max": 180000,
                    "expected_match": 0.65  # Underqualified
                },
                {
                    "job_id": "seeker_job_004",
                    "title": "Frontend Developer",
                    "company": "DesignStudio",
                    "location": "Portland, OR",
                    "required_skills": ["JavaScript", "React", "CSS", "HTML"],
                    "experience_required": 2,
                    "salary_range_min": 75000,
                    "salary_range_max": 95000,
                    "expected_match": 0.72  # Good frontend match
                }
            ]

            # Create job postings
            for job_data in available_jobs:
                mock_job = MagicMock()
                mock_job.dict.return_value = job_data
                mock_factory.create_job.return_value = mock_job
                mock_factory.get_job_by_id.return_value = mock_job

                job_response = client.post("/api/v1/jobs", json=job_data)
                assert job_response.status_code == 201

            # Step 3: Job seeker evaluates each opportunity
            job_evaluations = []

            for job in available_jobs:
                # Setup matcher with expected score
                expected_score = job["expected_match"]
                mock_matcher = MagicMock()
                mock_matcher.calculate_detailed_match_breakdown.return_value = {
                    "overall_score": expected_score,
                    "skills_score": expected_score + 0.03,
                    "experience_score": expected_score - 0.02,
                    "location_score": 1.0 if job["location"] in ["Seattle, WA", "Remote"] else 0.6,
                    "salary_score": 0.9 if job["salary_range_max"] >= 100000 else 0.7
                }
                mock_matcher_class.return_value = mock_matcher

                # Calculate match score
                match_request = {
                    "resume_id": "jobseeker_001",
                    "job_id": job["job_id"],
                    "scoring_profile": "balanced"
                }

                match_response = client.post("/api/v1/match", json=match_request)
                assert match_response.status_code == 200

                match_result = match_response.json()
                job_evaluations.append({
                    "job_title": job["title"],
                    "company": job["company"],
                    "job_id": job["job_id"],
                    "match_score": match_result["match_score"],
                    "breakdown": match_result["breakdown"],
                    "salary_range": f"${job['salary_range_min']:,} - ${job['salary_range_max']:,}",
                    "location": job["location"]
                })

            # Step 4: Job seeker analyzes results and makes decisions
            # Sort by match score to see best opportunities first
            job_evaluations.sort(key=lambda x: x["match_score"], reverse=True)

            # Verify ranking makes sense for job seeker
            assert job_evaluations[0]["company"] == "MediumCorp"      # Best overall match (0.91)
            assert job_evaluations[1]["company"] == "StartupTech"     # Great entry-level match (0.88)
            assert job_evaluations[2]["company"] == "DesignStudio"    # Good frontend option (0.72)
            assert job_evaluations[3]["company"] == "BigTech"         # Too senior (0.65)

            # Step 5: Job seeker applies to top matches (>80% match)
            target_applications = [job for job in job_evaluations if job["match_score"] >= 0.80]
            assert len(target_applications) == 2

            # The job seeker would likely apply to:
            top_choice = target_applications[0]  # MediumCorp - Full Stack Developer
            assert top_choice["job_title"] == "Full Stack Developer"
            assert top_choice["match_score"] == 0.91

            backup_choice = target_applications[1]  # StartupTech - Junior Python Developer
            assert backup_choice["job_title"] == "Junior Python Developer"
            assert backup_choice["match_score"] == 0.88

    def test_career_progression_workflow(self, client):
        """Test job seeker evaluating career progression opportunities."""
        with patch('src.api.api.get_model_factory') as mock_get_factory, \
             patch('src.matching.matcher.ResumeJobMatcher') as mock_matcher_class, \
             patch('src.data.config_manager.get_config_manager') as mock_get_config:

            # Setup mocks
            mock_factory = MagicMock()
            mock_get_factory.return_value = mock_factory

            mock_config_manager = MagicMock()
            mock_get_config.return_value = mock_config_manager

            # Scenario: Mid-level developer looking for career advancement

            # Step 1: Current resume (mid-level developer)
            current_resume = {
                "resume_id": "career_seeker_001",
                "name": "Michael Chen",
                "email": "michael.chen@email.com",
                "skills": ["Python", "Django", "JavaScript", "PostgreSQL", "Docker"],
                "years_experience": 4,
                "location": "Austin, TX",
                "salary_expectation_min": 100000,
                "salary_expectation_max": 120000
            }

            mock_resume = MagicMock()
            mock_resume.dict.return_value = current_resume
            mock_factory.create_resume.return_value = mock_resume
            mock_factory.get_resume_by_id.return_value = mock_resume

            resume_response = client.post("/api/v1/resumes", json=current_resume)
            assert resume_response.status_code == 201

            # Step 2: Career progression opportunities (different seniority levels)
            career_opportunities = [
                {
                    "job_id": "career_job_001",
                    "title": "Mid-Level Python Developer",
                    "seniority": "current_level",
                    "required_skills": ["Python", "Django", "PostgreSQL"],
                    "experience_required": 3,
                    "salary_range_min": 95000,
                    "salary_range_max": 115000,
                    "profile": "balanced",
                    "expected_match": 0.89
                },
                {
                    "job_id": "career_job_002",
                    "title": "Senior Python Developer",
                    "seniority": "step_up",
                    "required_skills": ["Python", "Django", "Microservices", "AWS"],
                    "experience_required": 5,
                    "salary_range_min": 120000,
                    "salary_range_max": 150000,
                    "profile": "experience_focused",
                    "expected_match": 0.78
                },
                {
                    "job_id": "career_job_003",
                    "title": "Tech Lead",
                    "seniority": "leadership",
                    "required_skills": ["Python", "Leadership", "Architecture", "Mentoring"],
                    "experience_required": 6,
                    "salary_range_min": 140000,
                    "salary_range_max": 170000,
                    "profile": "experience_focused",
                    "expected_match": 0.65
                },
                {
                    "job_id": "career_job_004",
                    "title": "Full Stack Lead Developer",
                    "seniority": "specialized_senior",
                    "required_skills": ["Python", "React", "System Design", "Team Leadership"],
                    "experience_required": 5,
                    "salary_range_min": 130000,
                    "salary_range_max": 160000,
                    "profile": "skills_focused",
                    "expected_match": 0.72
                }
            ]

            # Step 3: Evaluate each opportunity with appropriate scoring profile
            career_analysis = []

            for opportunity in career_opportunities:
                # Use different scoring profiles based on role type
                scoring_profile = opportunity["profile"]

                if scoring_profile == "experience_focused":
                    mock_config_manager.get_scoring_profile.return_value = {
                        "skills_matching": 20, "experience_matching": 45,
                        "location_compatibility": 15, "salary_alignment": 20
                    }
                elif scoring_profile == "skills_focused":
                    mock_config_manager.get_scoring_profile.return_value = {
                        "skills_matching": 50, "experience_matching": 30,
                        "location_compatibility": 10, "salary_alignment": 10
                    }
                else:  # balanced
                    mock_config_manager.get_scoring_profile.return_value = {
                        "skills_matching": 35, "experience_matching": 25,
                        "location_compatibility": 20, "salary_alignment": 20
                    }

                # Setup matcher
                expected_score = opportunity["expected_match"]
                mock_matcher = MagicMock()
                mock_matcher.calculate_detailed_match_breakdown.return_value = {
                    "overall_score": expected_score,
                    "skills_score": expected_score + 0.02,
                    "experience_score": expected_score - 0.03 if "Senior" in opportunity["title"] else expected_score,
                    "location_score": 0.8,
                    "salary_score": 0.85
                }
                mock_matcher_class.return_value = mock_matcher

                # Create job
                mock_job = MagicMock()
                mock_job.dict.return_value = opportunity
                mock_factory.create_job.return_value = mock_job
                mock_factory.get_job_by_id.return_value = mock_job

                job_response = client.post("/api/v1/jobs", json=opportunity)
                assert job_response.status_code == 201

                # Calculate match
                match_request = {
                    "resume_id": "career_seeker_001",
                    "job_id": opportunity["job_id"],
                    "scoring_profile": scoring_profile
                }

                match_response = client.post("/api/v1/match", json=match_request)
                assert match_response.status_code == 200

                match_result = match_response.json()
                career_analysis.append({
                    "title": opportunity["title"],
                    "seniority": opportunity["seniority"],
                    "match_score": match_result["match_score"],
                    "salary_increase": opportunity["salary_range_min"] - 100000,  # Current minimum expectation
                    "growth_potential": opportunity["seniority"]
                })

            # Step 4: Career decision analysis
            # Sort by match score
            career_analysis.sort(key=lambda x: x["match_score"], reverse=True)

            # Verify career progression logic
            current_level_job = [job for job in career_analysis if job["seniority"] == "current_level"][0]
            assert current_level_job["match_score"] == 0.89  # Highest match (comfort zone)

            step_up_job = [job for job in career_analysis if job["seniority"] == "step_up"][0]
            assert step_up_job["match_score"] == 0.78  # Good stretch opportunity

            # Step 5: Optimal career move analysis
            # Filter opportunities that offer growth and reasonable match (>70%)
            growth_opportunities = [
                job for job in career_analysis
                if job["match_score"] >= 0.70 and job["seniority"] != "current_level"
            ]

            assert len(growth_opportunities) >= 2  # Should have viable growth options

            # Best growth opportunity should balance match score and advancement
            best_growth = max(growth_opportunities, key=lambda x: x["match_score"])
            assert best_growth["title"] == "Senior Python Developer"  # Natural next step