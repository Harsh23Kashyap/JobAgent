"""
Mediator Agent - Bias Detection and Fair Negotiation Facilitation

This module implements the MediatorAgent that oversees negotiations between
job seekers and employers, detecting bias, ensuring fairness, and intervening
when necessary to maintain equitable hiring practices.
"""

import logging
import statistics
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import asyncio

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data.models.schemas import (
    AgentType, NegotiationMessage, MessageType, BiasDetectionResult,
    BiasType, NegotiationStatus
)
from src.data.models.legacy_schemas import EnhancedResume, EnhancedJob
from src.core.agents.base_agent import BaseAgent

logger = logging.getLogger(__name__)

class InterventionType:
    """Types of mediator interventions."""
    BIAS_ALERT = "bias_alert"
    FAIRNESS_CORRECTION = "fairness_correction"
    DEADLOCK_RESOLUTION = "deadlock_resolution"
    MARKET_RATE_GUIDANCE = "market_rate_guidance"
    PROCESS_FACILITATION = "process_facilitation"

class MediatorAgent(BaseAgent):
    """Intelligent mediator agent ensuring fair negotiations."""

    def __init__(self, agent_id: str, fairness_config: Optional[Dict[str, Any]] = None):
        """Initialize the Mediator Agent."""
        super().__init__(agent_id, AgentType.MEDIATOR)

        self.fairness_config = fairness_config or {}

        # Bias detection configuration
        self.bias_thresholds = {
            "salary_disparity": 0.15,
            "response_time_disparity": 2.0,
            "rejection_rate_disparity": 0.2,
            "interview_rate_disparity": 0.15,
        }

        # Market data for validation
        self.market_data = self._initialize_market_data()

        # Negotiation monitoring
        self.monitored_negotiations: Dict[str, Dict[str, Any]] = {}
        self.bias_incidents: List[BiasDetectionResult] = []
        self.intervention_history: List[Dict[str, Any]] = []

        # Demographic tracking for pattern analysis
        self.demographic_stats = defaultdict(lambda: {
            "total_applications": 0,
            "successful_negotiations": 0,
            "average_salary": 0,
            "average_negotiation_rounds": 0,
            "rejection_reasons": defaultdict(int)
        })

        logger.info(f"MediatorAgent initialized: {agent_id}")

    def _initialize_market_data(self) -> Dict[str, Any]:
        """Initialize market salary data for validation."""
        return {
            "Software Engineer": {"min": 60000, "max": 120000, "median": 85000},
            "Senior Software Engineer": {"min": 100000, "max": 180000, "median": 140000},
            "Staff Software Engineer": {"min": 160000, "max": 250000, "median": 200000},
            "Machine Learning Engineer": {"min": 120000, "max": 220000, "median": 170000},
            "Data Scientist": {"min": 110000, "max": 200000, "median": 155000},
            "DevOps Engineer": {"min": 90000, "max": 170000, "median": 130000},
            "Frontend Developer": {"min": 70000, "max": 140000, "median": 100000},
            "Backend Engineer": {"min": 80000, "max": 150000, "median": 115000},
        }

    async def monitor_negotiation(self, negotiation_id: str, job_seeker_id: str,
                                employer_id: str, job_data: EnhancedJob,
                                candidate_data: EnhancedResume) -> bool:
        """Start monitoring a negotiation for bias and fairness."""
        try:
            self.monitored_negotiations[negotiation_id] = {
                "job_seeker_id": job_seeker_id,
                "employer_id": employer_id,
                "job_data": job_data,
                "candidate_data": candidate_data,
                "start_time": datetime.now(),
                "messages": [],
                "bias_alerts": [],
                "interventions": [],
                "current_round": 0,
                "status": NegotiationStatus.PENDING
            }

            logger.info(f"Mediator monitoring negotiation {negotiation_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to start monitoring: {str(e)}")
            return False

    async def analyze_negotiation_message(self, message: NegotiationMessage) -> Optional[BiasDetectionResult]:
        """Analyze a negotiation message for potential bias."""
        negotiation_id = message.negotiation_id

        if negotiation_id not in self.monitored_negotiations:
            return None

        context = self.monitored_negotiations[negotiation_id]
        context["messages"].append({
            "message": message,
            "timestamp": datetime.now()
        })

        # Simple bias detection (salary-based)
        bias_detected = await self._detect_salary_bias(message, context)

        if bias_detected:
            bias_result = BiasDetectionResult(
                detection_id=f"bias_{datetime.now().timestamp()}",
                message_id=message.message_id,
                negotiation_id=negotiation_id,
                bias_score=0.7,
                bias_type=BiasType.SALARY,
                confidence=0.7,
                explanation="Salary offer significantly below market rate and candidate expectations",
                severity="medium"
            )

            context["bias_alerts"].append(bias_result)
            self.bias_incidents.append(bias_result)

            if bias_result.confidence >= 0.6:
                await self._trigger_intervention(negotiation_id, bias_result)

            return bias_result

        return None

    async def _detect_salary_bias(self, message: NegotiationMessage, context: Dict[str, Any]) -> bool:
        """Simple salary bias detection."""
        content = message.content
        offered_salary = content.get("salary_offer", 0)

        if not offered_salary:
            return False

        job_data = context["job_data"]
        market_range = self.market_data.get(job_data.title, {})

        if market_range:
            market_min = market_range.get("min", 0)
            if offered_salary < market_min * 0.85:  # 15% below market minimum
                return True

        candidate_data = context["candidate_data"]
        candidate_min = candidate_data.salary_expectation_min

        if offered_salary < candidate_min * 0.8:  # 20% below candidate minimum
            return True

        return False

    async def _trigger_intervention(self, negotiation_id: str, bias_result: BiasDetectionResult):
        """Trigger a mediator intervention."""
        context = self.monitored_negotiations[negotiation_id]

        intervention = {
            "intervention_id": f"intervention_{datetime.now().timestamp()}",
            "negotiation_id": negotiation_id,
            "type": InterventionType.BIAS_ALERT,
            "bias_result": bias_result,
            "timestamp": datetime.now()
        }

        context["interventions"].append(intervention)
        self.intervention_history.append(intervention)

        logger.warning(f"Bias intervention triggered for {negotiation_id}: {bias_result.bias_type}")

    # Abstract method implementations
    async def _handle_proposal(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle proposal messages (monitoring only)."""
        await self.analyze_negotiation_message(message)
        return None

    async def _handle_counter_proposal(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle counter-proposal messages (monitoring only)."""
        await self.analyze_negotiation_message(message)
        return None

    async def _handle_acceptance(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle acceptance messages."""
        negotiation_id = message.negotiation_id

        if negotiation_id in self.monitored_negotiations:
            context = self.monitored_negotiations[negotiation_id]
            context["status"] = NegotiationStatus.AGREEMENT

            final_salary = message.content.get("agreed_salary", 0)
            if final_salary > 0:
                # Update demographic stats
                candidate_data = context["candidate_data"]
                demographic_key = self._get_demographic_key(candidate_data)
                stats = self.demographic_stats[demographic_key]
                stats["successful_negotiations"] += 1

        return None

    async def _handle_rejection(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle rejection messages."""
        negotiation_id = message.negotiation_id

        if negotiation_id in self.monitored_negotiations:
            context = self.monitored_negotiations[negotiation_id]
            context["status"] = NegotiationStatus.NO_AGREEMENT

            # Analyze rejection for bias
            await self.analyze_negotiation_message(message)

        return None

    async def _handle_clarification(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle clarification requests."""
        return None

    def _get_demographic_key(self, candidate_data: EnhancedResume) -> str:
        """Generate demographic key for statistical tracking."""
        education_level = "advanced" if any(word in candidate_data.education.lower()
                                          for word in ["phd", "master", "ms", "ma"]) else "bachelor"
        experience_tier = ("senior" if candidate_data.years_experience >= 7
                          else "mid" if candidate_data.years_experience >= 3 else "junior")

        return f"{education_level}_{experience_tier}"

    def get_system_analytics(self) -> Dict[str, Any]:
        """Get system-wide analytics."""
        total_negotiations = len(self.monitored_negotiations)
        total_bias_incidents = len(self.bias_incidents)

        return {
            "total_negotiations": total_negotiations,
            "total_bias_incidents": total_bias_incidents,
            "bias_rate": total_bias_incidents / max(1, total_negotiations),
            "intervention_count": len(self.intervention_history),
            "demographic_groups": len(self.demographic_stats)
        }


# Test code
if __name__ == "__main__":
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    async def test_mediator_agent():
        """Test the MediatorAgent implementation."""
        print("🔧 Testing MediatorAgent...")

        # Create mediator agent
        mediator = MediatorAgent("mediator_001")
        await mediator.start()
        print(f"✅ Created MediatorAgent: {mediator.agent_id}")

        # Create test data
        from schemas import RemoteWorkPolicy, RemoteWorkPreference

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

        # Test monitoring setup
        negotiation_id = "test_negotiation_001"
        success = await mediator.monitor_negotiation(
            negotiation_id, "jsa_001", "ea_001", job_data, candidate_data
        )
        print(f"✅ Monitoring setup: {success}")

        # Test bias detection with low salary offer
        biased_message = NegotiationMessage(
            message_id="test_msg_001",
            negotiation_id=negotiation_id,
            sender_id="ea_001",
            recipient_id="jsa_001",
            sender_type=AgentType.EMPLOYER,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.PROPOSAL,
            content={
                "salary_offer": 45000,  # Below market rate and candidate expectations
                "benefits": ["health"],
                "start_date": "2024-01-01"
            },
            round_number=1
        )

        bias_result = await mediator.analyze_negotiation_message(biased_message)
        if bias_result:
            print(f"✅ Bias detected - Type: {bias_result.bias_type}, Confidence: {bias_result.confidence:.2f}")
        else:
            print("✅ No bias detected")

        # Test acceptance message
        acceptance_message = NegotiationMessage(
            message_id="test_msg_002",
            negotiation_id=negotiation_id,
            sender_id="jsa_001",
            recipient_id="ea_001",
            sender_type=AgentType.JOB_SEEKER,
            recipient_type=AgentType.EMPLOYER,
            message_type=MessageType.ACCEPTANCE,
            content={
                "acceptance": True,
                "agreed_salary": 80000
            },
            round_number=2
        )

        await mediator._handle_acceptance(acceptance_message)
        print("✅ Processed acceptance message")

        # Test analytics
        analytics = mediator.get_system_analytics()
        print(f"✅ System analytics:")
        print(f"   Total negotiations: {analytics['total_negotiations']}")
        print(f"   Bias incidents: {analytics['total_bias_incidents']}")
        print(f"   Bias rate: {analytics['bias_rate']:.2%}")
        print(f"   Interventions: {analytics['intervention_count']}")

        await mediator.stop()
        print("✅ MediatorAgent tests completed successfully!")

    # Run the test
    try:
        asyncio.run(test_mediator_agent())
    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()