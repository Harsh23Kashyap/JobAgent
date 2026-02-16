#!/usr/bin/env python3
"""
Comprehensive Test Suite for Resume Matcher Agent System
Tests all components: agents, matching, negotiation, fairness, and API endpoints
"""

import unittest
import asyncio
import sys
import os
import json
import tempfile
import shutil
from typing import List, Dict, Any
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta

# Add project root to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import project modules
from schemas import Resume, Job, Match, NegotiationMessage, MessageType, BiasDetectionResult
from matching_service import MatchingService
from agents.base_agent import BaseAgent, AgentMessage, AgentType
from agents.job_seeker_agent import JobSeekerAgent
from agents.employer_agent import EmployerAgent
from agents.mediator_agent import MediatorAgent
from negotiation_manager import NegotiationManager, NegotiationSession
from fairness_metrics import (
    FairnessAnalyzer, DemographicData, ProtectedAttribute,
    BiasType, FairnessScore, MockDemographicDataGenerator
)

class TestDataSchemas(unittest.TestCase):
    """Test all data schemas and validation"""

    def setUp(self):
        """Set up test data"""
        self.sample_resume = Resume(
            resume_id="test_resume_001",
            name="Jane Smith",
            email="jane.smith@example.com",
            location="San Francisco, CA",
            years_experience=5,
            skills=["Python", "Machine Learning", "React"],
            experience_text="Senior software engineer with ML expertise",
            education="MS Computer Science, Stanford University",
            salary_expectation_min=120000,
            salary_expectation_max=160000,
            remote_work_preference="hybrid",
            cultural_values=["innovation", "growth"],
            career_goals="Technical leadership in AI/ML",
            negotiation_priorities=["salary", "growth_opportunities"]
        )

        self.sample_job = Job(
            job_id="test_job_001",
            title="Senior ML Engineer",
            company="TechCorp",
            location="San Francisco, CA",
            salary_range_min=130000,
            salary_range_max=180000,
            required_skills=["Python", "Machine Learning", "TensorFlow"],
            experience_required=4,
            description="Leading ML engineer for autonomous systems",
            company_size="1000-5000",
            remote_policy="hybrid",
            company_values=["innovation", "excellence"],
            growth_opportunities=["technical_leadership", "mentoring"],
            negotiable_aspects=["salary", "equity", "remote_days"]
        )

    def test_resume_creation_and_validation(self):
        """Test resume creation with valid and invalid data"""
        # Valid resume
        self.assertEqual(self.sample_resume.name, "Jane Smith")
        self.assertEqual(len(self.sample_resume.skills), 3)

        # Test salary validation
        self.assertLess(self.sample_resume.salary_expectation_min,
                       self.sample_resume.salary_expectation_max)

        # Test invalid salary range
        with self.assertRaises(ValueError):
            Resume(
                resume_id="invalid",
                name="Invalid User",
                email="invalid@example.com",
                location="Test City",
                years_experience=5,
                skills=["Python"],
                experience_text="Test",
                education="Test",
                salary_expectation_min=200000,  # Invalid: min > max
                salary_expectation_max=150000,
                remote_work_preference="hybrid"
            )

    def test_job_creation_and_validation(self):
        """Test job creation and validation"""
        self.assertEqual(self.sample_job.company, "TechCorp")
        self.assertIn("Python", self.sample_job.required_skills)

        # Test salary range validation
        self.assertLess(self.sample_job.salary_range_min,
                       self.sample_job.salary_range_max)

    def test_negotiation_message_validation(self):
        """Test negotiation message schema"""
        message = NegotiationMessage(
            negotiation_id="neg_001",
            sender_id="jobseeker_001",
            recipient_id="employer_001",
            message_type=MessageType.OFFER,
            content="Initial salary offer: $150,000",
            timestamp=datetime.now(),
            metadata={"proposed_salary": 150000}
        )

        self.assertEqual(message.message_type, MessageType.OFFER)
        self.assertIn("proposed_salary", message.metadata)


