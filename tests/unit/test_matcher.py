"""
Unit Tests for Matching Engine

This module contains comprehensive unit tests for the matching engine,
including skill matching, scoring, and resume-job compatibility analysis.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from typing import Dict, List, Any

from src.matching.matcher import (
    ResumeJobMatcher, SkillsMatcher, ExperienceMatcher,
    SalaryCompatibilityMatcher, LocationMatcher
)
from tests.conftest import AsyncTestCase


class TestSkillsMatcher:
    """Test cases for SkillsMatcher class."""

    def test_initialization(self):
        """Test SkillsMatcher initialization."""
        matcher = SkillsMatcher()

        assert matcher is not None
        assert hasattr(matcher, 'calculate_similarity')
        assert hasattr(matcher, 'match_skills')

    def test_exact_skill_match(self):
        """Test exact skill matching."""
        matcher = SkillsMatcher()

        resume_skills = ["Python", "JavaScript", "React", "Node.js"]
        job_skills = ["Python", "JavaScript", "Docker"]

        score = matcher.match_skills(resume_skills, job_skills)

        # Should have high score for 2 out of 3 matches
        assert 0.6 <= score <= 0.7

    def test_case_insensitive_skill_match(self):
        """Test case-insensitive skill matching."""
        matcher = SkillsMatcher()

        resume_skills = ["python", "JAVASCRIPT", "React"]
        job_skills = ["Python", "JavaScript", "react"]

        score = matcher.match_skills(resume_skills, job_skills)

        # Should have perfect score for case-insensitive matches
        assert score == 1.0

    def test_no_skill_match(self):
        """Test matching with no common skills."""
        matcher = SkillsMatcher()

        resume_skills = ["Python", "JavaScript", "React"]
        job_skills = ["Java", "C++", "Go"]

        score = matcher.match_skills(resume_skills, job_skills)

        # Should have zero score for no matches
        assert score == 0.0

    def test_empty_skills_handling(self):
        """Test handling of empty skill lists."""
        matcher = SkillsMatcher()

        # Empty resume skills
        score1 = matcher.match_skills([], ["Python", "JavaScript"])
        assert score1 == 0.0

        # Empty job skills
        score2 = matcher.match_skills(["Python", "JavaScript"], [])
        assert score2 == 0.0

        # Both empty
        score3 = matcher.match_skills([], [])
        assert score3 == 0.0

    def test_skill_similarity_calculation(self):
        """Test skill similarity calculation."""
        matcher = SkillsMatcher()

        # Similar skills
        similarity1 = matcher.calculate_similarity("JavaScript", "JS")
        assert similarity1 > 0.0

        similarity2 = matcher.calculate_similarity("React", "ReactJS")
        assert similarity2 > 0.0

        # Identical skills
        similarity3 = matcher.calculate_similarity("Python", "Python")
        assert similarity3 == 1.0

        # Completely different skills
        similarity4 = matcher.calculate_similarity("Python", "Cooking")
        assert similarity4 == 0.0

    def test_weighted_skill_matching(self):
        """Test weighted skill matching."""
        matcher = SkillsMatcher()

        resume_skills = ["Python", "JavaScript", "React", "Docker"]
        job_skills = ["Python", "React", "AWS"]  # 2 out of 3 required skills match

        # Test with skill weights
        skill_weights = {"Python": 0.5, "React": 0.3, "AWS": 0.2}
        score = matcher.match_skills_weighted(resume_skills, job_skills, skill_weights)

        # Should have high score as high-weight skills match
        assert score >= 0.8


class TestExperienceMatcher:
    """Test cases for ExperienceMatcher class."""

    def test_initialization(self):
        """Test ExperienceMatcher initialization."""
        matcher = ExperienceMatcher()

        assert matcher is not None
        assert hasattr(matcher, 'match_experience')

    def test_exact_experience_match(self):
        """Test exact experience matching."""
        matcher = ExperienceMatcher()

        resume_experience = 5
        job_requirement = 5

        score = matcher.match_experience(resume_experience, job_requirement)

        # Should have perfect score for exact match
        assert score == 1.0

    def test_overqualified_experience(self):
        """Test overqualified candidate scoring."""
        matcher = ExperienceMatcher()

        resume_experience = 8
        job_requirement = 5

        score = matcher.match_experience(resume_experience, job_requirement)

        # Should have high score for overqualified candidate
        assert score >= 0.9

    def test_underqualified_experience(self):
        """Test underqualified candidate scoring."""
        matcher = ExperienceMatcher()

        resume_experience = 2
        job_requirement = 5

        score = matcher.match_experience(resume_experience, job_requirement)

        # Should have lower score for underqualified candidate
        assert score < 0.6

    def test_zero_experience_handling(self):
        """Test handling of zero experience."""
        matcher = ExperienceMatcher()

        # Zero resume experience
        score1 = matcher.match_experience(0, 3)
        assert score1 < 0.5

        # Zero job requirement
        score2 = matcher.match_experience(5, 0)
        assert score2 == 1.0

        # Both zero
        score3 = matcher.match_experience(0, 0)
        assert score3 == 1.0

    def test_experience_range_matching(self):
        """Test experience matching within acceptable ranges."""
        matcher = ExperienceMatcher()

        # Test different experience gaps
        test_cases = [
            (3, 2, True),   # 1 year over - should be good
            (4, 2, True),   # 2 years over - should be good
            (1, 3, False),  # 2 years under - should be lower score
            (0, 5, False),  # 5 years under - should be low score
        ]

        for resume_exp, job_req, should_be_high in test_cases:
            score = matcher.match_experience(resume_exp, job_req)
            if should_be_high:
                assert score >= 0.7, f"Expected high score for {resume_exp} vs {job_req}"
            else:
                assert score < 0.7, f"Expected low score for {resume_exp} vs {job_req}"


class TestSalaryCompatibilityMatcher:
    """Test cases for SalaryCompatibilityMatcher class."""

    def test_initialization(self):
        """Test SalaryCompatibilityMatcher initialization."""
        matcher = SalaryCompatibilityMatcher()

        assert matcher is not None
        assert hasattr(matcher, 'match_salary_compatibility')

    def test_perfect_salary_match(self):
        """Test perfect salary range overlap."""
        matcher = SalaryCompatibilityMatcher()

        resume_min, resume_max = 100000, 120000
        job_min, job_max = 110000, 130000

        score = matcher.match_salary_compatibility(
            resume_min, resume_max, job_min, job_max
        )

        # Should have high score for overlapping ranges
        assert score >= 0.8

    def test_no_salary_overlap(self):
        """Test no salary range overlap."""
        matcher = SalaryCompatibilityMatcher()

        resume_min, resume_max = 150000, 180000
        job_min, job_max = 80000, 120000

        score = matcher.match_salary_compatibility(
            resume_min, resume_max, job_min, job_max
        )

        # Should have low score for non-overlapping ranges
        assert score < 0.3

    def test_salary_within_range(self):
        """Test salary completely within range."""
        matcher = SalaryCompatibilityMatcher()

        resume_min, resume_max = 110000, 120000
        job_min, job_max = 100000, 140000

        score = matcher.match_salary_compatibility(
            resume_min, resume_max, job_min, job_max
        )

        # Should have perfect score when resume range is within job range
        assert score >= 0.9

    def test_negotiable_salary_ranges(self):
        """Test salary matching with negotiation flexibility."""
        matcher = SalaryCompatibilityMatcher()

        resume_min, resume_max = 95000, 115000
        job_min, job_max = 100000, 130000

        # Test with flexibility percentage
        score = matcher.match_salary_compatibility(
            resume_min, resume_max, job_min, job_max, flexibility_percent=10
        )

        # Should have higher score with flexibility
        assert score >= 0.7

    def test_invalid_salary_ranges(self):
        """Test handling of invalid salary ranges."""
        matcher = SalaryCompatibilityMatcher()

        # Test with invalid ranges (min > max)
        with pytest.raises(ValueError):
            matcher.match_salary_compatibility(120000, 100000, 110000, 130000)

        # Test with negative salaries
        with pytest.raises(ValueError):
            matcher.match_salary_compatibility(-10000, 50000, 40000, 60000)


class TestLocationMatcher:
    """Test cases for LocationMatcher class."""

    def test_initialization(self):
        """Test LocationMatcher initialization."""
        matcher = LocationMatcher()

        assert matcher is not None
        assert hasattr(matcher, 'match_location')

    def test_exact_location_match(self):
        """Test exact location matching."""
        matcher = LocationMatcher()

        resume_location = "San Francisco, CA"
        job_location = "San Francisco, CA"

        score = matcher.match_location(resume_location, job_location)

        # Should have perfect score for exact match
        assert score == 1.0

    def test_same_city_different_format(self):
        """Test matching same city with different formats."""
        matcher = LocationMatcher()

        resume_location = "San Francisco, California"
        job_location = "San Francisco, CA"

        score = matcher.match_location(resume_location, job_location)

        # Should have high score for same city
        assert score >= 0.8

    def test_remote_location_handling(self):
        """Test remote work location matching."""
        matcher = LocationMatcher()

        # Remote candidate, remote job
        score1 = matcher.match_location("Remote", "Remote")
        assert score1 == 1.0

        # Remote candidate, specific location job
        score2 = matcher.match_location("Remote", "San Francisco, CA")
        assert score2 >= 0.7  # Should be acceptable

        # Specific location candidate, remote job
        score3 = matcher.match_location("New York, NY", "Remote")
        assert score3 >= 0.8  # Should be very acceptable

    def test_different_locations(self):
        """Test completely different locations."""
        matcher = LocationMatcher()

        resume_location = "New York, NY"
        job_location = "Los Angeles, CA"

        score = matcher.match_location(resume_location, job_location)

        # Should have lower score for different locations
        assert score < 0.5

    def test_location_distance_calculation(self):
        """Test location distance-based scoring."""
        matcher = LocationMatcher()

        # Test nearby locations
        score1 = matcher.match_location("San Francisco, CA", "Oakland, CA")
        score2 = matcher.match_location("San Francisco, CA", "Seattle, WA")

        # Nearby locations should score higher than distant ones
        assert score1 > score2


class TestResumeJobMatcher:
    """Test cases for ResumeJobMatcher class."""

    def test_initialization(self):
        """Test ResumeJobMatcher initialization."""
        matcher = ResumeJobMatcher()

        assert matcher is not None
        assert hasattr(matcher, 'calculate_match_score')
        assert hasattr(matcher, 'skills_matcher')
        assert hasattr(matcher, 'experience_matcher')
        assert hasattr(matcher, 'salary_matcher')
        assert hasattr(matcher, 'location_matcher')

    @patch('src.data.config_manager.get_config_manager')
    def test_calculate_match_score_success(self, mock_get_config_manager):
        """Test successful match score calculation."""
        # Mock config manager
        mock_config_manager = MagicMock()
        mock_config_manager.get_scoring_profile.return_value = {
            'skills_matching': 35,
            'experience_matching': 25,
            'location_compatibility': 15,
            'salary_alignment': 15,
            'cultural_fit': 10
        }
        mock_get_config_manager.return_value = mock_config_manager

        matcher = ResumeJobMatcher()

        # Mock resume and job data
        resume_data = {
            'skills': ['Python', 'JavaScript', 'React'],
            'years_experience': 5,
            'location': 'San Francisco, CA',
            'salary_expectation_min': 100000,
            'salary_expectation_max': 120000
        }

        job_data = {
            'required_skills': ['Python', 'React', 'AWS'],
            'experience_required': 4,
            'location': 'San Francisco, CA',
            'salary_range_min': 110000,
            'salary_range_max': 130000
        }

        # Mock individual matcher results
        with patch.object(matcher.skills_matcher, 'match_skills', return_value=0.8), \
             patch.object(matcher.experience_matcher, 'match_experience', return_value=0.9), \
             patch.object(matcher.location_matcher, 'match_location', return_value=1.0), \
             patch.object(matcher.salary_matcher, 'match_salary_compatibility', return_value=0.7):

            score = matcher.calculate_match_score(resume_data, job_data)

            # Should return weighted average score
            assert 0.7 <= score <= 0.9

    def test_calculate_match_score_with_custom_weights(self):
        """Test match score calculation with custom weights."""
        matcher = ResumeJobMatcher()

        resume_data = {
            'skills': ['Python', 'JavaScript'],
            'years_experience': 3,
            'location': 'Remote',
            'salary_expectation_min': 80000,
            'salary_expectation_max': 100000
        }

        job_data = {
            'required_skills': ['Python', 'Django'],
            'experience_required': 2,
            'location': 'Remote',
            'salary_range_min': 85000,
            'salary_range_max': 105000
        }

        custom_weights = {
            'skills_matching': 50,  # Emphasize skills
            'experience_matching': 30,
            'location_compatibility': 10,
            'salary_alignment': 10
        }

        # Mock individual matcher results
        with patch.object(matcher.skills_matcher, 'match_skills', return_value=0.6), \
             patch.object(matcher.experience_matcher, 'match_experience', return_value=0.9), \
             patch.object(matcher.location_matcher, 'match_location', return_value=1.0), \
             patch.object(matcher.salary_matcher, 'match_salary_compatibility', return_value=0.8):

            score = matcher.calculate_match_score(resume_data, job_data, custom_weights)

            # Score should be influenced more by skills weight
            assert 0.6 <= score <= 0.8

    def test_calculate_detailed_match_breakdown(self):
        """Test detailed match score breakdown."""
        matcher = ResumeJobMatcher()

        resume_data = {
            'skills': ['Python', 'JavaScript', 'React'],
            'years_experience': 5,
            'location': 'San Francisco, CA',
            'salary_expectation_min': 100000,
            'salary_expectation_max': 120000
        }

        job_data = {
            'required_skills': ['Python', 'React', 'Node.js'],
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

            breakdown = matcher.calculate_detailed_match_breakdown(resume_data, job_data)

            # Should return detailed breakdown
            assert 'skills_score' in breakdown
            assert 'experience_score' in breakdown
            assert 'location_score' in breakdown
            assert 'salary_score' in breakdown
            assert 'overall_score' in breakdown
            assert breakdown['skills_score'] == 0.7
            assert breakdown['experience_score'] == 0.8
            assert breakdown['location_score'] == 1.0
            assert breakdown['salary_score'] == 0.6

    def test_batch_match_scoring(self):
        """Test batch matching of multiple resumes to a job."""
        matcher = ResumeJobMatcher()

        job_data = {
            'required_skills': ['Python', 'Django'],
            'experience_required': 3,
            'location': 'Remote',
            'salary_range_min': 90000,
            'salary_range_max': 110000
        }

        resumes_data = [
            {
                'resume_id': 'resume_1',
                'skills': ['Python', 'Django', 'PostgreSQL'],
                'years_experience': 4,
                'location': 'Remote',
                'salary_expectation_min': 95000,
                'salary_expectation_max': 105000
            },
            {
                'resume_id': 'resume_2',
                'skills': ['JavaScript', 'React'],
                'years_experience': 2,
                'location': 'San Francisco, CA',
                'salary_expectation_min': 80000,
                'salary_expectation_max': 90000
            }
        ]

        # Mock individual matcher results
        with patch.object(matcher, 'calculate_match_score') as mock_calculate:
            mock_calculate.side_effect = [0.85, 0.45]

            results = matcher.batch_match_resumes_to_job(resumes_data, job_data)

            assert len(results) == 2
            assert results[0]['resume_id'] == 'resume_1'
            assert results[0]['match_score'] == 0.85
            assert results[1]['resume_id'] == 'resume_2'
            assert results[1]['match_score'] == 0.45

    def test_match_score_caching(self):
        """Test match score caching functionality."""
        matcher = ResumeJobMatcher()

        resume_data = {
            'resume_id': 'test_resume',
            'skills': ['Python'],
            'years_experience': 3,
            'location': 'Remote',
            'salary_expectation_min': 90000,
            'salary_expectation_max': 100000
        }

        job_data = {
            'job_id': 'test_job',
            'required_skills': ['Python'],
            'experience_required': 2,
            'location': 'Remote',
            'salary_range_min': 85000,
            'salary_range_max': 95000
        }

        # Enable caching
        matcher.enable_caching = True

        with patch.object(matcher, 'calculate_match_score', return_value=0.8) as mock_calculate:
            # First call should calculate
            score1 = matcher.get_cached_match_score(resume_data, job_data)

            # Second call should use cache
            score2 = matcher.get_cached_match_score(resume_data, job_data)

            assert score1 == score2 == 0.8
            # Should only calculate once due to caching
            mock_calculate.assert_called_once()


# Performance and integration tests
@pytest.mark.performance
class TestMatcherPerformance:
    """Performance tests for matching engine."""

    def test_skills_matching_performance(self):
        """Test skills matching performance with large skill lists."""
        import time

        matcher = SkillsMatcher()

        # Large skill lists
        resume_skills = [f"skill_{i}" for i in range(100)]
        job_skills = [f"skill_{i}" for i in range(50, 150)]  # 50 overlapping skills

        start_time = time.time()

        # Perform matching multiple times
        for _ in range(100):
            matcher.match_skills(resume_skills, job_skills)

        end_time = time.time()
        total_time = end_time - start_time

        # Should complete 100 matches in less than 1 second
        assert total_time < 1.0, f"Skills matching too slow: {total_time:.3f}s"

    def test_batch_matching_performance(self):
        """Test batch matching performance."""
        import time

        matcher = ResumeJobMatcher()

        job_data = {
            'required_skills': ['Python', 'Django', 'PostgreSQL'],
            'experience_required': 3,
            'location': 'Remote',
            'salary_range_min': 90000,
            'salary_range_max': 110000
        }

        # Create many resumes
        resumes_data = []
        for i in range(100):
            resumes_data.append({
                'resume_id': f'resume_{i}',
                'skills': ['Python', 'Django'] if i % 2 == 0 else ['JavaScript', 'React'],
                'years_experience': i % 10 + 1,
                'location': 'Remote',
                'salary_expectation_min': 80000 + (i * 1000),
                'salary_expectation_max': 100000 + (i * 1000)
            })

        start_time = time.time()

        # Mock the individual matching for performance test
        with patch.object(matcher, 'calculate_match_score', return_value=0.75):
            results = matcher.batch_match_resumes_to_job(resumes_data, job_data)

        end_time = time.time()
        total_time = end_time - start_time

        # Should match 100 resumes in less than 2 seconds
        assert total_time < 2.0, f"Batch matching too slow: {total_time:.3f}s"
        assert len(results) == 100