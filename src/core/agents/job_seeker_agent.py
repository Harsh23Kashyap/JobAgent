"""
Job Seeker Agent - Candidate Representation in Negotiations

This module implements the JobSeekerAgent that represents job candidates
in negotiations, evaluating opportunities and advocating for their interests
while maintaining transparency and fairness.

Features:
- Intelligent job opportunity evaluation
- Salary and benefit negotiation strategies
- Cultural fit assessment
- Growth opportunity analysis
- Transparent decision-making process
- Bias-aware negotiations
"""

import logging
import random
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import asyncio

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from src.data.models.legacy_schemas import (
    AgentType, NegotiationMessage, MessageType, EnhancedResume,
    RemoteWorkPreference, NegotiationStatus
)
from src.core.agents.base_agent import BaseAgent
from src.utils.logger import get_logger

logger = get_logger(__name__, "agents")

class JobSeekerAgent(BaseAgent):
    """
    Intelligent agent representing job seekers in negotiations.

    This agent evaluates job opportunities, negotiates terms, and makes
    decisions based on the candidate's preferences, experience, and career goals.
    """

    def __init__(self,
                 agent_id: str,
                 resume: EnhancedResume,
                 negotiation_strategy: str = "balanced"):
        """
        Initialize the Job Seeker Agent.

        Args:
            agent_id: Unique identifier for this agent
            resume: The candidate's resume data
            negotiation_strategy: Negotiation approach (aggressive, conservative, balanced, collaborative)
        """
        super().__init__(agent_id, AgentType.JOB_SEEKER)

        self.resume = resume
        self.negotiation_strategy = negotiation_strategy

        # Agent personality based on resume data
        self.personality_traits = self._analyze_personality_traits()

        # Negotiation parameters
        self.salary_flexibility = getattr(resume, 'salary_flexibility_percent', 0.1)  # Default 10% flexibility
        self.negotiation_priorities = getattr(resume, 'negotiation_priorities', ['salary', 'benefits', 'growth'])  # Default priorities
        self.risk_tolerance = self._calculate_risk_tolerance()

        # Decision-making weights
        self.decision_weights = {
            "salary": 0.3,
            "growth": 0.25,
            "culture": 0.2,
            "benefits": 0.15,
            "location": 0.1
        }

        # Update weights based on priorities
        self._adjust_decision_weights()

        # Negotiation history and learning
        self.negotiation_outcomes = []
        self.learned_preferences = {}

        logger.info(f"JobSeekerAgent initialized for {resume.name} with {negotiation_strategy} strategy")

    def _analyze_personality_traits(self) -> Dict[str, float]:
        """Analyze personality traits from resume data."""
        traits = {
            "assertiveness": 0.5,
            "flexibility": 0.5,
            "collaboration": 0.5,
            "risk_taking": 0.5
        }

        # Adjust based on experience level
        if self.resume.years_experience >= 8:
            traits["assertiveness"] += 0.2
            traits["risk_taking"] += 0.1
        elif self.resume.years_experience <= 2:
            traits["flexibility"] += 0.2
            traits["collaboration"] += 0.2

        # Adjust based on cultural values
        cultural_values = getattr(self.resume, 'cultural_values', [])
        if "innovation" in cultural_values:
            traits["risk_taking"] += 0.15
        if "collaboration" in cultural_values:
            traits["collaboration"] += 0.2
        if "growth" in cultural_values:
            traits["assertiveness"] += 0.1

        # Normalize to 0-1 range
        for trait in traits:
            traits[trait] = max(0.0, min(1.0, traits[trait]))

        return traits

    def _calculate_risk_tolerance(self) -> float:
        """Calculate risk tolerance based on various factors."""
        base_risk = 0.5

        # Experience level impact
        if self.resume.years_experience >= 10:
            base_risk += 0.2  # Senior professionals can take more risks
        elif self.resume.years_experience <= 2:
            base_risk -= 0.2  # Junior candidates more risk-averse

        # Skills in high-demand areas increase risk tolerance
        high_demand_skills = ["AI", "Machine Learning", "Cloud", "Blockchain"]
        skill_bonus = sum(0.05 for skill in self.resume.skills
                         if any(hd_skill.lower() in skill.lower() for hd_skill in high_demand_skills))
        base_risk += skill_bonus

        # Career goals impact
        career_goals = getattr(self.resume, 'career_goals', '').lower()
        if "leadership" in career_goals:
            base_risk += 0.1
        if "startup" in career_goals:
            base_risk += 0.15

        return max(0.0, min(1.0, base_risk))

    def _adjust_decision_weights(self) -> None:
        """Adjust decision weights based on negotiation priorities."""
        if self.negotiation_priorities:
            # Reset weights based on priorities
            priority_weight = 0.8 / len(self.negotiation_priorities)
            remaining_weight = 0.2 / (len(self.decision_weights) - len(self.negotiation_priorities))

            for key in self.decision_weights:
                if key in self.negotiation_priorities:
                    priority_index = self.negotiation_priorities.index(key)
                    # Higher priority gets more weight (first priority gets highest weight)
                    weight_multiplier = (len(self.negotiation_priorities) - priority_index) / len(self.negotiation_priorities)
                    self.decision_weights[key] = priority_weight * weight_multiplier
                else:
                    self.decision_weights[key] = remaining_weight

    async def _handle_proposal(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle incoming job proposals from employers."""
        logger.info(f"JobSeeker {self.agent_id} evaluating job proposal")

        proposal_content = message.content
        negotiation_context = self.get_negotiation_context(message.negotiation_id)

        # Evaluate the proposal
        evaluation = await self._evaluate_job_proposal(proposal_content, negotiation_context)

        # Update negotiation context
        self.update_negotiation_context(message.negotiation_id, {
            "last_proposal": proposal_content,
            "evaluation": evaluation,
            "round": self._get_current_round(message.negotiation_id)
        })

        # Decide response based on evaluation
        if evaluation["overall_score"] >= 0.8:
            # Excellent offer - accept with enthusiasm
            return await self._create_acceptance_message(message, evaluation)

        elif evaluation["overall_score"] >= 0.6:
            # Good offer - negotiate for improvements
            return await self._create_counter_proposal(message, evaluation)

        elif evaluation["overall_score"] >= 0.4:
            # Marginal offer - significant counter-proposal needed
            return await self._create_significant_counter_proposal(message, evaluation)

        else:
            # Poor offer - likely reject or request major changes
            return await self._create_rejection_or_major_counter(message, evaluation)

    async def _handle_counter_proposal(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle counter-proposals from employers."""
        logger.info(f"JobSeeker {self.agent_id} evaluating counter-proposal")

        counter_proposal = message.content
        negotiation_context = self.get_negotiation_context(message.negotiation_id)

        # Compare with previous offers
        previous_evaluation = negotiation_context.get("evaluation", {})
        new_evaluation = await self._evaluate_job_proposal(counter_proposal, negotiation_context)

        improvement = new_evaluation["overall_score"] - previous_evaluation.get("overall_score", 0)

        # Update context
        self.update_negotiation_context(message.negotiation_id, {
            "counter_proposal": counter_proposal,
            "new_evaluation": new_evaluation,
            "improvement": improvement
        })

        # Decision logic
        if new_evaluation["overall_score"] >= 0.75 or improvement >= 0.15:
            return await self._create_acceptance_message(message, new_evaluation)
        elif improvement >= 0.05:
            return await self._create_final_counter_proposal(message, new_evaluation)
        else:
            return await self._create_rejection_message(message, new_evaluation, "insufficient_improvement")

    async def _handle_acceptance(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle acceptance from employer."""
        logger.info(f"JobSeeker {self.agent_id} received acceptance")

        # Update negotiation context to completed
        self.update_negotiation_context(message.negotiation_id, {
            "status": NegotiationStatus.AGREEMENT,
            "final_terms": message.content,
            "completed_at": datetime.now()
        })

        # Record successful negotiation
        self.performance_metrics["successful_negotiations"] += 1
        self._record_negotiation_outcome(message.negotiation_id, "success", message.content)

        # Send confirmation
        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.EMPLOYER,
            message_type=MessageType.ACCEPTANCE,
            content={
                "confirmation": "Agreement confirmed",
                "excitement_level": self._calculate_excitement_level(message.content),
                "next_steps": self._suggest_next_steps()
            },
            round_number=self._get_current_round(message.negotiation_id)
        )

    async def _handle_rejection(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle rejection from employer."""
        logger.info(f"JobSeeker {self.agent_id} received rejection")

        rejection_reason = message.content.get("reason", "unspecified")

        # Update negotiation context
        self.update_negotiation_context(message.negotiation_id, {
            "status": NegotiationStatus.NO_AGREEMENT,
            "rejection_reason": rejection_reason,
            "completed_at": datetime.now()
        })

        # Learn from rejection for future negotiations
        self._learn_from_rejection(rejection_reason, message.negotiation_id)

        # Record outcome
        self._record_negotiation_outcome(message.negotiation_id, "rejected", message.content)

        # Send acknowledgment
        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.EMPLOYER,
            message_type=MessageType.CLARIFICATION,
            content={
                "acknowledgment": "Rejection understood",
                "feedback_request": "Would appreciate feedback for future opportunities",
                "remain_open": True
            },
            round_number=self._get_current_round(message.negotiation_id)
        )

    async def _handle_clarification(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle clarification requests from other parties."""
        logger.info(f"JobSeeker {self.agent_id} handling clarification request")

        request = message.content
        clarification_type = request.get("type", "general")

        response_content = {}

        if clarification_type == "salary_expectations":
            response_content = {
                "salary_range": {
                    "minimum": self.resume.salary_expectation_min,
                    "preferred": self.resume.salary_expectation_max,
                    "flexibility": f"{self.salary_flexibility*100}%"
                },
                "justification": self._justify_salary_expectations()
            }

        elif clarification_type == "availability":
            response_content = {
                "start_date_flexibility": f"{self.resume.start_date_flexibility_days} days",
                "notice_period": "2 weeks standard",
                "remote_preference": self.resume.remote_work_preference
            }

        elif clarification_type == "priorities":
            response_content = {
                "top_priorities": self.negotiation_priorities[:3],
                "decision_factors": self.decision_weights,
                "non_negotiables": self._identify_non_negotiables()
            }

        else:
            response_content = {
                "candidate_profile": self._create_candidate_summary(),
                "key_strengths": self.resume.skills[:5],
                "career_objectives": self.resume.career_goals
            }

        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=self._infer_recipient_type(message.sender_id),
            message_type=MessageType.CLARIFICATION,
            content=response_content,
            round_number=self._get_current_round(message.negotiation_id)
        )

    async def _evaluate_job_proposal(self, proposal: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Comprehensively evaluate a job proposal."""

        # Extract proposal details
        salary_offered = proposal.get("salary_offer", 0)
        benefits_offered = proposal.get("benefits", [])
        remote_policy = proposal.get("remote_policy", "on_site")
        growth_opportunities = proposal.get("growth_opportunities", [])
        company_culture = proposal.get("company_culture", [])
        start_date = proposal.get("start_date")

        evaluation = {}

        # 1. Salary evaluation
        evaluation["salary_score"] = self._evaluate_salary(salary_offered)

        # 2. Benefits evaluation
        evaluation["benefits_score"] = self._evaluate_benefits(benefits_offered)

        # 3. Location/Remote work evaluation
        evaluation["location_score"] = self._evaluate_location_terms(remote_policy)

        # 4. Growth opportunities evaluation
        evaluation["growth_score"] = self._evaluate_growth_opportunities(growth_opportunities)

        # 5. Cultural fit evaluation
        evaluation["culture_score"] = self._evaluate_cultural_fit(company_culture)

        # 6. Timeline evaluation
        evaluation["timeline_score"] = self._evaluate_timeline(start_date)

        # Calculate overall score using weighted average
        evaluation["overall_score"] = (
            evaluation["salary_score"] * self.decision_weights["salary"] +
            evaluation["growth_score"] * self.decision_weights["growth"] +
            evaluation["culture_score"] * self.decision_weights["culture"] +
            evaluation["benefits_score"] * self.decision_weights["benefits"] +
            evaluation["location_score"] * self.decision_weights["location"]
        )

        # Add detailed analysis
        evaluation["strengths"] = self._identify_proposal_strengths(evaluation)
        evaluation["concerns"] = self._identify_proposal_concerns(evaluation)
        evaluation["improvement_areas"] = self._suggest_improvements(evaluation)

        return evaluation

    def _evaluate_salary(self, offered_salary: int) -> float:
        """Evaluate salary offer against expectations."""
        if offered_salary == 0:
            return 0.0

        min_acceptable = self.resume.salary_expectation_min
        preferred_salary = self.resume.salary_expectation_max

        if offered_salary >= preferred_salary:
            return 1.0
        elif offered_salary >= min_acceptable:
            # Linear scale between min and preferred
            range_size = preferred_salary - min_acceptable
            position_in_range = offered_salary - min_acceptable
            return 0.6 + (0.4 * position_in_range / range_size)  # 0.6 to 1.0 scale
        else:
            # Below minimum - calculate how far below
            shortfall_percentage = (min_acceptable - offered_salary) / min_acceptable
            return max(0.0, 0.6 - shortfall_percentage)

    def _evaluate_benefits(self, benefits: List[str]) -> float:
        """Evaluate benefits package."""
        if not benefits:
            return 0.3

        # Define valuable benefits
        high_value_benefits = ["health", "dental", "401k_match", "stock_options", "unlimited_pto"]
        medium_value_benefits = ["vision", "learning_budget", "flexible_hours", "gym_membership"]

        score = 0.0
        for benefit in benefits:
            if benefit in high_value_benefits:
                score += 0.15
            elif benefit in medium_value_benefits:
                score += 0.1
            else:
                score += 0.05

        return min(1.0, score)

    def _evaluate_location_terms(self, remote_policy: str) -> float:
        """Evaluate location and remote work alignment."""
        preference = self.resume.remote_work_preference

        if preference == RemoteWorkPreference.REQUIRED:
            if remote_policy in ["fully_remote", "hybrid"]:
                return 1.0
            else:
                return 0.2  # Major mismatch

        elif preference == RemoteWorkPreference.PREFERRED:
            if remote_policy == "fully_remote":
                return 1.0
            elif remote_policy == "hybrid":
                return 0.8
            else:
                return 0.5

        else:  # No preference
            return 0.7  # Neutral score

    def _evaluate_growth_opportunities(self, growth_opps: List[str]) -> float:
        """Evaluate growth and development opportunities."""
        if not growth_opps:
            return 0.3

        valuable_opps = [
            "promotion_path", "mentorship_program", "leadership_development",
            "conference_budget", "internal_mobility", "technical_track"
        ]

        score = 0.3  # Base score
        for opp in growth_opps:
            if opp in valuable_opps:
                score += 0.15
            else:
                score += 0.1

        return min(1.0, score)

    def _evaluate_cultural_fit(self, company_culture: List[str]) -> float:
        """Evaluate cultural alignment."""
        if not company_culture or not self.resume.cultural_values:
            return 0.6  # Neutral when insufficient data

        matches = 0
        for value in self.resume.cultural_values:
            if any(value.lower() in culture.lower() or culture.lower() in value.lower()
                   for culture in company_culture):
                matches += 1

        if len(self.resume.cultural_values) == 0:
            return 0.6

        match_ratio = matches / len(self.resume.cultural_values)
        return 0.4 + (0.6 * match_ratio)  # 0.4 to 1.0 scale

    def _evaluate_timeline(self, start_date: Optional[str]) -> float:
        """Evaluate start date alignment."""
        if not start_date:
            return 0.7  # Neutral when not specified

        # Simple timeline evaluation - could be enhanced
        return 0.8  # Generally flexible on timeline

    def _identify_proposal_strengths(self, evaluation: Dict[str, Any]) -> List[str]:
        """Identify strong points of the proposal."""
        strengths = []

        if evaluation["salary_score"] >= 0.8:
            strengths.append("Competitive salary offer")
        if evaluation["benefits_score"] >= 0.8:
            strengths.append("Excellent benefits package")
        if evaluation["growth_score"] >= 0.8:
            strengths.append("Strong growth opportunities")
        if evaluation["culture_score"] >= 0.8:
            strengths.append("Great cultural fit")
        if evaluation["location_score"] >= 0.8:
            strengths.append("Ideal work arrangement")

        return strengths

    def _identify_proposal_concerns(self, evaluation: Dict[str, Any]) -> List[str]:
        """Identify areas of concern in the proposal."""
        concerns = []

        if evaluation["salary_score"] < 0.6:
            concerns.append("Salary below expectations")
        if evaluation["benefits_score"] < 0.5:
            concerns.append("Limited benefits package")
        if evaluation["growth_score"] < 0.5:
            concerns.append("Insufficient growth opportunities")
        if evaluation["culture_score"] < 0.5:
            concerns.append("Potential cultural mismatch")
        if evaluation["location_score"] < 0.5:
            concerns.append("Work arrangement concerns")

        return concerns

    def _suggest_improvements(self, evaluation: Dict[str, Any]) -> List[str]:
        """Suggest specific improvements to the proposal."""
        improvements = []

        if evaluation["salary_score"] < 0.7:
            target_salary = int(self.resume.salary_expectation_min * 1.1)
            improvements.append(f"Increase salary to ${target_salary:,}")

        if evaluation["benefits_score"] < 0.6:
            improvements.append("Enhance benefits package (health, 401k match, learning budget)")

        if evaluation["growth_score"] < 0.6:
            improvements.append("Add clear promotion path and mentorship opportunities")

        if evaluation["location_score"] < 0.6:
            improvements.append("Increase remote work flexibility")

        return improvements

    async def _create_counter_proposal(self, message: NegotiationMessage, evaluation: Dict[str, Any]) -> NegotiationMessage:
        """Create a counter-proposal based on evaluation."""

        original_proposal = message.content
        improvements = evaluation["improvement_areas"]

        counter_content = {
            "message_type": "counter_proposal",
            "appreciation": "Thank you for the offer. I'm excited about the opportunity.",
            "areas_for_discussion": improvements,
            "specific_requests": {}
        }

        # Add specific counter-proposals
        if evaluation["salary_score"] < 0.7:
            target_salary = max(
                original_proposal.get("salary_offer", 0) * 1.1,
                self.resume.salary_expectation_min
            )
            counter_content["specific_requests"]["salary"] = int(target_salary)

        if evaluation["benefits_score"] < 0.6:
            counter_content["specific_requests"]["additional_benefits"] = [
                "learning_budget", "flexible_hours", "stock_options"
            ]

        if evaluation["growth_score"] < 0.6:
            counter_content["specific_requests"]["growth_commitment"] = [
                "mentorship_program", "promotion_timeline", "conference_budget"
            ]

        # Add reasoning
        counter_content["reasoning"] = self._explain_counter_proposal_reasoning(evaluation)

        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.EMPLOYER,
            message_type=MessageType.COUNTER_PROPOSAL,
            content=counter_content,
            round_number=self._get_current_round(message.negotiation_id)
        )

    async def _create_acceptance_message(self, message: NegotiationMessage, evaluation: Dict[str, Any]) -> NegotiationMessage:
        """Create an acceptance message."""

        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.EMPLOYER,
            message_type=MessageType.ACCEPTANCE,
            content={
                "acceptance": True,
                "enthusiasm": "High",
                "appreciation": "Thank you for the excellent offer",
                "highlights": evaluation["strengths"],
                "next_steps_readiness": True,
                "commitment": "Fully committed to this opportunity"
            },
            round_number=self._get_current_round(message.negotiation_id)
        )

    async def _create_rejection_message(self, message: NegotiationMessage, evaluation: Dict[str, Any], reason: str) -> NegotiationMessage:
        """Create a rejection message."""

        return NegotiationMessage(
            message_id=f"msg_{datetime.now().timestamp()}",
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.EMPLOYER,
            message_type=MessageType.REJECTION,
            content={
                "rejection": True,
                "reason": reason,
                "appreciation": "Thank you for considering me for this role",
                "main_concerns": evaluation["concerns"],
                "future_interest": "Open to future opportunities if terms improve",
                "professionalism": "Wishing you success in finding the right candidate"
            },
            round_number=self._get_current_round(message.negotiation_id)
        )

    def _explain_counter_proposal_reasoning(self, evaluation: Dict[str, Any]) -> Dict[str, str]:
        """Explain the reasoning behind counter-proposal requests."""
        reasoning = {}

        if evaluation["salary_score"] < 0.7:
            reasoning["salary"] = f"Based on my {self.resume.years_experience} years of experience and market rates for similar roles"

        if evaluation["benefits_score"] < 0.6:
            reasoning["benefits"] = "Enhanced benefits would support professional development and work-life balance"

        if evaluation["growth_score"] < 0.6:
            reasoning["growth"] = "Clear development path aligns with my career goals and would maximize my contribution"

        return reasoning

    def _justify_salary_expectations(self) -> str:
        """Provide justification for salary expectations."""
        justifications = []

        if self.resume.years_experience >= 5:
            justifications.append(f"{self.resume.years_experience} years of proven experience")

        if "Machine Learning" in self.resume.skills or "AI" in self.resume.skills:
            justifications.append("Specialized skills in high-demand AI/ML technologies")

        if "leadership" in self.resume.career_goals.lower():
            justifications.append("Leadership experience and potential")

        return "; ".join(justifications) if justifications else "Market-rate compensation for role requirements"

    def _identify_non_negotiables(self) -> List[str]:
        """Identify non-negotiable requirements."""
        non_negotiables = []

        if self.resume.remote_work_preference == RemoteWorkPreference.REQUIRED:
            non_negotiables.append("Remote work capability")

        if self.resume.salary_expectation_min > 0:
            non_negotiables.append(f"Minimum salary of ${self.resume.salary_expectation_min:,}")

        # Add based on cultural values
        if "work_life_balance" in self.resume.cultural_values:
            non_negotiables.append("Reasonable work-life balance")

        return non_negotiables

    def _create_candidate_summary(self) -> Dict[str, Any]:
        """Create a summary of the candidate's profile."""
        return {
            "experience_years": self.resume.years_experience,
            "key_skills": self.resume.skills[:5],
            "career_focus": self.resume.career_goals,
            "cultural_values": self.resume.cultural_values,
            "education": self.resume.education,
            "negotiation_style": self.negotiation_strategy
        }

    def _record_negotiation_outcome(self, negotiation_id: str, outcome: str, final_terms: Dict[str, Any]) -> None:
        """Record negotiation outcome for learning."""
        outcome_record = {
            "negotiation_id": negotiation_id,
            "outcome": outcome,
            "final_terms": final_terms,
            "timestamp": datetime.now(),
            "strategy_used": self.negotiation_strategy
        }

        self.negotiation_outcomes.append(outcome_record)

        # Keep only recent outcomes
        if len(self.negotiation_outcomes) > 50:
            self.negotiation_outcomes = self.negotiation_outcomes[-50:]

    def _learn_from_rejection(self, reason: str, negotiation_id: str) -> None:
        """Learn from rejection to improve future negotiations."""
        context = self.get_negotiation_context(negotiation_id)

        if reason == "salary_too_high":
            # Learn to be more flexible on salary
            self.learned_preferences["salary_flexibility"] = min(
                self.learned_preferences.get("salary_flexibility", self.salary_flexibility) + 0.05,
                0.3  # Max 30% flexibility
            )

        elif reason == "overqualified":
            # Learn to target more senior roles
            self.learned_preferences["target_seniority"] = "higher"

        elif reason == "cultural_mismatch":
            # Learn to better assess cultural fit
            self.learned_preferences["culture_weight"] = min(
                self.decision_weights["culture"] + 0.05,
                0.4
            )

    def _calculate_excitement_level(self, final_terms: Dict[str, Any]) -> str:
        """Calculate excitement level about the final agreement."""
        # Evaluate final terms
        evaluation = asyncio.run(self._evaluate_job_proposal(final_terms, {}))

        if evaluation["overall_score"] >= 0.9:
            return "Extremely Excited"
        elif evaluation["overall_score"] >= 0.8:
            return "Very Excited"
        elif evaluation["overall_score"] >= 0.7:
            return "Excited"
        else:
            return "Satisfied"

    def _suggest_next_steps(self) -> List[str]:
        """Suggest next steps after agreement."""
        return [
            "Formal offer letter review",
            "Background check coordination",
            "Start date confirmation",
            "Onboarding materials preparation",
            "Team introduction scheduling"
        ]

    async def _create_significant_counter_proposal(self, message: NegotiationMessage, evaluation: Dict[str, Any]) -> NegotiationMessage:
        """Create significant counter-proposal for marginal offers."""
        # Similar to _create_counter_proposal but more extensive changes
        return await self._create_counter_proposal(message, evaluation)

    async def _create_rejection_or_major_counter(self, message: NegotiationMessage, evaluation: Dict[str, Any]) -> NegotiationMessage:
        """Create rejection or major counter-proposal for poor offers."""
        # If too many concerns, reject; otherwise major counter-proposal
        if len(evaluation["concerns"]) >= 3:
            return await self._create_rejection_message(message, evaluation, "multiple_concerns")
        else:
            return await self._create_counter_proposal(message, evaluation)

    async def _create_final_counter_proposal(self, message: NegotiationMessage, evaluation: Dict[str, Any]) -> NegotiationMessage:
        """Create final counter-proposal in later rounds."""
        # More modest requests in final rounds
        return await self._create_counter_proposal(message, evaluation)

    def get_agent_summary(self) -> Dict[str, Any]:
        """Get comprehensive summary of the job seeker agent."""
        return {
            "agent_info": {
                "agent_id": self.agent_id,
                "candidate_name": self.resume.name,
                "experience_years": self.resume.years_experience,
                "negotiation_strategy": self.negotiation_strategy
            },
            "preferences": {
                "salary_range": f"${self.resume.salary_expectation_min:,} - ${self.resume.salary_expectation_max:,}",
                "remote_preference": self.resume.remote_work_preference,
                "top_priorities": self.negotiation_priorities[:3],
                "cultural_values": self.resume.cultural_values
            },
            "personality": {
                "risk_tolerance": self.risk_tolerance,
                "decision_weights": self.decision_weights,
                "personality_traits": self.personality_traits
            },
            "performance": self.get_performance_summary(),
            "negotiation_history": {
                "total_negotiations": len(self.negotiation_outcomes),
                "recent_outcomes": [outcome["outcome"] for outcome in self.negotiation_outcomes[-5:]]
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

    async def test_job_seeker_agent():
        """Test the JobSeekerAgent implementation."""
        print("🔧 Testing JobSeekerAgent...")

        # Load a sample resume from our generated data
        try:
            with open('../data/enhanced_resumes.json', 'r') as f:
                resumes_data = json.load(f)

            # Use first resume for testing
            resume_data = resumes_data[0]
            resume = EnhancedResume(**resume_data)

        except:
            # Fallback to creating test resume
            resume = EnhancedResume(
                resume_id="test_res_001",
                name="Alice Johnson",
                email="alice@email.com",
                location="San Francisco",
                years_experience=5,
                skills=["Python", "Machine Learning", "AWS", "React"],
                experience_text="Senior ML engineer with startup experience",
                education="MS Computer Science, Stanford",
                salary_expectation_min=140000,
                salary_expectation_max=180000,
                remote_work_preference=RemoteWorkPreference.PREFERRED,
                cultural_values=["innovation", "growth", "work_life_balance"],
                career_goals="Lead technical projects in AI/ML space",
                negotiation_priorities=["growth", "salary", "culture"]
            )

        # Create JobSeeker agent
        agent = JobSeekerAgent("jsa_test_001", resume, "balanced")
        await agent.start()

        print(f"✅ Created JobSeeker agent for {resume.name}")

        # Test proposal evaluation
        test_proposal = {
            "salary_offer": 150000,
            "benefits": ["health", "dental", "401k_match", "learning_budget"],
            "remote_policy": "hybrid",
            "growth_opportunities": ["mentorship_program", "promotion_path"],
            "company_culture": ["innovation", "collaboration"],
            "start_date": "2024-03-15"
        }

        evaluation = await agent._evaluate_job_proposal(test_proposal, {})
        print(f"✅ Proposal evaluation completed - Overall score: {evaluation['overall_score']:.2f}")

        # Test message handling - simulate receiving a proposal
        test_negotiation_id = "test_negotiation_001"
        await agent.join_negotiation(test_negotiation_id, {"job_title": "Senior ML Engineer"})

        proposal_message = NegotiationMessage(
            message_id="test_msg_001",
            negotiation_id=test_negotiation_id,
            sender_id="ea_test_001",
            recipient_id=agent.agent_id,
            sender_type=AgentType.EMPLOYER,
            recipient_type=AgentType.JOB_SEEKER,
            message_type=MessageType.PROPOSAL,
            content=test_proposal,
            round_number=1
        )

        response = await agent._handle_proposal(proposal_message)
        print(f"✅ Handled proposal - Response type: {response.message_type if response else 'None'}")

        if response:
            print(f"   Response content keys: {list(response.content.keys())}")

        # Test agent summary
        summary = agent.get_agent_summary()
        print(f"✅ Generated agent summary with {len(summary)} sections")

        # Test personality analysis
        print(f"✅ Personality traits: {agent.personality_traits}")
        print(f"✅ Risk tolerance: {agent.risk_tolerance:.2f}")
        print(f"✅ Decision weights: {agent.decision_weights}")

        await agent.stop()
        print("✅ JobSeekerAgent tests completed successfully!")

    # Run the test
    try:
        asyncio.run(test_job_seeker_agent())
    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()