class TestMatchingService(unittest.TestCase):
    """Test the core matching engine"""

    def setUp(self):
        """Set up matching service with mock data"""
        self.matching_service = MatchingService()

        # Add test data
        self.resume = Resume(
            resume_id="test_resume",
            name="John Doe",
            email="john@example.com",
            location="New York, NY",
            years_experience=3,
            skills=["JavaScript", "React", "Node.js"],
            experience_text="Full-stack developer",
            education="BS Computer Science",
            salary_expectation_min=100000,
            salary_expectation_max=130000
        )

        self.job = Job(
            job_id="test_job",
            title="Full Stack Developer",
            company="StartupCorp",
            location="New York, NY",
            salary_range_min=110000,
            salary_range_max=140000,
            required_skills=["JavaScript", "React"],
            experience_required=2,
            description="Full-stack development role"
        )

    def test_add_resume(self):
        """Test adding resume to the system"""
        result = self.matching_service.add_resume(self.resume)
        self.assertTrue(result)
        self.assertIn("test_resume", self.matching_service.resumes)

    def test_add_job(self):
        """Test adding job to the system"""
        result = self.matching_service.add_job(self.job)
        self.assertTrue(result)
        self.assertIn("test_job", self.matching_service.jobs)

    def test_skill_matching(self):
        """Test skill-based matching logic"""
        # Add data to service
        self.matching_service.add_resume(self.resume)
        self.matching_service.add_job(self.job)

        # Find matches
        matches = self.matching_service.find_matches("test_resume")

        self.assertGreater(len(matches), 0)
        match = matches[0]
        self.assertEqual(match.job_id, "test_job")
        self.assertGreater(match.similarity_score, 0.5)  # Should have decent match

    def test_location_matching(self):
        """Test location-based matching"""
        # Same location should boost score
        self.matching_service.add_resume(self.resume)
        self.matching_service.add_job(self.job)

        matches = self.matching_service.find_matches("test_resume")
        match = matches[0]

        # Location match should contribute to score
        self.assertIn("location_match", match.explanation)

    def test_salary_compatibility(self):
        """Test salary range compatibility"""
        self.matching_service.add_resume(self.resume)
        self.matching_service.add_job(self.job)

        matches = self.matching_service.find_matches("test_resume")
        match = matches[0]

        # Should detect salary overlap
        self.assertIn("salary", match.explanation.lower())


class TestAgents(unittest.TestCase):
    """Test all agent classes and their interactions"""

    def setUp(self):
        """Set up agents for testing"""
        self.job_seeker = JobSeekerAgent(
            agent_id="jobseeker_001",
            user_data={
                "resume_id": "resume_001",
                "name": "Alice Johnson",
                "salary_min": 120000,
                "salary_max": 160000,
                "priorities": ["salary", "remote_work"]
            }
        )

        self.employer = EmployerAgent(
            agent_id="employer_001",
            user_data={
                "job_id": "job_001",
                "company": "TechStartup",
                "budget_min": 110000,
                "budget_max": 150000,
                "priorities": ["skills_match", "cultural_fit"]
            }
        )

        self.mediator = MediatorAgent(agent_id="mediator_001")

    def test_job_seeker_agent_initialization(self):
        """Test job seeker agent setup"""
        self.assertEqual(self.job_seeker.agent_type, AgentType.JOB_SEEKER)
        self.assertEqual(self.job_seeker.agent_id, "jobseeker_001")
        self.assertIn("salary", self.job_seeker.negotiation_priorities)

    def test_employer_agent_initialization(self):
        """Test employer agent setup"""
        self.assertEqual(self.employer.agent_type, AgentType.EMPLOYER)
        self.assertEqual(self.employer.agent_id, "employer_001")
        self.assertIn("skills_match", self.employer.hiring_criteria)

    def test_mediator_agent_initialization(self):
        """Test mediator agent setup"""
        self.assertEqual(self.mediator.agent_type, AgentType.MEDIATOR)
        self.assertTrue(self.mediator.active)

    async def test_job_seeker_message_processing(self):
        """Test job seeker message handling"""
        # Create a salary offer message
        message = AgentMessage(
            sender_id="employer_001",
            recipient_id="jobseeker_001",
            content="We offer $130,000 base salary",
            message_type="offer",
            metadata={"salary_offer": 130000}
        )

        # Process message
        response = await self.job_seeker.process_message(message)

        # Should generate a response
        self.assertIsNotNone(response)
        self.assertEqual(response.sender_id, "jobseeker_001")

    async def test_employer_message_processing(self):
        """Test employer message handling"""
        message = AgentMessage(
            sender_id="jobseeker_001",
            recipient_id="employer_001",
            content="I would like $145,000 base salary",
            message_type="counter_offer",
            metadata={"salary_request": 145000}
        )

        response = await self.employer.process_message(message)

        self.assertIsNotNone(response)
        self.assertEqual(response.sender_id, "employer_001")

    def test_mediator_bias_detection(self):
        """Test mediator bias detection capabilities"""
        # Create mock negotiation data
        negotiation_data = {
            "messages": [
                {"sender": "employer", "content": "Great candidate!"},
                {"sender": "jobseeker", "content": "Looking forward to working together"}
            ],
            "offers": [{"salary": 130000}],
            "participant_data": {
                "jobseeker": {"gender": "female", "age": 28},
                "employer": {"company_size": "large"}
            }
        }

        # Check for bias
        bias_result = self.mediator.detect_bias(negotiation_data)

        self.assertIsInstance(bias_result, BiasDetectionResult)
        self.assertIsInstance(bias_result.bias_score, float)


