"""
Test script for the FastAPI Resume Matcher API

This script tests the core functionality of the API endpoints
to ensure they work correctly with the multi-agent system.
"""

import asyncio
import json
import requests
import time
from typing import Dict, Any

# Test configuration
API_BASE = "http://localhost:8000/api/v1"
TEST_TIMEOUT = 30

def test_api_health():
    """Test the health check endpoint."""
    print("🔧 Testing API health check...")

    try:
        response = requests.get(f"{API_BASE}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API is healthy: {data['status']}")
            print(f"   Services: {data['services']}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {str(e)}")
        return False

def create_test_resume() -> Dict[str, Any]:
    """Create test resume data."""
    return {
        "resume_id": "test_resume_001",
        "name": "Alice Johnson",
        "email": "alice@example.com",
        "location": "San Francisco",
        "years_experience": 5,
        "skills": ["Python", "JavaScript", "React", "Machine Learning"],
        "experience_text": "Senior software engineer with 5 years of experience in web development and ML",
        "education": "MS Computer Science, Stanford University",
        "salary_expectation_min": 120000,
        "salary_expectation_max": 160000,
        "remote_work_preference": "preferred",
        "cultural_values": ["innovation", "growth", "work_life_balance"],
        "career_goals": "Lead technical projects in AI/ML space",
        "negotiation_priorities": ["salary", "growth", "culture"],
        "salary_flexibility_percent": 0.15,
        "location_flexibility": True,
        "start_date_flexibility_days": 21,
        "learning_interests": ["AI", "Cloud Architecture"],
        "certification_goals": ["AWS Solutions Architect"]
    }

def create_test_job() -> Dict[str, Any]:
    """Create test job data."""
    return {
        "job_id": "test_job_001",
        "title": "Senior Software Engineer",
        "company": "TechCorp",
        "location": "San Francisco",
        "required_experience": 4,
        "required_skills": ["Python", "JavaScript", "React"],
        "description": "Join our team as a Senior Software Engineer working on cutting-edge projects",
        "salary_range": "$130k-170k",
        "salary_budget_min": 130000,
        "salary_budget_max": 170000,
        "benefits": ["health", "dental", "401k_match", "stock_options", "learning_budget"],
        "remote_work_policy": "hybrid",
        "company_culture": ["innovation", "collaboration", "growth"],
        "team_size": 8,
        "growth_opportunities": ["mentorship_program", "promotion_path", "conference_budget"],
        "training_budget_annual": 5000,
        "nice_to_have_skills": ["Machine Learning", "AWS", "Docker"],
        "skill_flexibility": {
            "Python": "required",
            "JavaScript": "required",
            "React": "preferred"
        },
        "salary_flexibility_percent": 0.2,
        "experience_flexibility_years": 1,
        "start_date_target": "2024-03-01",
        "start_date_flexibility_days": 30,
        "hiring_urgency": "normal",
        "negotiation_style": "collaborative"
    }

