#!/usr/bin/env python3
"""
Simplified Test Suite for Resume Matcher Agent System
Tests core functionality without external dependencies
"""

import sys
import os
import json
import traceback
from datetime import datetime
from typing import List, Dict, Any, Optional

# Simple test framework
class TestResult:
    def __init__(self):
        self.tests_run = 0
        self.failures = []
        self.errors = []
        self.successes = 0

    def add_success(self, test_name: str):
        self.tests_run += 1
        self.successes += 1
        print(f"  ✅ {test_name}")

    def add_failure(self, test_name: str, message: str):
        self.tests_run += 1
        self.failures.append((test_name, message))
        print(f"  ❌ {test_name}: {message}")

    def add_error(self, test_name: str, error: Exception):
        self.tests_run += 1
        self.errors.append((test_name, str(error)))
        print(f"  💥 {test_name}: ERROR - {error}")

# Mock data classes for testing
class MockResume:
    def __init__(self, resume_id: str, name: str, skills: List[str],
                 salary_min: int, salary_max: int, **kwargs):
        if salary_min >= salary_max:
            raise ValueError("Minimum salary must be less than maximum salary")

        self.resume_id = resume_id
        self.name = name
        self.skills = skills
        self.salary_expectation_min = salary_min
        self.salary_expectation_max = salary_max
        self.email = kwargs.get('email', f'{name.lower().replace(" ", ".")}@example.com')
        self.location = kwargs.get('location', 'Unknown Location')
        self.years_experience = kwargs.get('years_experience', 0)

class MockJob:
    def __init__(self, job_id: str, title: str, company: str, required_skills: List[str],
                 salary_min: int, salary_max: int, **kwargs):
        if salary_min >= salary_max:
            raise ValueError("Minimum salary must be less than maximum salary")

        self.job_id = job_id
        self.title = title
        self.company = company
        self.required_skills = required_skills
        self.salary_range_min = salary_min
        self.salary_range_max = salary_max
        self.location = kwargs.get('location', 'Unknown Location')
        self.experience_required = kwargs.get('experience_required', 0)

class MockMatch:
    def __init__(self, resume_id: str, job_id: str, similarity_score: float, explanation: str):
        self.resume_id = resume_id
        self.job_id = job_id
        self.similarity_score = similarity_score
        self.explanation = explanation

# Simple matching service for testing
class TestMatchingService:
    def __init__(self):
        self.resumes: Dict[str, MockResume] = {}
        self.jobs: Dict[str, MockJob] = {}

    def add_resume(self, resume: MockResume) -> bool:
        try:
            self.resumes[resume.resume_id] = resume
            return True
        except Exception:
            return False

    def add_job(self, job: MockJob) -> bool:
        try:
            self.jobs[job.job_id] = job
            return True
        except Exception:
            return False

    def find_matches(self, resume_id: str, limit: int = 10) -> List[MockMatch]:
        if resume_id not in self.resumes:
            return []

        resume = self.resumes[resume_id]
        matches = []

        for job_id, job in self.jobs.items():
            # Calculate similarity based on skills overlap
            skill_overlap = set(resume.skills) & set(job.required_skills)
            skill_score = len(skill_overlap) / max(len(job.required_skills), 1)

            # Location bonus
            location_bonus = 0.1 if resume.location == job.location else 0

            # Salary compatibility
            salary_overlap = (
                max(resume.salary_expectation_min, job.salary_range_min) <=
                min(resume.salary_expectation_max, job.salary_range_max)
            )
            salary_bonus = 0.2 if salary_overlap else 0

            # Overall score
            similarity_score = min(1.0, skill_score + location_bonus + salary_bonus)

            if similarity_score > 0.1:  # Minimum threshold
                explanation = f"Skills: {len(skill_overlap)}/{len(job.required_skills)}, "
                explanation += f"Location: {'match' if location_bonus > 0 else 'different'}, "
                explanation += f"Salary: {'compatible' if salary_overlap else 'incompatible'}"

                matches.append(MockMatch(resume_id, job_id, similarity_score, explanation))

        # Sort by similarity score
        matches.sort(key=lambda x: x.similarity_score, reverse=True)
        return matches[:limit]