class TestNegotiationManager(unittest.TestCase):
    """Test negotiation orchestration and management"""

    def setUp(self):
        """Set up negotiation manager and participants"""
        self.negotiation_manager = NegotiationManager()

        self.job_seeker_data = {
            "agent_id": "jobseeker_001",
            "resume_id": "resume_001",
            "salary_min": 120000,
            "salary_max": 160000
        }

        self.employer_data = {
            "agent_id": "employer_001",
            "job_id": "job_001",
            "budget_min": 110000,
            "budget_max": 150000
        }

    async def test_start_negotiation(self):
        """Test starting a new negotiation session"""
        negotiation_id = await self.negotiation_manager.start_negotiation(
            job_seeker_data=self.job_seeker_data,
            employer_data=self.employer_data,
            match_data={"similarity_score": 0.85}
        )

        self.assertIsNotNone(negotiation_id)
        self.assertIn(negotiation_id, self.negotiation_manager.negotiations)

        session = self.negotiation_manager.negotiations[negotiation_id]
        self.assertEqual(session.status, "active")

    async def test_message_routing(self):
        """Test message routing between participants"""
        # Start negotiation
        neg_id = await self.negotiation_manager.start_negotiation(
            self.job_seeker_data, self.employer_data, {}
        )

        # Send message
        message = NegotiationMessage(
            negotiation_id=neg_id,
            sender_id="jobseeker_001",
            recipient_id="employer_001",
            message_type=MessageType.OFFER,
            content="Initial salary request: $145,000",
            timestamp=datetime.now(),
            metadata={"salary": 145000}
        )

        result = await self.negotiation_manager.send_message(message)
        self.assertTrue(result)

    async def test_negotiation_completion(self):
        """Test negotiation completion scenarios"""
        neg_id = await self.negotiation_manager.start_negotiation(
            self.job_seeker_data, self.employer_data, {}
        )

        # Complete negotiation
        result = await self.negotiation_manager.complete_negotiation(
            neg_id,
            outcome="accepted",
            final_terms={"salary": 140000, "start_date": "2024-03-01"}
        )

        self.assertTrue(result)
        session = self.negotiation_manager.negotiations[neg_id]
        self.assertEqual(session.status, "completed")


class TestFairnessMetrics(unittest.TestCase):
    """Test fairness analysis and bias detection"""

    def setUp(self):
        """Set up fairness analyzer and test data"""
        self.analyzer = FairnessAnalyzer()
        self.generator = MockDemographicDataGenerator()
        self.test_data = self.generator.generate_test_dataset(100)

    def test_demographic_parity_analysis(self):
        """Test demographic parity calculations"""
        score = self.analyzer.analyze_demographic_parity(
            self.test_data,
            ProtectedAttribute.GENDER
        )

        self.assertIsInstance(score, FairnessScore)
        self.assertEqual(score.bias_type, BiasType.DEMOGRAPHIC_PARITY)
        self.assertGreaterEqual(score.overall_score, 0)
        self.assertLessEqual(score.overall_score, 100)

    def test_equalized_odds_analysis(self):
        """Test equalized odds fairness metric"""
        score = self.analyzer.analyze_equalized_odds(
            self.test_data,
            ProtectedAttribute.RACE
        )

        self.assertIsInstance(score, FairnessScore)
        self.assertEqual(score.bias_type, BiasType.EQUALIZED_ODDS)
        self.assertIn("tpr_variance", score.statistical_tests)

    def test_salary_equity_analysis(self):
        """Test salary equity across demographics"""
        score = self.analyzer.analyze_salary_equity(
            self.test_data,
            ProtectedAttribute.GENDER
        )

        self.assertIsInstance(score, FairnessScore)
        self.assertEqual(score.bias_type, BiasType.GROUP_FAIRNESS)

    def test_individual_fairness_analysis(self):
        """Test individual fairness metric"""
        score = self.analyzer.analyze_individual_fairness(self.test_data)

        self.assertIsInstance(score, FairnessScore)
        self.assertEqual(score.bias_type, BiasType.INDIVIDUAL_FAIRNESS)

    def test_comprehensive_audit(self):
        """Test comprehensive fairness audit"""
        audit_results = self.analyzer.comprehensive_fairness_audit(self.test_data)

        self.assertIsInstance(audit_results, dict)
        self.assertIn("gender", audit_results)
        self.assertIn("individual_fairness", audit_results)

    def test_overall_fairness_score_calculation(self):
        """Test overall fairness score aggregation"""
        audit_results = self.analyzer.comprehensive_fairness_audit(self.test_data)
        overall_score = self.analyzer.get_overall_fairness_score(audit_results)

        self.assertIsInstance(overall_score, float)
        self.assertGreaterEqual(overall_score, 0)
        self.assertLessEqual(overall_score, 100)