def test_resume_management():
    """Test resume CRUD operations."""
    print("🔧 Testing resume management...")

    resume_data = create_test_resume()

    try:
        # Create resume
        response = requests.post(f"{API_BASE}/resumes", json=resume_data, timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            print("✅ Resume created successfully")
        else:
            print(f"❌ Resume creation failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False

        # Get resume
        response = requests.get(f"{API_BASE}/resumes/{resume_data['resume_id']}", timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            print("✅ Resume retrieved successfully")
        else:
            print(f"❌ Resume retrieval failed: {response.status_code}")
            return False

        # List resumes
        response = requests.get(f"{API_BASE}/resumes?limit=10", timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            resumes = response.json()
            print(f"✅ Listed {len(resumes)} resumes")
        else:
            print(f"❌ Resume listing failed: {response.status_code}")
            return False

        return True

    except Exception as e:
        print(f"❌ Resume management error: {str(e)}")
        return False

def test_job_management():
    """Test job CRUD operations."""
    print("🔧 Testing job management...")

    job_data = create_test_job()

    try:
        # Create job
        response = requests.post(f"{API_BASE}/jobs", json=job_data, timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            print("✅ Job created successfully")
        else:
            print(f"❌ Job creation failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False

        # Get job
        response = requests.get(f"{API_BASE}/jobs/{job_data['job_id']}", timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            print("✅ Job retrieved successfully")
        else:
            print(f"❌ Job retrieval failed: {response.status_code}")
            return False

        return True

    except Exception as e:
        print(f"❌ Job management error: {str(e)}")
        return False

def test_matching():
    """Test job matching functionality."""
    print("🔧 Testing job matching...")

    try:
        # Test resume-to-job matching
        match_request = {
            "resume_id": "test_resume_001",
            "limit": 5,
            "min_score": 0.3,
            "include_explanation": True
        }

        response = requests.post(f"{API_BASE}/match", json=match_request, timeout=TEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Found {data['total_count']} matches")
            print(f"   Processing time: {data['processing_time_ms']:.2f}ms")
        else:
            print(f"❌ Matching failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False

        # Test reverse matching (job-to-candidates)
        response = requests.post(
            f"{API_BASE}/match/reverse?job_id=test_job_001&limit=5&min_score=0.3",
            timeout=TEST_TIMEOUT
        )
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Found {data['total_count']} candidate matches")
        else:
            print(f"❌ Reverse matching failed: {response.status_code}")

        return True

    except Exception as e:
        print(f"❌ Matching error: {str(e)}")
        return False

def test_negotiation_creation():
    """Test negotiation session creation."""
    print("🔧 Testing negotiation creation...")

    try:
        negotiation_request = {
            "job_id": "test_job_001",
            "resume_id": "test_resume_001",
            "require_mediator": True,
            "negotiation_strategy": "balanced"
        }

        response = requests.post(
            f"{API_BASE}/negotiations",
            json=negotiation_request,
            timeout=TEST_TIMEOUT
        )

        if response.status_code == 200:
            data = response.json()
            session_id = data["session_id"]
            print(f"✅ Negotiation session created: {session_id}")
            print(f"   Status: {data['status']}")
            print(f"   Participants: {len(data['participants'])}")
            return session_id
        else:
            print(f"❌ Negotiation creation failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return None

    except Exception as e:
        print(f"❌ Negotiation creation error: {str(e)}")
        return None

def test_session_info(session_id: str):
    """Test session information retrieval."""
    print(f"🔧 Testing session info for {session_id}...")

    try:
        response = requests.get(f"{API_BASE}/negotiations/{session_id}", timeout=TEST_TIMEOUT)

        if response.status_code == 200:
            data = response.json()
            print(f"✅ Session info retrieved:")
            print(f"   Phase: {data['phase']}")
            print(f"   Status: {data['status']}")
            print(f"   Duration: {data['duration_minutes']:.2f} minutes")
            print(f"   Messages: {data['message_count']}")
            return True
        else:
            print(f"❌ Session info failed: {response.status_code}")
            return False

    except Exception as e:
        print(f"❌ Session info error: {str(e)}")
        return False

def test_system_analytics():
    """Test system analytics endpoint."""
    print("🔧 Testing system analytics...")

    try:
        response = requests.get(f"{API_BASE}/analytics/system", timeout=TEST_TIMEOUT)

        if response.status_code == 200:
            data = response.json()
            print(f"✅ System analytics retrieved:")
            print(f"   Active sessions: {data['active_sessions']}")
            print(f"   Total negotiations: {data['total_negotiations']}")
            print(f"   Success rate: {data['success_rate']:.2%}")
            return True
        else:
            print(f"❌ System analytics failed: {response.status_code}")
            return False

    except Exception as e:
        print(f"❌ System analytics error: {str(e)}")
        return False

def main():
    """Run all API tests."""
    print("🚀 Starting FastAPI Resume Matcher tests...")
    print("=" * 60)

    # Wait for API to start up
    print("⏳ Waiting for API to start...")
    time.sleep(5)

    tests_passed = 0
    total_tests = 0

    # Test 1: Health check
    total_tests += 1
    if test_api_health():
        tests_passed += 1

    print("-" * 40)

    # Test 2: Resume management
    total_tests += 1
    if test_resume_management():
        tests_passed += 1

    print("-" * 40)

    # Test 3: Job management
    total_tests += 1
    if test_job_management():
        tests_passed += 1

    print("-" * 40)

    # Test 4: Matching
    total_tests += 1
    if test_matching():
        tests_passed += 1

    print("-" * 40)

    # Test 5: Negotiation creation
    total_tests += 1
    session_id = test_negotiation_creation()
    if session_id:
        tests_passed += 1

        # Test 6: Session info (depends on negotiation creation)
        total_tests += 1
        if test_session_info(session_id):
            tests_passed += 1
    else:
        total_tests += 1  # Count the skipped session info test

    print("-" * 40)

    # Test 7: System analytics
    total_tests += 1
    if test_system_analytics():
        tests_passed += 1

    print("=" * 60)
    print(f"🎯 Tests completed: {tests_passed}/{total_tests} passed")

    if tests_passed == total_tests:
        print("✅ All tests passed! API is working correctly.")
    else:
        print(f"❌ {total_tests - tests_passed} tests failed. Check the output above.")

    return tests_passed == total_tests

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)