# Test classes
class TestRunner:
    def __init__(self):
        self.result = TestResult()

    def run_test(self, test_name: str, test_func):
        """Run a single test function"""
        try:
            test_func()
            self.result.add_success(test_name)
        except AssertionError as e:
            self.result.add_failure(test_name, str(e))
        except Exception as e:
            self.result.add_error(test_name, e)

    def assert_equal(self, actual, expected, message="Values are not equal"):
        if actual != expected:
            raise AssertionError(f"{message}: expected {expected}, got {actual}")

    def assert_true(self, value, message="Value is not True"):
        if not value:
            raise AssertionError(f"{message}: got {value}")

    def assert_greater(self, a, b, message="First value is not greater"):
        if not a > b:
            raise AssertionError(f"{message}: {a} is not greater than {b}")

    def assert_in(self, item, container, message="Item not in container"):
        if item not in container:
            raise AssertionError(f"{message}: {item} not found in {container}")

    def assert_raises(self, exception_type, func, *args, **kwargs):
        try:
            func(*args, **kwargs)
            raise AssertionError(f"Expected {exception_type.__name__} was not raised")
        except exception_type:
            pass  # Expected exception was raised

def test_data_validation(runner: TestRunner):
    """Test data model validation"""

    def test_valid_resume_creation():
        resume = MockResume(
            resume_id="test_001",
            name="John Doe",
            skills=["Python", "JavaScript"],
            salary_min=100000,
            salary_max=150000,
            email="john.doe@example.com",
            location="San Francisco, CA",
            years_experience=5
        )
        runner.assert_equal(resume.name, "John Doe")
        runner.assert_equal(len(resume.skills), 2)

    def test_invalid_salary_range():
        def create_invalid_resume():
            MockResume(
                resume_id="invalid",
                name="Invalid User",
                skills=["Python"],
                salary_min=200000,  # Invalid: min > max
                salary_max=150000
            )
        runner.assert_raises(ValueError, create_invalid_resume)

    def test_valid_job_creation():
        job = MockJob(
            job_id="job_001",
            title="Software Engineer",
            company="TechCorp",
            required_skills=["Python", "React"],
            salary_min=120000,
            salary_max=160000,
            location="New York, NY"
        )
        runner.assert_equal(job.company, "TechCorp")
        runner.assert_in("Python", job.required_skills)

    runner.run_test("Valid Resume Creation", test_valid_resume_creation)
    runner.run_test("Invalid Salary Range", test_invalid_salary_range)
    runner.run_test("Valid Job Creation", test_valid_job_creation)