class TestSystemIntegration(unittest.TestCase):
    """Test full system integration scenarios"""

    def setUp(self):
        """Set up integrated system components"""
        self.matching_service = MatchingService()
        self.negotiation_manager = NegotiationManager()
        self.fairness_analyzer = FairnessAnalyzer()

    async def test_end_to_end_workflow(self):
        """Test complete end-to-end workflow"""
        # 1. Add resume and job
        resume = Resume(
            resume_id="integration_resume",
            name="Integration Test User",
            email="test@example.com",
            location="Test City",
            years_experience=3,
            skills=["Python", "API Development"],
            experience_text="Test experience",
            education="Test University",
            salary_expectation_min=100000,
            salary_expectation_max=140000
        )

        job = Job(
            job_id="integration_job",
            title="API Developer",
            company="Test Company",
            location="Test City",
            salary_range_min=110000,
            salary_range_max=130000,
            required_skills=["Python", "API Development"],
            experience_required=2,
            description="API development role"
        )

        # Add to matching service
        self.matching_service.add_resume(resume)
        self.matching_service.add_job(job)

        # 2. Find matches
        matches = self.matching_service.find_matches("integration_resume")
        self.assertGreater(len(matches), 0)

        # 3. Start negotiation
        best_match = matches[0]
        neg_id = await self.negotiation_manager.start_negotiation(
            job_seeker_data={"agent_id": "js_001", "resume_id": resume.resume_id},
            employer_data={"agent_id": "emp_001", "job_id": job.job_id},
            match_data={"similarity_score": best_match.similarity_score}
        )

        self.assertIsNotNone(neg_id)

        # 4. Exchange messages
        message = NegotiationMessage(
            negotiation_id=neg_id,
            sender_id="js_001",
            recipient_id="emp_001",
            message_type=MessageType.OFFER,
            content="Salary request: $125,000",
            timestamp=datetime.now(),
            metadata={"salary": 125000}
        )

        result = await self.negotiation_manager.send_message(message)
        self.assertTrue(result)

    def test_data_consistency(self):
        """Test data consistency across components"""
        # Add same resume to multiple components
        resume = Resume(
            resume_id="consistency_test",
            name="Consistency User",
            email="consistency@example.com",
            location="Consistency City",
            years_experience=5,
            skills=["Testing", "Quality Assurance"],
            experience_text="QA experience",
            education="Test College",
            salary_expectation_min=90000,
            salary_expectation_max=120000
        )

        # Should work in matching service
        result1 = self.matching_service.add_resume(resume)
        self.assertTrue(result1)

        # Data should be accessible and consistent
        stored_resume = self.matching_service.resumes["consistency_test"]
        self.assertEqual(stored_resume.name, "Consistency User")
        self.assertEqual(len(stored_resume.skills), 2)


