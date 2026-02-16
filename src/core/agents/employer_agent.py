"""
Employer Agent - Company Representation in Negotiations

This module implements the EmployerAgent that represents employers and
hiring managers in negotiations, evaluating candidates and making offers
while maintaining budget constraints and hiring standards.

Features:
- Intelligent candidate evaluation beyond resume matching
- Budget-aware salary negotiations
- Skills gap analysis and training investment calculations
- Cultural fit assessment from employer perspective
- Hiring urgency and timeline management
- Team composition considerations
"""

import logging
import random
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta, date
import asyncio

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data.models.schemas import (
    AgentType, NegotiationMessage, MessageType,
    RemoteWorkPolicy, NegotiationStatus
)
from src.data.models.legacy_schemas import EnhancedJob
from src.core.agents.base_agent import BaseAgent

logger = logging.getLogger(__name__)

class EmployerAgent(BaseAgent):
    """
    Intelligent agent representing employers in negotiations.

    This agent evaluates candidates, makes offers, negotiates terms,
    and makes hiring decisions based on business needs and constraints.
    """

    def __init__(self,
                 agent_id: str,
                 job: EnhancedJob,
                 hiring_context: Optional[Dict[str, Any]] = None):
        """
        Initialize the Employer Agent.

        Args:
            agent_id: Unique identifier for this agent
            job: The job posting this agent represents
            hiring_context: Additional context about hiring needs
        """
        super().__init__(agent_id, AgentType.EMPLOYER)

        self.job = job
        self.hiring_context = hiring_context or {}

        # Hiring parameters
        self.budget_flexibility = getattr(job, 'salary_flexibility_percent', 0.15)  # Default 15% flexibility
        self.urgency_level = getattr(job, 'hiring_urgency', 'medium')  # Default medium urgency
        self.negotiation_style = getattr(job, 'negotiation_style', 'balanced')  # Default balanced style

        # Business constraints
        max_salary = getattr(job, 'salary_max', 100000)  # Default max salary
        self.max_salary_budget = int(max_salary * (1 + self.budget_flexibility))
        experience_flexibility = getattr(job, 'experience_flexibility_years', 1)  # Default 1 year flexibility
        min_experience = getattr(job, 'min_years_experience', 0)  # Default 0 min experience
        self.min_acceptable_experience = max(0, min_experience - experience_flexibility)
        self.hiring_timeline = self._calculate_hiring_timeline()

        # Team and role considerations
        self.team_needs = self._analyze_team_needs()
        self.role_criticality = self._assess_role_criticality()

        # Decision-making weights for candidate evaluation
        self.evaluation_weights = {
            "technical_skills": 0.35,
            "experience_level": 0.25,
            "cultural_fit": 0.20,
            "cost_effectiveness": 0.15,
            "availability": 0.05
        }

        # Adjust weights based on urgency and role
        self._adjust_evaluation_weights()

        # Negotiation tracking
        self.candidate_evaluations = {}
        self.offers_made = {}
        self.budget_spent = 0

        logger.info(f"EmployerAgent initialized for {job.title} at {job.company} with {self.negotiation_style} style")

    def _calculate_hiring_timeline(self) -> Dict[str, Any]:
        """Calculate hiring timeline based on urgency and business needs."""
        base_timeline = {
            "urgent": 7,    # 1 week
            "high": 14,     # 2 weeks
            "normal": 21,   # 3 weeks
            "low": 30       # 1 month
        }

        target_days = base_timeline.get(self.urgency_level, 21)
        target_date = date.today() + timedelta(days=target_days)

        return {
            "target_hire_date": target_date,
            "max_negotiation_rounds": 3 if self.urgency_level in ["urgent", "high"] else 5,
            "response_deadline_hours": 24 if self.urgency_level == "urgent" else 72
        }

    def _analyze_team_needs(self) -> Dict[str, Any]:
        """Analyze what the team needs from this hire."""
        needs = {
            "skill_gaps": [],
            "seniority_balance": "mid",
            "diversity_goals": True,
            "mentorship_capacity": False
        }

        # Determine skill gaps (simplified - would use real team data)
        if "Machine Learning" in self.job.required_skills:
            needs["skill_gaps"] = ["advanced_ml", "model_deployment", "data_pipeline"]

        # Adjust based on role level
        if "Senior" in self.job.title or "Staff" in self.job.title:
            needs["mentorship_capacity"] = True
            needs["seniority_balance"] = "senior"

        return needs

    def _assess_role_criticality(self) -> str:
        """Assess how critical this role is to business operations."""
        critical_keywords = ["lead", "principal", "architect", "manager"]
        high_keywords = ["senior", "staff"]

        title_lower = self.job.title.lower()

        if any(keyword in title_lower for keyword in critical_keywords):
            return "critical"
        elif any(keyword in title_lower for keyword in high_keywords):
            return "high"
        else:
            return "medium"

    def _adjust_evaluation_weights(self) -> None:
        """Adjust evaluation weights based on urgency and role criticality."""
        if self.urgency_level == "urgent":
            # Prioritize availability and cost when urgent
            self.evaluation_weights["availability"] += 0.1
            self.evaluation_weights["cost_effectiveness"] += 0.1
            self.evaluation_weights["technical_skills"] -= 0.15
            self.evaluation_weights["cultural_fit"] -= 0.05

        elif self.role_criticality == "critical":
            # Prioritize skills and experience for critical roles
            self.evaluation_weights["technical_skills"] += 0.1
            self.evaluation_weights["experience_level"] += 0.1
            self.evaluation_weights["cost_effectiveness"] -= 0.15
            self.evaluation_weights["availability"] -= 0.05

        # Normalize to sum to 1.0
        total = sum(self.evaluation_weights.values())
        for key in self.evaluation_weights:
            self.evaluation_weights[key] /= total

    async def _handle_proposal(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle incoming proposals (typically counter-proposals from candidates)."""
        logger.info(f"Employer {self.agent_id} evaluating candidate proposal")

        proposal_content = message.content
        negotiation_context = self.get_negotiation_context(message.negotiation_id)

        # Evaluate the candidate's counter-proposal
        evaluation = await self._evaluate_candidate_response(proposal_content, negotiation_context)

        # Update negotiation context
        self.update_negotiation_context(message.negotiation_id, {
            "candidate_proposal": proposal_content,
            "evaluation": evaluation,
            "round": self._get_current_round(message.negotiation_id)
        })

        # Decision logic based on evaluation
        if evaluation["overall_attractiveness"] >= 0.8:
            # Excellent candidate - accept their terms
            return await self._create_acceptance_message(message, evaluation)

        elif evaluation["overall_attractiveness"] >= 0.6:
            # Good candidate - negotiate within reason
            return await self._create_employer_counter_proposal(message, evaluation)

        elif evaluation["overall_attractiveness"] >= 0.4:
            # Marginal candidate - final offer
            return await self._create_final_offer(message, evaluation)

        else:
            # Not a good fit - politely decline
            return await self._create_rejection_message(message, evaluation)

    async def _handle_counter_proposal(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle counter-proposals from candidates."""
        logger.info(f"Employer {self.agent_id} evaluating candidate counter-proposal")

        counter_proposal = message.content
        negotiation_context = self.get_negotiation_context(message.negotiation_id)

        # Analyze the counter-proposal
        analysis = await self._analyze_counter_proposal(counter_proposal, negotiation_context)

        # Update context
        self.update_negotiation_context(message.negotiation_id, {
            "candidate_counter_proposal": counter_proposal,
            "counter_analysis": analysis
        })

        # Decision based on business constraints and candidate value
        if analysis["budget_acceptable"] and analysis["terms_reasonable"]:
            return await self._create_acceptance_message(message, analysis)

        elif analysis["candidate_value"] >= 0.7 and analysis["negotiation_room"]:
            return await self._create_employer_counter_proposal(message, analysis)

        else:
            # Cannot accommodate or candidate not worth it
            return await self._create_final_rejection(message, analysis)

    async def _handle_acceptance(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle acceptance from candidates."""
        logger.info(f"Employer {self.agent_id} received candidate acceptance")

        # Update negotiation to completed status
        final_terms = message.content
        self.update_negotiation_context(message.negotiation_id, {
            "status": NegotiationStatus.AGREEMENT,
            "final_terms": final_terms,
            "hired": True,
            "completed_at": datetime.now()
        })

        # Update budget tracking
        agreed_salary = final_terms.get("agreed_salary", self.job.salary_budget_min)
        self.budget_spent += agreed_salary

        # Record successful hire
        self.performance_metrics["successful_negotiations"] += 1
        self._record_successful_hire(message.negotiation_id, final_terms)

        # Send confirmation and next steps
        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.ACCEPTANCE,
            content={
                "confirmation": "Offer accepted - welcome to the team!",
                "next_steps": self._generate_onboarding_steps(),
                "team_introduction": "We'll arrange team introductions soon",
                "start_process": "HR will contact you for onboarding details",
                "excitement": "We're excited to have you join us!"
            },
            round_number=self._get_current_round(message.negotiation_id)
        )

    async def _handle_rejection(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle rejection from candidates."""
        logger.info(f"Employer {self.agent_id} received candidate rejection")

        rejection_content = message.content
        rejection_reason = rejection_content.get("reason", "unspecified")

        # Update negotiation context
        self.update_negotiation_context(message.negotiation_id, {
            "status": NegotiationStatus.NO_AGREEMENT,
            "rejection_reason": rejection_reason,
            "candidate_declined": True,
            "completed_at": datetime.now()
        })

        # Learn from rejection for future negotiations
        self._learn_from_candidate_rejection(rejection_reason, message.negotiation_id)

        # Send professional acknowledgment
        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.CLARIFICATION,
            content={
                "acknowledgment": "We understand and respect your decision",
                "appreciation": "Thank you for your time and consideration",
                "future_opportunities": "Please keep us in mind for future opportunities",
                "feedback": "We'd appreciate any feedback to improve our process",
                "professional_closure": "Wishing you success in your career journey"
            },
            round_number=self._get_current_round(message.negotiation_id)
        )

    async def _handle_clarification(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle clarification requests from candidates."""
        logger.info(f"Employer {self.agent_id} handling clarification request")

        request = message.content
        clarification_type = request.get("type", "general")

        response_content = {}

        if clarification_type == "role_details":
            response_content = {
                "detailed_responsibilities": self._get_detailed_job_responsibilities(),
                "team_structure": self._describe_team_structure(),
                "growth_path": self._outline_career_progression(),
                "day_in_life": self._describe_typical_day()
            }

        elif clarification_type == "company_culture":
            response_content = {
                "culture_values": self.job.company_culture,
                "work_environment": self._describe_work_environment(),
                "team_dynamics": self._describe_team_dynamics(),
                "company_mission": self._get_company_mission()
            }

        elif clarification_type == "compensation_details":
            response_content = {
                "salary_structure": self._explain_compensation_structure(),
                "benefits_details": self._detail_benefits_package(),
                "equity_information": self._explain_equity_if_applicable(),
                "review_cycle": "Annual performance and compensation reviews"
            }

        elif clarification_type == "expectations":
            response_content = {
                "performance_expectations": self._outline_performance_expectations(),
                "success_metrics": self._define_success_metrics(),
                "probation_period": "90-day probation with regular check-ins",
                "support_provided": self._list_support_resources()
            }

        else:
            # General information
            response_content = {
                "role_summary": self.job.description,
                "key_requirements": self.job.required_skills,
                "team_size": self.job.team_size,
                "reporting_structure": "Reports to Engineering Manager"
            }

        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.CLARIFICATION,
            content=response_content,
            round_number=self._get_current_round(message.negotiation_id)
        )

    async def make_initial_offer(self, candidate_data: Dict[str, Any], negotiation_id: str) -> NegotiationMessage:
        """Make initial offer to a candidate."""
        logger.info(f"Employer {self.agent_id} making initial offer to candidate")

        # Evaluate candidate first
        candidate_evaluation = await self._evaluate_candidate_comprehensively(candidate_data)

        # Calculate offer based on evaluation
        offer_details = await self._calculate_initial_offer(candidate_evaluation, candidate_data)

        # Store evaluation for future reference
        self.candidate_evaluations[negotiation_id] = candidate_evaluation

        # Create offer message
        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=negotiation_id,
            sender_id=self.agent_id,
            recipient_id=candidate_data.get("candidate_id", "unknown"),
            sender_type=self.agent_type,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.PROPOSAL,
            content=offer_details,
            round_number=1
        )

    async def _evaluate_candidate_comprehensively(self, candidate_data: Dict[str, Any]) -> Dict[str, Any]:
        """Comprehensively evaluate a candidate."""
        evaluation = {}

        # 1. Technical skills assessment
        evaluation["technical_score"] = self._evaluate_technical_skills(candidate_data)

        # 2. Experience level assessment
        evaluation["experience_score"] = self._evaluate_experience_level(candidate_data)

        # 3. Cultural fit assessment
        evaluation["culture_score"] = self._evaluate_cultural_fit(candidate_data)

        # 4. Cost-effectiveness assessment
        evaluation["cost_score"] = self._evaluate_cost_effectiveness(candidate_data)

        # 5. Availability assessment
        evaluation["availability_score"] = self._evaluate_availability(candidate_data)

        # 6. Calculate overall attractiveness
        evaluation["overall_attractiveness"] = (
            evaluation["technical_score"] * self.evaluation_weights["technical_skills"] +
            evaluation["experience_score"] * self.evaluation_weights["experience_level"] +
            evaluation["culture_score"] * self.evaluation_weights["cultural_fit"] +
            evaluation["cost_score"] * self.evaluation_weights["cost_effectiveness"] +
            evaluation["availability_score"] * self.evaluation_weights["availability"]
        )

        # 7. Identify strengths and concerns
        evaluation["strengths"] = self._identify_candidate_strengths(evaluation, candidate_data)
        evaluation["concerns"] = self._identify_candidate_concerns(evaluation, candidate_data)
        evaluation["development_areas"] = self._identify_development_opportunities(evaluation, candidate_data)

        return evaluation

    def _evaluate_technical_skills(self, candidate_data: Dict[str, Any]) -> float:
        """Evaluate candidate's technical skills match."""
        candidate_skills = candidate_data.get("skills", [])
        if isinstance(candidate_skills, str):
            candidate_skills = candidate_skills.split(",")

        candidate_skills = [skill.strip().lower() for skill in candidate_skills]
        required_skills = [skill.lower() for skill in self.job.required_skills]

        # Calculate skill match percentage
        matches = 0
        for required_skill in required_skills:
            if any(required_skill in candidate_skill or candidate_skill in required_skill
                   for candidate_skill in candidate_skills):
                matches += 1

        skill_match_ratio = matches / len(required_skills) if required_skills else 1.0

        # Check for bonus skills (nice-to-have)
        bonus_matches = 0
        for nice_skill in getattr(self.job, 'preferred_skills', []):
            if any(nice_skill.lower() in candidate_skill
                   for candidate_skill in candidate_skills):
                bonus_matches += 1

        # Base score from required skills, bonus from nice-to-have
        base_score = skill_match_ratio
        bonus_score = min(0.2, bonus_matches * 0.05)  # Up to 20% bonus

        return min(1.0, base_score + bonus_score)

    def _evaluate_experience_level(self, candidate_data: Dict[str, Any]) -> float:
        """Evaluate candidate's experience level fit."""
        candidate_experience = candidate_data.get("years_experience", 0)
        required_experience = getattr(self.job, 'min_years_experience', 0)

        if candidate_experience >= required_experience:
            # Meets or exceeds requirements
            if candidate_experience <= required_experience + 3:
                return 1.0  # Perfect fit
            else:
                # Overqualified - might be expensive or leave soon
                excess = candidate_experience - required_experience - 3
                return max(0.7, 1.0 - (excess * 0.05))
        else:
            # Underqualified
            gap = required_experience - candidate_experience
            return max(0.0, 1.0 - (gap * 0.2))

    def _evaluate_cultural_fit(self, candidate_data: Dict[str, Any]) -> float:
        """Evaluate cultural fit between candidate and company."""
        candidate_values = candidate_data.get("cultural_values", [])
        if isinstance(candidate_values, str):
            candidate_values = candidate_values.split(",")

        candidate_values = [value.strip().lower() for value in candidate_values]
        company_culture = [culture.lower() for culture in self.job.company_culture]

        if not candidate_values or not company_culture:
            return 0.6  # Neutral when insufficient data

        matches = 0
        for company_value in company_culture:
            if any(company_value in candidate_value or candidate_value in company_value
                   for candidate_value in candidate_values):
                matches += 1

        match_ratio = matches / len(company_culture)
        return 0.4 + (0.6 * match_ratio)  # 0.4 to 1.0 scale

    def _evaluate_cost_effectiveness(self, candidate_data: Dict[str, Any]) -> float:
        """Evaluate cost-effectiveness of the candidate."""
        candidate_min_salary = candidate_data.get("salary_expectation_min", 0)
        candidate_max_salary = candidate_data.get("salary_expectation_max", 0)

        if candidate_min_salary == 0:
            return 0.7  # Neutral when no salary info

        budget_min = self.job.salary_budget_min
        budget_max = self.job.salary_budget_max

        # Check if candidate expectations fit within budget
        if candidate_max_salary <= budget_max:
            # Within budget
            if candidate_min_salary <= budget_min:
                return 1.0  # Great value
            else:
                # Slightly above minimum budget but within max
                cost_ratio = candidate_min_salary / budget_max
                return max(0.5, 1.5 - cost_ratio)
        else:
            # Over budget
            overage = (candidate_min_salary - budget_max) / budget_max
            return max(0.0, 0.5 - overage)

    def _evaluate_availability(self, candidate_data: Dict[str, Any]) -> float:
        """Evaluate candidate's availability alignment."""
        # Factors: start date, remote work alignment, location
        score = 0.0

        # Start date alignment
        candidate_flexibility = candidate_data.get("start_date_flexibility_days", 14)
        if candidate_flexibility <= 14:
            score += 0.4
        elif candidate_flexibility <= 30:
            score += 0.3
        else:
            score += 0.2

        # Remote work alignment
        candidate_remote_pref = candidate_data.get("remote_work_preference", "no_preference")
        if self.job.remote_work_policy == RemoteWorkPolicy.FULLY_REMOTE:
            score += 0.4 if candidate_remote_pref != "no_preference" else 0.3
        elif self.job.remote_work_policy == RemoteWorkPolicy.HYBRID:
            score += 0.4 if candidate_remote_pref in ["preferred", "no_preference"] else 0.2
        else:  # On-site
            score += 0.4 if candidate_remote_pref == "no_preference" else 0.2

        # Location compatibility
        candidate_location = candidate_data.get("location", "")
        if candidate_location.lower() == self.job.location.lower():
            score += 0.2
        else:
            score += 0.1

        return min(1.0, score)

    def _identify_candidate_strengths(self, evaluation: Dict[str, Any], candidate_data: Dict[str, Any]) -> List[str]:
        """Identify candidate's key strengths."""
        strengths = []

        if evaluation["technical_score"] >= 0.8:
            strengths.append("Strong technical skill match")

        if evaluation["experience_score"] >= 0.8:
            strengths.append("Excellent experience level")

        if evaluation["culture_score"] >= 0.8:
            strengths.append("Great cultural fit")

        if evaluation["cost_score"] >= 0.8:
            strengths.append("Cost-effective hire")

        # Check for specific valuable skills
        candidate_skills = candidate_data.get("skills", [])
        if not isinstance(candidate_skills, list):
            candidate_skills = []  # Handle cases where skills is not a list

        high_value_skills = ["Machine Learning", "AI", "Cloud Architecture", "Leadership"]

        for skill in high_value_skills:
            if any(skill.lower() in str(candidate_skill).lower() for candidate_skill in candidate_skills):
                strengths.append(f"Expertise in {skill}")

        return strengths

    def _identify_candidate_concerns(self, evaluation: Dict[str, Any], candidate_data: Dict[str, Any]) -> List[str]:
        """Identify potential concerns about the candidate."""
        concerns = []

        if evaluation["technical_score"] < 0.6:
            concerns.append("Technical skills gap")

        if evaluation["experience_score"] < 0.5:
            concerns.append("Experience level mismatch")

        if evaluation["culture_score"] < 0.5:
            concerns.append("Cultural fit concerns")

        if evaluation["cost_score"] < 0.5:
            concerns.append("Salary expectations exceed budget")

        # Check for red flags
        candidate_experience = candidate_data.get("years_experience", 0)
        if candidate_experience > getattr(self.job, 'min_years_experience', 0) + 5:
            concerns.append("Potential overqualification risk")

        return concerns

    def _identify_development_opportunities(self, evaluation: Dict[str, Any], candidate_data: Dict[str, Any]) -> List[str]:
        """Identify development opportunities for the candidate."""
        opportunities = []

        if evaluation["technical_score"] < 0.8:
            missing_skills = set(self.job.required_skills) - set(candidate_data.get("skills", []))
            if missing_skills:
                opportunities.append(f"Skills development in: {', '.join(list(missing_skills)[:3])}")

        if evaluation["experience_score"] < 0.7:
            opportunities.append("Mentorship and senior guidance")

        if "growth" in self.job.growth_opportunities:
            opportunities.append("Clear career progression path")

        return opportunities

    async def _calculate_initial_offer(self, evaluation: Dict[str, Any], candidate_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate initial offer based on candidate evaluation."""
        base_salary = self.job.salary_budget_min
        max_budget = self.job.salary_budget_max

        # Adjust salary based on candidate quality
        quality_multiplier = 0.5 + (evaluation["overall_attractiveness"] * 0.5)  # 0.5 to 1.0
        salary_range = max_budget - base_salary
        offered_salary = int(base_salary + (salary_range * quality_multiplier))

        # Consider candidate expectations
        candidate_min = candidate_data.get("salary_expectation_min", 0)
        if candidate_min > offered_salary and candidate_min <= max_budget:
            # Adjust upward if within budget and candidate is attractive
            if evaluation["overall_attractiveness"] >= 0.7:
                offered_salary = min(max_budget, candidate_min)

        # Select benefits based on candidate profile
        offered_benefits = self._select_benefits_package(evaluation, candidate_data)

        # Determine remote work offer
        remote_offer = self._determine_remote_work_offer(candidate_data)

        # Calculate start date
        preferred_start = self._calculate_preferred_start_date(candidate_data)

        offer = {
            "salary_offer": offered_salary,
            "benefits": offered_benefits,
            "remote_policy": remote_offer,
            "start_date": preferred_start.isoformat(),
            "growth_opportunities": self.job.growth_opportunities,
            "company_culture": self.job.company_culture,
            "team_size": self.job.team_size,
            "role_highlights": self._generate_role_highlights(evaluation),
            "next_steps": "Please review and let us know your thoughts",
            "decision_timeline": "We'd appreciate a response within 5 business days",
            "enthusiasm": self._generate_enthusiasm_message(evaluation)
        }

        # Store offer for tracking
        self.offers_made[candidate_data.get("candidate_id", "unknown")] = offer

        return offer

    def _select_benefits_package(self, evaluation: Dict[str, Any], candidate_data: Dict[str, Any]) -> List[str]:
        """Select appropriate benefits based on candidate profile."""
        base_benefits = ["health", "dental", "401k_match"]

        # Add benefits based on candidate attractiveness
        if evaluation["overall_attractiveness"] >= 0.8:
            base_benefits.extend(["stock_options", "learning_budget", "flexible_hours"])
        elif evaluation["overall_attractiveness"] >= 0.6:
            base_benefits.extend(["learning_budget", "flexible_hours"])

        # Add benefits from job posting
        for benefit in self.job.benefits:
            if benefit not in base_benefits:
                base_benefits.append(benefit)

        return base_benefits[:8]  # Limit to reasonable number

    def _determine_remote_work_offer(self, candidate_data: Dict[str, Any]) -> str:
        """Determine remote work offer based on policy and candidate preference."""
        company_policy = self.job.remote_work_policy
        candidate_pref = candidate_data.get("remote_work_preference", "no_preference")

        if company_policy == RemoteWorkPolicy.FULLY_REMOTE:
            return "fully_remote"
        elif company_policy == RemoteWorkPolicy.HYBRID:
            if candidate_pref == "required":
                return "hybrid_4_days_remote"  # More remote for candidates who require it
            else:
                return "hybrid_3_days_office"
        else:
            return "on_site"

    def _calculate_preferred_start_date(self, candidate_data: Dict[str, Any]) -> date:
        """Calculate preferred start date."""
        candidate_flexibility = candidate_data.get("start_date_flexibility_days", 14)

        if self.urgency_level == "urgent":
            return date.today() + timedelta(days=min(7, candidate_flexibility))
        elif self.urgency_level == "high":
            return date.today() + timedelta(days=min(14, candidate_flexibility))
        else:
            return date.today() + timedelta(days=21)

    def _generate_role_highlights(self, evaluation: Dict[str, Any]) -> List[str]:
        """Generate role highlights to attract the candidate."""
        highlights = [
            f"Join our {self.job.team_size}-person team working on cutting-edge projects",
            f"Opportunity to work with {', '.join(self.job.required_skills[:3])}",
            "Collaborative and innovative work environment"
        ]

        if "mentorship_program" in self.job.growth_opportunities:
            highlights.append("Access to mentorship and career development programs")

        if "stock_options" in self.job.benefits:
            highlights.append("Equity participation in company growth")

        return highlights

    def _generate_enthusiasm_message(self, evaluation: Dict[str, Any]) -> str:
        """Generate enthusiasm message based on candidate quality."""
        if evaluation["overall_attractiveness"] >= 0.8:
            return "We're very excited about your background and would love to have you join our team!"
        elif evaluation["overall_attractiveness"] >= 0.6:
            return "Your skills and experience align well with what we're looking for."
        else:
            return "We think you could be a good addition to our team."

    async def _evaluate_candidate_response(self, response: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate candidate's response to our offer."""
        # This would analyze counter-proposals, questions, concerns, etc.
        return {
            "overall_attractiveness": 0.7,  # Simplified for now
            "negotiation_reasonable": True,
            "budget_impact": "acceptable"
        }

    async def _analyze_counter_proposal(self, counter_proposal: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze candidate's counter-proposal."""
        requested_salary = counter_proposal.get("specific_requests", {}).get("salary", 0)
        budget_acceptable = requested_salary <= self.max_salary_budget

        return {
            "budget_acceptable": budget_acceptable,
            "terms_reasonable": True,  # Simplified
            "candidate_value": context.get("evaluation", {}).get("overall_attractiveness", 0.5),
            "negotiation_room": budget_acceptable and requested_salary <= self.job.salary_budget_max * 1.1
        }

    async def _create_acceptance_message(self, message: NegotiationMessage, evaluation: Dict[str, Any]) -> NegotiationMessage:
        """Create acceptance message for candidate's terms."""
        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.ACCEPTANCE,
            content={
                "acceptance": True,
                "enthusiasm": "We're thrilled to move forward with your terms",
                "agreed_terms": message.content,
                "next_steps": self._generate_onboarding_steps(),
                "welcome_message": "Welcome to the team!"
            },
            round_number=self._get_current_round(message.negotiation_id)
        )

    async def _create_employer_counter_proposal(self, message: NegotiationMessage, evaluation: Dict[str, Any]) -> NegotiationMessage:
        """Create counter-proposal from employer side."""
        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.COUNTER_PROPOSAL,
            content={
                "counter_offer": "We'd like to adjust a few terms",
                "salary_adjustment": "We can meet you in the middle on salary",
                "additional_benefits": "Let's enhance the benefits package",
                "reasoning": "We want to find a mutually beneficial agreement"
            },
            round_number=self._get_current_round(message.negotiation_id)
        )

    async def _create_rejection_message(self, message: NegotiationMessage, evaluation: Dict[str, Any]) -> NegotiationMessage:
        """Create rejection message."""
        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.REJECTION,
            content={
                "rejection": True,
                "reason": "Unable to meet expectations within our constraints",
                "appreciation": "Thank you for your interest and time",
                "feedback": "We encourage you to apply for future opportunities"
            },
            round_number=self._get_current_round(message.negotiation_id)
        )

    # Helper methods for clarification responses
    def _get_detailed_job_responsibilities(self) -> List[str]:
        """Get detailed job responsibilities."""
        return [
            f"Lead development of {', '.join(self.job.required_skills[:3])} solutions",
            f"Collaborate with {self.job.team_size}-person engineering team",
            "Participate in technical design and architecture decisions",
            "Mentor junior team members and provide technical guidance"
        ]

    def _describe_team_structure(self) -> Dict[str, Any]:
        """Describe team structure."""
        return {
            "team_size": self.job.team_size,
            "reporting_structure": "Reports to Engineering Manager",
            "peer_levels": "Mix of senior and mid-level engineers",
            "collaboration": "Cross-functional work with Product and Design"
        }

    def _outline_career_progression(self) -> List[str]:
        """Outline career progression opportunities."""
        return [
            "Clear promotion path with defined criteria",
            "Technical and management track options",
            "Regular performance reviews and goal setting",
            "Access to internal mobility opportunities"
        ]

    def _describe_typical_day(self) -> str:
        """Describe a typical day in the role."""
        return "Mix of coding, code reviews, team collaboration, and strategic planning. Daily standups, sprint planning, and technical discussions with peers and stakeholders."

    def _describe_work_environment(self) -> str:
        """Describe work environment."""
        return f"Collaborative and {self.job.remote_work_policy} environment focused on {', '.join(self.job.company_culture[:3])}"

    def _describe_team_dynamics(self) -> str:
        """Describe team dynamics."""
        return "Supportive team culture with emphasis on learning, knowledge sharing, and collective problem-solving"

    def _get_company_mission(self) -> str:
        """Get company mission."""
        return f"{self.job.company} is focused on innovation and building products that make a difference"

    def _explain_compensation_structure(self) -> Dict[str, str]:
        """Explain compensation structure."""
        return {
            "base_salary": f"${self.job.salary_budget_min:,} - ${self.job.salary_budget_max:,}",
            "bonus_structure": "Performance-based annual bonus",
            "equity": "Stock options available" if "stock_options" in self.job.benefits else "No equity component",
            "reviews": "Annual compensation reviews"
        }

    def _detail_benefits_package(self) -> Dict[str, List[str]]:
        """Detail benefits package."""
        return {
            "health_benefits": ["Medical", "Dental", "Vision"],
            "financial_benefits": ["401k match", "Stock options"] if "stock_options" in self.job.benefits else ["401k match"],
            "work_life_benefits": ["Flexible hours", "PTO", "Remote work options"],
            "professional_development": ["Learning budget", "Conference attendance"] if "learning_budget" in self.job.benefits else ["Professional development opportunities"]
        }

    def _explain_equity_if_applicable(self) -> str:
        """Explain equity if applicable."""
        if "stock_options" in self.job.benefits:
            return "Stock options with 4-year vesting schedule, 1-year cliff"
        else:
            return "No equity component for this role"

    def _outline_performance_expectations(self) -> List[str]:
        """Outline performance expectations."""
        return [
            "Deliver high-quality code and technical solutions",
            "Collaborate effectively with team members",
            "Meet project deadlines and sprint commitments",
            "Contribute to technical discussions and decision-making"
        ]

    def _define_success_metrics(self) -> List[str]:
        """Define success metrics."""
        return [
            "Technical delivery and code quality",
            "Team collaboration and communication",
            "Problem-solving and innovation",
            "Professional growth and learning"
        ]

    def _list_support_resources(self) -> List[str]:
        """List support resources."""
        return [
            "Dedicated onboarding buddy",
            "Regular 1:1s with manager",
            "Access to learning resources and training",
            "Technical mentorship program"
        ]

    def _generate_onboarding_steps(self) -> List[str]:
        """Generate onboarding steps."""
        return [
            "Complete background check and paperwork",
            "Equipment setup and IT access",
            "Meet the team and key stakeholders",
            "Review codebase and project documentation",
            "Set 30-60-90 day goals with manager"
        ]

    def _record_successful_hire(self, negotiation_id: str, final_terms: Dict[str, Any]) -> None:
        """Record successful hire for analytics."""
        hire_record = {
            "negotiation_id": negotiation_id,
            "position": self.job.title,
            "final_salary": final_terms.get("agreed_salary", 0),
            "hire_date": datetime.now(),
            "negotiation_rounds": self._get_current_round(negotiation_id)
        }

        # Store in memory for reporting
        if "successful_hires" not in self.memory:
            self.memory["successful_hires"] = []

        self.memory["successful_hires"].append(hire_record)

    def _learn_from_candidate_rejection(self, reason: str, negotiation_id: str) -> None:
        """Learn from candidate rejections to improve future offers."""
        context = self.get_negotiation_context(negotiation_id)

        if reason == "salary_too_low":
            # Learn to offer higher initial salaries for similar candidates
            self.learned_preferences = getattr(self, "learned_preferences", {})
            self.learned_preferences["salary_adjustment"] = self.learned_preferences.get("salary_adjustment", 0) + 0.05

        elif reason == "better_opportunity":
            # Learn to emphasize unique benefits and growth opportunities
            self.learned_preferences["emphasize_growth"] = True

        elif reason == "location_mismatch":
            # Learn to be more flexible on remote work
            self.learned_preferences["remote_flexibility"] = True

    async def _create_final_offer(self, message: NegotiationMessage, evaluation: Dict[str, Any]) -> NegotiationMessage:
        """Create final offer for marginal candidates."""
        return await self._create_employer_counter_proposal(message, evaluation)

    async def _create_final_rejection(self, message: NegotiationMessage, analysis: Dict[str, Any]) -> NegotiationMessage:
        """Create final rejection message."""
        return await self._create_rejection_message(message, analysis)

    def get_hiring_summary(self) -> Dict[str, Any]:
        """Get comprehensive hiring summary for this employer agent."""
        successful_hires = self.memory.get("successful_hires", [])

        return {
            "position_info": {
                "job_title": self.job.title,
                "company": self.job.company,
                "budget_range": f"${self.job.salary_budget_min:,} - ${self.job.salary_budget_max:,}",
                "urgency_level": self.urgency_level
            },
            "hiring_constraints": {
                "max_budget": f"${self.max_salary_budget:,}",
                "timeline_days": self.hiring_timeline["target_hire_date"],
                "team_needs": self.team_needs,
                "role_criticality": self.role_criticality
            },
            "evaluation_criteria": {
                "weights": self.evaluation_weights,
                "key_skills": self.job.required_skills,
                "nice_to_have": self.job.nice_to_have_skills
            },
            "negotiation_approach": {
                "style": self.negotiation_style,
                "budget_flexibility": f"{self.budget_flexibility*100}%",
                "max_rounds": self.hiring_timeline["max_negotiation_rounds"]
            },
            "performance": {
                **self.get_performance_summary(),
                "successful_hires": len(successful_hires),
                "total_budget_used": sum(hire.get("final_salary", 0) for hire in successful_hires)
            }
        }


# Test and demonstration code
if __name__ == "__main__":
    import logging
    import json

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    async def test_employer_agent():
        """Test the EmployerAgent implementation."""
        print("🔧 Testing EmployerAgent...")

        # Load a sample job from our generated data
        try:
            with open('../data/enhanced_jobs.json', 'r') as f:
                jobs_data = json.load(f)

            # Use first job for testing
            job_data = jobs_data[0]
            job = EnhancedJob(**job_data)

        except:
            # Fallback to creating test job
            job = EnhancedJob(
                job_id="test_job_001",
                title="Senior ML Engineer",
                company="TechCorp",
                location="San Francisco",
                description="Build ML systems at scale",
                required_experience=5,
                required_skills=["Python", "Machine Learning", "AWS", "Docker"],
                salary_range="$150k-200k",
                salary_budget_min=150000,
                salary_budget_max=200000,
                benefits=["health", "dental", "401k_match", "stock_options"],
                remote_work_policy=RemoteWorkPolicy.HYBRID,
                company_culture=["innovation", "collaboration", "growth"],
                growth_opportunities=["mentorship_program", "promotion_path"],
                hiring_urgency="normal",
                negotiation_style="flexible"
            )

        # Create Employer agent
        agent = EmployerAgent("ea_test_001", job)
        await agent.start()

        print(f"✅ Created EmployerAgent for {job.title} at {job.company}")

        # Test candidate evaluation
        test_candidate = {
            "candidate_id": "jsa_test_001",
            "name": "Alice Johnson",
            "years_experience": 6,
            "skills": ["Python", "Machine Learning", "TensorFlow", "AWS"],
            "salary_expectation_min": 160000,
            "salary_expectation_max": 190000,
            "cultural_values": ["innovation", "growth"],
            "remote_work_preference": "preferred",
            "start_date_flexibility_days": 21
        }

        evaluation = await agent._evaluate_candidate_comprehensively(test_candidate)
        print(f"✅ Candidate evaluation completed - Overall attractiveness: {evaluation['overall_attractiveness']:.2f}")

        # Test initial offer creation
        negotiation_id = "test_negotiation_001"
        await agent.join_negotiation(negotiation_id, {"candidate": test_candidate})

        initial_offer = await agent.make_initial_offer(test_candidate, negotiation_id)
        print(f"✅ Created initial offer - Salary: ${initial_offer.content['salary_offer']:,}")

        # Test message handling - simulate receiving a counter-proposal
        counter_proposal_message = NegotiationMessage(
            message_id="test_msg_001",
            negotiation_id=negotiation_id,
            sender_id="jsa_test_001",
            recipient_id=agent.agent_id,
            sender_type=AgentType.JOB_SEEKER,
            recipient_type=AgentType.EMPLOYER,
            message_type=MessageType.COUNTER_PROPOSAL,
            content={
                "specific_requests": {
                    "salary": 175000,
                    "additional_benefits": ["learning_budget"],
                    "remote_policy": "hybrid_4_days_remote"
                },
                "reasoning": {
                    "salary": "Market rate for my experience level",
                    "benefits": "Professional development is important to me"
                }
            },
            round_number=2
        )

        response = await agent._handle_counter_proposal(counter_proposal_message)
        print(f"✅ Handled counter-proposal - Response type: {response.message_type if response else 'None'}")

        # Test hiring summary
        summary = agent.get_hiring_summary()
        print(f"✅ Generated hiring summary with {len(summary)} sections")

        # Display evaluation details
        print(f"✅ Evaluation weights: {agent.evaluation_weights}")
        print(f"✅ Candidate strengths: {evaluation['strengths']}")
        print(f"✅ Candidate concerns: {evaluation['concerns']}")

        await agent.stop()
        print("✅ EmployerAgent tests completed successfully!")

    # Run the test
    try:
        asyncio.run(test_employer_agent())
    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()