def test_matching_service(runner: TestRunner):
    """Test matching service functionality"""

    def test_add_resume():
        service = TestMatchingService()
        resume = MockResume(
            resume_id="test_resume",
            name="Alice Smith",
            skills=["Python", "Machine Learning"],
            salary_min=110000,
            salary_max=140000
        )

        result = service.add_resume(resume)
        runner.assert_true(result)
        runner.assert_in("test_resume", service.resumes)

    def test_add_job():
        service = TestMatchingService()
        job = MockJob(
            job_id="test_job",
            title="ML Engineer",
            company="AI Startup",
            required_skills=["Python", "Machine Learning"],
            salary_min=115000,
            salary_max=145000
        )

        result = service.add_job(job)
        runner.assert_true(result)
        runner.assert_in("test_job", service.jobs)

    def test_skill_matching():
        service = TestMatchingService()

        # Add resume with Python and ML skills
        resume = MockResume(
            resume_id="ml_resume",
            name="ML Expert",
            skills=["Python", "Machine Learning", "TensorFlow"],
            salary_min=120000,
            salary_max=160000,
            location="San Francisco, CA"
        )

        # Add job requiring Python and ML
        job = MockJob(
            job_id="ml_job",
            title="ML Engineer",
            company="AI Company",
            required_skills=["Python", "Machine Learning"],
            salary_min=130000,
            salary_max=170000,
            location="San Francisco, CA"
        )

        service.add_resume(resume)
        service.add_job(job)

        matches = service.find_matches("ml_resume")
        runner.assert_greater(len(matches), 0)

        match = matches[0]
        runner.assert_equal(match.job_id, "ml_job")
        runner.assert_greater(match.similarity_score, 0.5)

    def test_location_matching():
        service = TestMatchingService()

        resume = MockResume(
            resume_id="location_resume",
            name="Location Test",
            skills=["JavaScript"],
            salary_min=90000,
            salary_max=120000,
            location="New York, NY"
        )

        job = MockJob(
            job_id="location_job",
            title="Frontend Developer",
            company="NYC Startup",
            required_skills=["JavaScript"],
            salary_min=95000,
            salary_max=125000,
            location="New York, NY"  # Same location
        )

        service.add_resume(resume)
        service.add_job(job)

        matches = service.find_matches("location_resume")
        runner.assert_greater(len(matches), 0)

        match = matches[0]
        runner.assert_in("match", match.explanation)

    def test_salary_compatibility():
        service = TestMatchingService()

        resume = MockResume(
            resume_id="salary_resume",
            name="Salary Test",
            skills=["Java"],
            salary_min=100000,
            salary_max=140000
        )

        # Compatible salary range
        job1 = MockJob(
            job_id="compatible_job",
            title="Java Developer",
            company="Compatible Corp",
            required_skills=["Java"],
            salary_min=120000,
            salary_max=160000
        )

        # Incompatible salary range
        job2 = MockJob(
            job_id="incompatible_job",
            title="Java Developer",
            company="Incompatible Corp",
            required_skills=["Java"],
            salary_min=60000,
            salary_max=80000
        )

        service.add_resume(resume)
        service.add_job(job1)
        service.add_job(job2)

        matches = service.find_matches("salary_resume")
        runner.assert_greater(len(matches), 0)

        # Should prefer compatible salary
        best_match = matches[0]
        runner.assert_equal(best_match.job_id, "compatible_job")
        runner.assert_in("compatible", best_match.explanation)

    runner.run_test("Add Resume", test_add_resume)
    runner.run_test("Add Job", test_add_job)
    runner.run_test("Skill Matching", test_skill_matching)
    runner.run_test("Location Matching", test_location_matching)
    runner.run_test("Salary Compatibility", test_salary_compatibility)

def test_edge_cases(runner: TestRunner):
    """Test edge cases and error handling"""

    def test_empty_skills():
        service = TestMatchingService()

        resume = MockResume(
            resume_id="no_skills",
            name="No Skills User",
            skills=[],  # Empty skills
            salary_min=50000,
            salary_max=70000
        )

        job = MockJob(
            job_id="no_requirements",
            title="Entry Level",
            company="Generic Corp",
            required_skills=[],  # No requirements
            salary_min=55000,
            salary_max=65000
        )

        service.add_resume(resume)
        service.add_job(job)

        matches = service.find_matches("no_skills")
        # Should still find matches based on other criteria
        runner.assert_greater(len(matches), 0)

    def test_no_matches():
        service = TestMatchingService()

        resume = MockResume(
            resume_id="unique_skills",
            name="Unique User",
            skills=["Rare Skill A", "Rare Skill B"],
            salary_min=200000,
            salary_max=300000
        )

        job = MockJob(
            job_id="different_job",
            title="Different Role",
            company="Different Corp",
            required_skills=["Common Skill A", "Common Skill B"],
            salary_min=40000,
            salary_max=60000
        )

        service.add_resume(resume)
        service.add_job(job)

        matches = service.find_matches("unique_skills")
        # Should find no good matches
        runner.assert_equal(len(matches), 0)

    def test_nonexistent_resume():
        service = TestMatchingService()

        matches = service.find_matches("nonexistent_resume")
        runner.assert_equal(len(matches), 0)

    def test_duplicate_ids():
        service = TestMatchingService()

        resume1 = MockResume(
            resume_id="duplicate",
            name="First User",
            skills=["Skill A"],
            salary_min=80000,
            salary_max=100000
        )

        resume2 = MockResume(
            resume_id="duplicate",  # Same ID
            name="Second User",
            skills=["Skill B"],
            salary_min=90000,
            salary_max=110000
        )

        service.add_resume(resume1)
        service.add_resume(resume2)

        # Should contain the latest version
        stored_resume = service.resumes["duplicate"]
        runner.assert_equal(stored_resume.name, "Second User")

    runner.run_test("Empty Skills Lists", test_empty_skills)
    runner.run_test("No Matches Found", test_no_matches)
    runner.run_test("Nonexistent Resume", test_nonexistent_resume)
    runner.run_test("Duplicate IDs", test_duplicate_ids)