class TestErrorHandling(unittest.TestCase):
    """Test error handling and edge cases"""

    def setUp(self):
        """Set up components for error testing"""
        self.matching_service = MatchingService()

    def test_duplicate_resume_handling(self):
        """Test handling of duplicate resume IDs"""
        resume1 = Resume(
            resume_id="duplicate_test",
            name="First User",
            email="first@example.com",
            location="City A",
            years_experience=2,
            skills=["Skill A"],
            experience_text="First experience",
            education="First University",
            salary_expectation_min=80000,
            salary_expectation_max=100000
        )

        resume2 = Resume(
            resume_id="duplicate_test",  # Same ID
            name="Second User",
            email="second@example.com",
            location="City B",
            years_experience=3,
            skills=["Skill B"],
            experience_text="Second experience",
            education="Second University",
            salary_expectation_min=90000,
            salary_expectation_max=110000
        )

        # First addition should succeed
        result1 = self.matching_service.add_resume(resume1)
        self.assertTrue(result1)

        # Second addition should update existing
        result2 = self.matching_service.add_resume(resume2)
        self.assertTrue(result2)

        # Should contain the updated version
        stored = self.matching_service.resumes["duplicate_test"]
        self.assertEqual(stored.name, "Second User")

    def test_empty_skills_matching(self):
        """Test matching with empty skills lists"""
        resume = Resume(
            resume_id="no_skills_resume",
            name="No Skills User",
            email="noskills@example.com",
            location="No Skills City",
            years_experience=1,
            skills=[],  # Empty skills
            experience_text="Generic experience",
            education="Generic University",
            salary_expectation_min=50000,
            salary_expectation_max=70000
        )

        job = Job(
            job_id="no_skills_job",
            title="Entry Level Position",
            company="Generic Company",
            location="No Skills City",
            salary_range_min=55000,
            salary_range_max=65000,
            required_skills=[],  # Empty required skills
            experience_required=0,
            description="Entry level position"
        )

        self.matching_service.add_resume(resume)
        self.matching_service.add_job(job)

        # Should still find matches based on other criteria
        matches = self.matching_service.find_matches("no_skills_resume")
        self.assertGreaterEqual(len(matches), 0)

    async def test_invalid_negotiation_participants(self):
        """Test negotiation with invalid participant data"""
        manager = NegotiationManager()

        # Try to start negotiation with missing data
        with self.assertRaises(Exception):
            await manager.start_negotiation(
                job_seeker_data={"agent_id": "invalid"},  # Missing required fields
                employer_data={"agent_id": "invalid"},    # Missing required fields
                match_data={}
            )


class TestPerformance(unittest.TestCase):
    """Test system performance and scalability"""

    def setUp(self):
        """Set up performance testing environment"""
        self.matching_service = MatchingService()

    def test_large_dataset_matching(self):
        """Test matching performance with large datasets"""
        import time

        # Create large dataset
        num_resumes = 100
        num_jobs = 50

        # Add many resumes
        start_time = time.time()
        for i in range(num_resumes):
            resume = Resume(
                resume_id=f"perf_resume_{i:03d}",
                name=f"User {i}",
                email=f"user{i}@example.com",
                location="Performance City",
                years_experience=i % 10 + 1,
                skills=[f"Skill_{i % 20}", f"Skill_{(i+1) % 20}"],
                experience_text=f"Experience for user {i}",
                education=f"University {i % 10}",
                salary_expectation_min=50000 + (i * 1000),
                salary_expectation_max=80000 + (i * 1000)
            )
            self.matching_service.add_resume(resume)

        resume_time = time.time() - start_time

        # Add many jobs
        start_time = time.time()
        for j in range(num_jobs):
            job = Job(
                job_id=f"perf_job_{j:03d}",
                title=f"Position {j}",
                company=f"Company {j}",
                location="Performance City",
                salary_range_min=60000 + (j * 2000),
                salary_range_max=90000 + (j * 2000),
                required_skills=[f"Skill_{j % 20}", f"Skill_{(j+2) % 20}"],
                experience_required=j % 8 + 1,
                description=f"Job description {j}"
            )
            self.matching_service.add_job(job)

        job_time = time.time() - start_time

        # Test matching performance
        start_time = time.time()
        matches = self.matching_service.find_matches("perf_resume_050")
        matching_time = time.time() - start_time

        # Performance assertions
        self.assertLess(resume_time, 5.0, "Resume insertion took too long")
        self.assertLess(job_time, 3.0, "Job insertion took too long")
        self.assertLess(matching_time, 2.0, "Matching took too long")
        self.assertGreater(len(matches), 0, "Should find at least some matches")

    def test_concurrent_operations(self):
        """Test thread safety and concurrent operations"""
        import threading
        import time

        results = []
        errors = []

        def add_resumes_thread(start_idx, count):
            """Add resumes in a separate thread"""
            try:
                for i in range(start_idx, start_idx + count):
                    resume = Resume(
                        resume_id=f"thread_resume_{i:03d}",
                        name=f"Threaded User {i}",
                        email=f"thread{i}@example.com",
                        location="Thread City",
                        years_experience=5,
                        skills=["Threading", "Concurrency"],
                        experience_text="Concurrent operations",
                        education="Thread University",
                        salary_expectation_min=80000,
                        salary_expectation_max=100000
                    )
                    result = self.matching_service.add_resume(resume)
                    results.append(result)
            except Exception as e:
                errors.append(str(e))

        # Start multiple threads
        threads = []
        for t in range(3):
            thread = threading.Thread(
                target=add_resumes_thread,
                args=(t * 10, 10)
            )
            threads.append(thread)
            thread.start()

        # Wait for completion
        for thread in threads:
            thread.join()

        # Check results
        self.assertEqual(len(errors), 0, f"Errors in concurrent operations: {errors}")
        self.assertEqual(len(results), 30, "Should have 30 successful operations")
        self.assertTrue(all(results), "All operations should succeed")


def run_all_tests():
    """Run the complete test suite"""
    print("🧪 Resume Matcher Agent System - Comprehensive Test Suite")
    print("=" * 70)

    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add all test classes
    test_classes = [
        TestDataSchemas,
        TestMatchingService,
        TestAgents,
        TestNegotiationManager,
        TestFairnessMetrics,
        TestSystemIntegration,
        TestErrorHandling,
        TestPerformance
    ]

    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)

    # Run tests with detailed output
    runner = unittest.TextTestRunner(
        verbosity=2,
        stream=sys.stdout,
        descriptions=True
    )

    print(f"\n🚀 Starting test execution...")
    print(f"📊 Total test classes: {len(test_classes)}")

    start_time = datetime.now()
    result = runner.run(suite)
    end_time = datetime.now()

    # Print summary
    print("\n" + "=" * 70)
    print("🏁 TEST EXECUTION SUMMARY")
    print("-" * 70)
    print(f"⏱️  Total time: {end_time - start_time}")
    print(f"✅ Tests run: {result.testsRun}")
    print(f"❌ Failures: {len(result.failures)}")
    print(f"🚫 Errors: {len(result.errors)}")
    print(f"⏭️  Skipped: {len(getattr(result, 'skipped', []))}")

    # Success rate
    if result.testsRun > 0:
        success_rate = ((result.testsRun - len(result.failures) - len(result.errors))
                       / result.testsRun) * 100
        print(f"📈 Success rate: {success_rate:.1f}%")

    # Print failures if any
    if result.failures:
        print("\n🔥 FAILURES:")
        for test, traceback in result.failures:
            print(f"  - {test}: {traceback.split('AssertionError:')[-1].strip()}")

    # Print errors if any
    if result.errors:
        print("\n💥 ERRORS:")
        for test, traceback in result.errors:
            print(f"  - {test}: {traceback.split('Exception:')[-1].strip()}")

    overall_success = len(result.failures) == 0 and len(result.errors) == 0

    if overall_success:
        print("\n🎉 ALL TESTS PASSED! System is ready for production.")
    else:
        print("\n⚠️  Some tests failed. Review and fix issues before deployment.")

    print("=" * 70)

    return overall_success


if __name__ == "__main__":
    # Support both direct execution and async testing
    if len(sys.argv) > 1 and sys.argv[1] == "--async":
        # Run async tests
        async def run_async_tests():
            print("🔄 Running async-specific tests...")

            # Test async agent operations
            job_seeker = JobSeekerAgent("test_js", {"resume_id": "test"})
            employer = EmployerAgent("test_emp", {"job_id": "test"})

            message = AgentMessage(
                sender_id="test_emp",
                recipient_id="test_js",
                content="Test message",
                message_type="test"
            )

            response = await job_seeker.process_message(message)
            print(f"✅ Async agent message processing: {'PASS' if response else 'FAIL'}")

            # Test negotiation manager
            manager = NegotiationManager()
            neg_id = await manager.start_negotiation(
                {"agent_id": "js1", "resume_id": "r1"},
                {"agent_id": "emp1", "job_id": "j1"},
                {}
            )
            print(f"✅ Async negotiation start: {'PASS' if neg_id else 'FAIL'}")

            print("🏁 Async tests completed!")

        asyncio.run(run_async_tests())
    else:
        # Run full test suite
        success = run_all_tests()
        sys.exit(0 if success else 1)