def test_performance(runner: TestRunner):
    """Test basic performance characteristics"""

    def test_large_dataset():
        import time

        service = TestMatchingService()

        # Add many resumes
        start_time = time.time()
        for i in range(100):
            resume = MockResume(
                resume_id=f"perf_resume_{i:03d}",
                name=f"User {i}",
                skills=[f"Skill_{i % 10}", f"Skill_{(i+1) % 10}"],
                salary_min=50000 + (i * 500),
                salary_max=80000 + (i * 500)
            )
            service.add_resume(resume)

        resume_time = time.time() - start_time

        # Add many jobs
        start_time = time.time()
        for j in range(50):
            job = MockJob(
                job_id=f"perf_job_{j:03d}",
                title=f"Position {j}",
                company=f"Company {j}",
                required_skills=[f"Skill_{j % 10}", f"Skill_{(j+2) % 10}"],
                salary_min=60000 + (j * 1000),
                salary_max=90000 + (j * 1000)
            )
            service.add_job(job)

        job_time = time.time() - start_time

        # Test matching
        start_time = time.time()
        matches = service.find_matches("perf_resume_050")
        matching_time = time.time() - start_time

        # Performance checks (generous limits for simple implementation)
        runner.assert_true(resume_time < 5.0, "Resume insertion too slow")
        runner.assert_true(job_time < 3.0, "Job insertion too slow")
        runner.assert_true(matching_time < 2.0, "Matching too slow")
        runner.assert_greater(len(matches), 0)

    runner.run_test("Large Dataset Performance", test_large_dataset)

def run_comprehensive_tests():
    """Run all test suites"""
    print("🧪 Resume Matcher Agent System - Simplified Test Suite")
    print("=" * 60)

    runner = TestRunner()

    # Run test suites
    print("\n📋 Data Validation Tests")
    print("-" * 30)
    test_data_validation(runner)

    print("\n🔍 Matching Service Tests")
    print("-" * 30)
    test_matching_service(runner)

    print("\n⚠️  Edge Case Tests")
    print("-" * 30)
    test_edge_cases(runner)

    print("\n⚡ Performance Tests")
    print("-" * 30)
    test_performance(runner)

    # Print summary
    print("\n" + "=" * 60)
    print("🏁 TEST EXECUTION SUMMARY")
    print("-" * 60)
    print(f"✅ Tests run: {runner.result.tests_run}")
    print(f"🎉 Successes: {runner.result.successes}")
    print(f"❌ Failures: {len(runner.result.failures)}")
    print(f"💥 Errors: {len(runner.result.errors)}")

    if runner.result.tests_run > 0:
        success_rate = (runner.result.successes / runner.result.tests_run) * 100
        print(f"📈 Success rate: {success_rate:.1f}%")

    # Print failures if any
    if runner.result.failures:
        print("\n🔥 FAILURES:")
        for test_name, message in runner.result.failures:
            print(f"  - {test_name}: {message}")

    # Print errors if any
    if runner.result.errors:
        print("\n💥 ERRORS:")
        for test_name, error in runner.result.errors:
            print(f"  - {test_name}: {error}")

    overall_success = len(runner.result.failures) == 0 and len(runner.result.errors) == 0

    if overall_success:
        print("\n🎉 ALL TESTS PASSED! Core system functionality validated.")
    else:
        print("\n⚠️  Some tests failed. Review and fix issues.")

    print("=" * 60)
    return overall_success

if __name__ == "__main__":
    success = run_comprehensive_tests()
    sys.exit(0 if success else 1)