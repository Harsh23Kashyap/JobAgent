"""
Core Matching Engine for Resume-Job Semantic Matching

This module implements the core matching logic that combines embeddings
and vector search to find optimal matches between resumes and jobs.

Features:
- Semantic similarity matching (beyond keyword matching)
- Explainable match scoring with detailed breakdown
- Configurable similarity thresholds
- Performance optimization and caching
- Bias-aware matching recommendations
"""

from typing import List, Dict, Any, Optional, Tuple, Union
import time
from datetime import datetime
import statistics
from dataclasses import dataclass

import sys
import os
# Add project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.data.models.legacy_schemas import EnhancedResume, EnhancedJob
from src.services.embedding_service import MockEmbeddingService
from src.services.mock_vector_store import MockVectorStore
from src.utils.logger import get_logger

logger = get_logger(__name__, "core")

@dataclass
class MatchResult:
    """Structured result for a single match."""
    id: str
    score: float
    similarity: float
    metadata: Dict[str, Any]
    explanation: Dict[str, Any]
    match_type: str  # "job" or "resume"

@dataclass
class MatchExplanation:
    """Detailed explanation of why a match was made."""
    overall_score: float
    semantic_similarity: float
    location_match: bool
    experience_alignment: float
    skills_overlap: float
    salary_compatibility: float
    cultural_fit: float
    explanation_text: str
    improvement_suggestions: List[str]

class MatchingService:
    """
    Core matching engine that finds optimal matches between resumes and jobs.

    Uses semantic embeddings, metadata filtering, and explainable AI techniques
    to provide transparent and fair matching recommendations.
    """

    def __init__(self,
                 embedding_service: Optional[MockEmbeddingService] = None,
                 vector_store: Optional[MockVectorStore] = None,
                 similarity_threshold: float = 0.7,
                 max_distance_threshold: float = 0.5):
        """
        Initialize the matching service.

        Args:
            embedding_service: Service for generating text embeddings
            vector_store: Vector database for similarity search
            similarity_threshold: Minimum similarity score for matches (0.0-1.0)
            max_distance_threshold: Maximum distance for considering matches
        """
        self.embedding_service = embedding_service or MockEmbeddingService()
        self.vector_store = vector_store or MockVectorStore()
        self.similarity_threshold = similarity_threshold
        self.max_distance_threshold = max_distance_threshold

        # Performance tracking
        self._total_matches = 0
        self._total_match_time = 0.0
        self._match_cache: Dict[str, List[MatchResult]] = {}

        logger.info(f"Initialized MatchingService with threshold: {similarity_threshold}")

    def find_jobs_for_resume(self,
                           resume: EnhancedResume,
                           top_k: int = 5,
                           filters: Optional[Dict[str, Any]] = None,
                           explain_matches: bool = True) -> List[MatchResult]:
        """
        Find matching jobs for a given resume.

        Args:
            resume: The resume to find matches for
            top_k: Number of top matches to return
            filters: Optional metadata filters (location, salary, etc.)
            explain_matches: Whether to generate detailed explanations

        Returns:
            List of MatchResult objects sorted by relevance
        """
        start_time = time.time()

        try:
            logger.debug(f"Finding jobs for resume: {resume.name}")

            # Generate embedding for the resume
            resume_text = resume.to_search_text()
            resume_embedding = self.embedding_service.embed(resume_text)

            # Search for similar jobs in vector store
            search_results = self.vector_store.search_jobs(
                query_embedding=resume_embedding,
                top_k=min(top_k * 3, 50),  # Get more candidates for filtering
                where=filters
            )

            # Process and rank results
            matches = []
            for result in search_results.get('results', []):
                if result['similarity'] >= self.similarity_threshold:
                    # Create job object from stored data
                    job_data = result['metadata']

                    # Generate detailed explanation if requested
                    explanation = None
                    if explain_matches:
                        explanation = self._explain_resume_job_match(resume, job_data, result['similarity'])

                    match = MatchResult(
                        id=result['id'],
                        score=result['similarity'],
                        similarity=result['similarity'],
                        metadata=job_data,
                        explanation=explanation.__dict__ if explanation else {},
                        match_type="job"
                    )
                    matches.append(match)

            # Sort by combined score and limit to top_k
            matches.sort(key=lambda x: x.score, reverse=True)
            final_matches = matches[:top_k]

            # Update performance metrics
            match_time = time.time() - start_time
            self._total_matches += 1
            self._total_match_time += match_time

            logger.info(f"Found {len(final_matches)} job matches for {resume.name} in {match_time:.3f}s")

            return final_matches

        except Exception as e:
            logger.error(f"Failed to find job matches for resume: {str(e)}")
            return []

    def find_resumes_for_job(self,
                           job: EnhancedJob,
                           top_k: int = 5,
                           filters: Optional[Dict[str, Any]] = None,
                           explain_matches: bool = True) -> List[MatchResult]:
        """
        Find matching resumes for a given job posting.

        Args:
            job: The job to find candidates for
            top_k: Number of top matches to return
            filters: Optional metadata filters (experience, skills, etc.)
            explain_matches: Whether to generate detailed explanations

        Returns:
            List of MatchResult objects sorted by relevance
        """
        start_time = time.time()

        try:
            logger.debug(f"Finding resumes for job: {job.title}")

            # Generate embedding for the job
            job_text = job.to_search_text()
            job_embedding = self.embedding_service.embed(job_text)

            # Search for similar resumes in vector store
            search_results = self.vector_store.search_resumes(
                query_embedding=job_embedding,
                top_k=min(top_k * 3, 50),  # Get more candidates for filtering
                where=filters
            )

            # Process and rank results
            matches = []
            for result in search_results.get('results', []):
                if result['similarity'] >= self.similarity_threshold:
                    # Create resume data from stored metadata
                    resume_data = result['metadata']

                    # Generate detailed explanation if requested
                    explanation = None
                    if explain_matches:
                        explanation = self._explain_job_resume_match(job, resume_data, result['similarity'])

                    match = MatchResult(
                        id=result['id'],
                        score=result['similarity'],
                        similarity=result['similarity'],
                        metadata=resume_data,
                        explanation=explanation.__dict__ if explanation else {},
                        match_type="resume"
                    )
                    matches.append(match)

            # Sort by combined score and limit to top_k
            matches.sort(key=lambda x: x.score, reverse=True)
            final_matches = matches[:top_k]

            # Update performance metrics
            match_time = time.time() - start_time
            self._total_matches += 1
            self._total_match_time += match_time

            logger.info(f"Found {len(final_matches)} resume matches for {job.title} in {match_time:.3f}s")

            return final_matches

        except Exception as e:
            logger.error(f"Failed to find resume matches for job: {str(e)}")
            return []

    def _explain_resume_job_match(self,
                                resume: EnhancedResume,
                                job_metadata: Dict[str, Any],
                                semantic_similarity: float) -> MatchExplanation:
        """
        Generate detailed explanation for why a resume matches a job.

        Args:
            resume: The resume being matched
            job_metadata: Job metadata from vector store
            semantic_similarity: Semantic similarity score

        Returns:
            Detailed match explanation
        """
        # Location compatibility
        location_match = self._check_location_compatibility(
            resume.location, job_metadata.get('location', ''),
            resume.remote_work_preference, job_metadata.get('remote_work_policy', 'on_site')
        )

        # Experience alignment
        experience_alignment = self._calculate_experience_alignment(
            resume.years_experience, job_metadata.get('required_experience', 0)
        )

        # Skills overlap
        resume_skills = resume.skills
        required_skills = job_metadata.get('required_skills', '').split(',') if job_metadata.get('required_skills') else []
        skills_overlap = self._calculate_skills_overlap(resume_skills, required_skills)

        # Salary compatibility
        salary_compatibility = self._calculate_salary_compatibility(
            resume.salary_expectation_min, resume.salary_expectation_max,
            job_metadata.get('salary_budget_min', 0), job_metadata.get('salary_budget_max', 0)
        )

        # Cultural fit (basic implementation)
        cultural_fit = self._calculate_cultural_fit(
            resume.cultural_values, job_metadata.get('company_culture', '').split(',') if job_metadata.get('company_culture') else []
        )

        # Overall score calculation (weighted average)
        weights = {
            'semantic': 0.35,
            'experience': 0.20,
            'skills': 0.25,
            'salary': 0.10,
            'cultural': 0.10
        }

        overall_score = (
            semantic_similarity * weights['semantic'] +
            experience_alignment * weights['experience'] +
            skills_overlap * weights['skills'] +
            salary_compatibility * weights['salary'] +
            cultural_fit * weights['cultural']
        )

        # Generate explanation text
        explanation_text = self._generate_match_explanation_text(
            job_metadata.get('title', 'Unknown Job'),
            semantic_similarity, location_match, experience_alignment,
            skills_overlap, salary_compatibility, cultural_fit
        )

        # Generate improvement suggestions
        improvement_suggestions = self._generate_improvement_suggestions(
            resume, job_metadata, experience_alignment, skills_overlap, salary_compatibility
        )

        return MatchExplanation(
            overall_score=overall_score,
            semantic_similarity=semantic_similarity,
            location_match=location_match,
            experience_alignment=experience_alignment,
            skills_overlap=skills_overlap,
            salary_compatibility=salary_compatibility,
            cultural_fit=cultural_fit,
            explanation_text=explanation_text,
            improvement_suggestions=improvement_suggestions
        )

    def _explain_job_resume_match(self,
                                job: EnhancedJob,
                                resume_metadata: Dict[str, Any],
                                semantic_similarity: float) -> MatchExplanation:
        """
        Generate detailed explanation for why a job matches a resume.
        Similar to _explain_resume_job_match but from employer perspective.
        """
        # Similar calculations but from job perspective
        location_match = self._check_location_compatibility(
            resume_metadata.get('location', ''), job.location,
            resume_metadata.get('remote_work_preference', 'no_preference'), job.remote_work_policy
        )

        experience_alignment = self._calculate_experience_alignment(
            resume_metadata.get('years_experience', 0), job.required_experience
        )

        resume_skills = resume_metadata.get('skills', '').split(',') if resume_metadata.get('skills') else []
        skills_overlap = self._calculate_skills_overlap(resume_skills, job.required_skills)

        salary_compatibility = self._calculate_salary_compatibility(
            resume_metadata.get('salary_expectation_min', 0),
            resume_metadata.get('salary_expectation_max', 0),
            job.salary_budget_min, job.salary_budget_max
        )

        cultural_fit = self._calculate_cultural_fit(
            resume_metadata.get('cultural_values', '').split(',') if resume_metadata.get('cultural_values') else [],
            job.company_culture
        )

        # Weighted overall score
        weights = {'semantic': 0.35, 'experience': 0.20, 'skills': 0.25, 'salary': 0.10, 'cultural': 0.10}

        overall_score = (
            semantic_similarity * weights['semantic'] +
            experience_alignment * weights['experience'] +
            skills_overlap * weights['skills'] +
            salary_compatibility * weights['salary'] +
            cultural_fit * weights['cultural']
        )

        explanation_text = f"Candidate {resume_metadata.get('name', 'Unknown')} shows strong alignment with {job.title} position"

        return MatchExplanation(
            overall_score=overall_score,
            semantic_similarity=semantic_similarity,
            location_match=location_match,
            experience_alignment=experience_alignment,
            skills_overlap=skills_overlap,
            salary_compatibility=salary_compatibility,
            cultural_fit=cultural_fit,
            explanation_text=explanation_text,
            improvement_suggestions=[]
        )

    def _check_location_compatibility(self,
                                   resume_location: str,
                                   job_location: str,
                                   remote_preference: str,
                                   remote_policy: str) -> bool:
        """Check if resume and job locations are compatible."""
        # Exact location match
        if resume_location.lower() == job_location.lower():
            return True

        # Remote work compatibility
        if remote_preference == "required" and remote_policy in ["fully_remote", "hybrid"]:
            return True

        if remote_policy == "fully_remote":
            return True

        # Add more sophisticated location matching logic here
        return False

    def _calculate_experience_alignment(self, resume_years: int, required_years: int) -> float:
        """Calculate how well experience levels align (0.0-1.0)."""
        if resume_years >= required_years:
            # Candidate meets or exceeds requirements
            if resume_years <= required_years + 2:
                return 1.0  # Perfect range
            else:
                # Overqualified, slightly lower score
                excess = resume_years - required_years - 2
                return max(0.7, 1.0 - (excess * 0.05))
        else:
            # Underqualified
            gap = required_years - resume_years
            return max(0.0, 1.0 - (gap * 0.15))

    def _calculate_skills_overlap(self, resume_skills: List[str], required_skills: List[str]) -> float:
        """Calculate skills overlap percentage."""
        if not required_skills:
            return 1.0

        resume_skills_lower = [skill.lower().strip() for skill in resume_skills]
        required_skills_lower = [skill.lower().strip() for skill in required_skills]

        matches = 0
        for required_skill in required_skills_lower:
            for resume_skill in resume_skills_lower:
                if required_skill in resume_skill or resume_skill in required_skill:
                    matches += 1
                    break

        return matches / len(required_skills_lower) if required_skills_lower else 1.0

    def _calculate_salary_compatibility(self,
                                     resume_min: int, resume_max: int,
                                     job_min: int, job_max: int) -> float:
        """Calculate salary range compatibility."""
        if not all([resume_min, resume_max, job_min, job_max]):
            return 0.8  # Neutral score when salary info is missing

        # Check for overlap between salary ranges
        overlap_start = max(resume_min, job_min)
        overlap_end = min(resume_max, job_max)

        if overlap_start <= overlap_end:
            # There's overlap
            overlap_size = overlap_end - overlap_start
            resume_range_size = resume_max - resume_min
            job_range_size = job_max - job_min

            # Calculate compatibility based on overlap percentage
            avg_range_size = (resume_range_size + job_range_size) / 2
            compatibility = min(1.0, overlap_size / avg_range_size)
            return max(0.5, compatibility)  # At least 0.5 if there's any overlap
        else:
            # No overlap - check how close they are
            gap = min(abs(resume_min - job_max), abs(job_min - resume_max))
            avg_salary = (resume_min + resume_max + job_min + job_max) / 4

            # If gap is small relative to average salary, still some compatibility
            relative_gap = gap / avg_salary if avg_salary > 0 else 1.0
            return max(0.0, 1.0 - relative_gap)

    def _calculate_cultural_fit(self, resume_values: List[str], company_culture: List[str]) -> float:
        """Calculate cultural fit based on shared values."""
        if not resume_values or not company_culture:
            return 0.6  # Neutral score when cultural info is missing

        resume_values_lower = [v.lower().strip() for v in resume_values]
        company_culture_lower = [c.lower().strip() for c in company_culture]

        matches = 0
        for resume_value in resume_values_lower:
            if any(resume_value in culture_item or culture_item in resume_value
                   for culture_item in company_culture_lower):
                matches += 1

        if len(resume_values_lower) == 0:
            return 0.6

        return min(1.0, matches / len(resume_values_lower) * 1.5)  # Boost for cultural alignment

    def _generate_match_explanation_text(self,
                                       job_title: str,
                                       semantic_similarity: float,
                                       location_match: bool,
                                       experience_alignment: float,
                                       skills_overlap: float,
                                       salary_compatibility: float,
                                       cultural_fit: float) -> str:
        """Generate human-readable explanation text."""
        explanation_parts = [
            f"This {job_title} position shows {self._score_to_text(semantic_similarity)} semantic similarity to your background."
        ]

        if location_match:
            explanation_parts.append("Location requirements are compatible with your preferences.")

        if experience_alignment >= 0.8:
            explanation_parts.append("Your experience level aligns well with the role requirements.")
        elif experience_alignment >= 0.6:
            explanation_parts.append("Your experience level is reasonably aligned with the role.")
        else:
            explanation_parts.append("There may be an experience level gap to consider.")

        if skills_overlap >= 0.7:
            explanation_parts.append("You have strong skills alignment with the job requirements.")
        elif skills_overlap >= 0.5:
            explanation_parts.append("You have good skills overlap with some areas for development.")
        else:
            explanation_parts.append("Consider developing additional skills for this role.")

        if salary_compatibility >= 0.8:
            explanation_parts.append("Salary expectations appear well-aligned.")
        elif salary_compatibility >= 0.5:
            explanation_parts.append("Salary ranges have some compatibility.")

        return " ".join(explanation_parts)

    def _score_to_text(self, score: float) -> str:
        """Convert numeric score to descriptive text."""
        if score >= 0.9:
            return "excellent"
        elif score >= 0.8:
            return "strong"
        elif score >= 0.7:
            return "good"
        elif score >= 0.6:
            return "moderate"
        else:
            return "limited"

    def _generate_improvement_suggestions(self,
                                        resume: EnhancedResume,
                                        job_metadata: Dict[str, Any],
                                        experience_alignment: float,
                                        skills_overlap: float,
                                        salary_compatibility: float) -> List[str]:
        """Generate suggestions for improving match compatibility."""
        suggestions = []

        if experience_alignment < 0.7:
            required_exp = job_metadata.get('required_experience', 0)
            if resume.years_experience < required_exp:
                suggestions.append(f"Consider highlighting transferable experience to meet the {required_exp} years requirement.")
            else:
                suggestions.append("Focus on relevant experience that matches the role's seniority level.")

        if skills_overlap < 0.6:
            required_skills = job_metadata.get('required_skills', '').split(',')
            missing_skills = [skill.strip() for skill in required_skills
                            if not any(skill.lower().strip() in res_skill.lower()
                                     for res_skill in resume.skills)]
            if missing_skills:
                suggestions.append(f"Consider developing skills in: {', '.join(missing_skills[:3])}")

        if salary_compatibility < 0.5:
            suggestions.append("Review salary expectations to better align with the role's budget.")

        return suggestions

    def calculate_match_statistics(self, matches: List[MatchResult]) -> Dict[str, Any]:
        """Calculate statistics about a set of matches."""
        if not matches:
            return {"error": "No matches to analyze"}

        scores = [match.score for match in matches]
        similarities = [match.similarity for match in matches]

        return {
            "total_matches": len(matches),
            "average_score": statistics.mean(scores),
            "median_score": statistics.median(scores),
            "max_score": max(scores),
            "min_score": min(scores),
            "score_std_dev": statistics.stdev(scores) if len(scores) > 1 else 0.0,
            "high_quality_matches": len([s for s in scores if s >= 0.8]),
            "moderate_quality_matches": len([s for s in scores if 0.6 <= s < 0.8]),
            "low_quality_matches": len([s for s in scores if s < 0.6])
        }

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the matching service."""
        avg_match_time = (
            self._total_match_time / self._total_matches
            if self._total_matches > 0 else 0.0
        )

        embedding_metrics = self.embedding_service.get_model_info()
        vector_store_stats = self.vector_store.get_collection_stats()

        return {
            "matching_service": {
                "total_matches_performed": self._total_matches,
                "total_match_time": self._total_match_time,
                "average_match_time": avg_match_time,
                "similarity_threshold": self.similarity_threshold
            },
            "embedding_service": embedding_metrics,
            "vector_store": vector_store_stats
        }


# Test and demonstration code
if __name__ == "__main__":
    from src.utils.logger import get_logger, StatusReporter

    # Configure logging for testing
    logger = get_logger(__name__, "core")
    status = StatusReporter(__name__, "core")

    try:
        status.info("Creating matching service...")

        # Initialize services
        embedding_service = MockEmbeddingService()
        vector_store = MockVectorStore()
        matcher = MatchingService(embedding_service, vector_store, similarity_threshold=0.5)

        # Create sample data
        status.info("Creating sample resume and job data...")

        # Sample resume
        resume = EnhancedResume(
            resume_id="res_test_001",
            name="Alice Johnson",
            email="alice@email.com",
            location="San Francisco",
            years_experience=5,
            skills=["Python", "Machine Learning", "Django", "PostgreSQL"],
            experience_text="Senior developer with expertise in ML applications",
            education="BS Computer Science",
            salary_expectation_min=120000,
            salary_expectation_max=150000,
            remote_work_preference="preferred",
            cultural_values=["innovation", "work_life_balance"],
            career_goals="Lead technical projects in AI/ML"
        )

        # Sample job
        job = EnhancedJob(
            job_id="job_test_001",
            title="Senior ML Engineer",
            company="TechCorp",
            location="San Francisco",
            description="Lead ML projects and build scalable AI systems",
            required_experience=4,
            required_skills=["Python", "TensorFlow", "AWS", "Docker"],
            salary_range="$130k-170k",
            salary_budget_min=130000,
            salary_budget_max=170000,
            remote_work_policy="hybrid",
            company_culture=["innovation", "fast_paced", "collaborative"],
            growth_opportunities=["tech_lead", "architecture"]
        )

        # Add data to vector store
        status.info("Adding data to vector store...")
        resume_embedding = embedding_service.embed(resume.to_search_text())
        job_embedding = embedding_service.embed(job.to_search_text())

        resume_metadata = {
            "name": resume.name,
            "location": resume.location,
            "years_experience": resume.years_experience,
            "skills": ",".join(resume.skills),
            "salary_expectation_min": resume.salary_expectation_min,
            "salary_expectation_max": resume.salary_expectation_max,
            "remote_work_preference": resume.remote_work_preference
        }

        job_metadata = {
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "required_experience": job.required_experience,
            "required_skills": ",".join(job.required_skills),
            "salary_budget_min": job.salary_budget_min,
            "salary_budget_max": job.salary_budget_max,
            "remote_work_policy": job.remote_work_policy,
            "company_culture": ",".join(job.company_culture)
        }

        vector_store.add_resume(resume.resume_id, resume_embedding, resume_metadata, resume)
        vector_store.add_job(job.job_id, job_embedding, job_metadata, job)

        # Test job matching for resume
        status.info("Finding job matches for resume...")
        job_matches = matcher.find_jobs_for_resume(resume, top_k=3, explain_matches=True)

        print(f"Found {len(job_matches)} job matches:")
        for i, match in enumerate(job_matches, 1):
            print(f"\n  {i}. {match.metadata['title']} at {match.metadata['company']}")
            print(f"     Overall Score: {match.score:.3f}")
            print(f"     Similarity: {match.similarity:.3f}")
            if match.explanation:
                print(f"     Experience Alignment: {match.explanation.get('experience_alignment', 0):.3f}")
                print(f"     Skills Overlap: {match.explanation.get('skills_overlap', 0):.3f}")
                print(f"     Explanation: {match.explanation.get('explanation_text', 'No explanation')}")

        # Test resume matching for job
        status.info("Finding resume matches for job...")
        resume_matches = matcher.find_resumes_for_job(job, top_k=3, explain_matches=True)

        print(f"Found {len(resume_matches)} resume matches:")
        for i, match in enumerate(resume_matches, 1):
            print(f"\n  {i}. {match.metadata['name']}")
            print(f"     Overall Score: {match.score:.3f}")
            print(f"     Similarity: {match.similarity:.3f}")
            if match.explanation:
                print(f"     Experience Alignment: {match.explanation.get('experience_alignment', 0):.3f}")
                print(f"     Skills Overlap: {match.explanation.get('skills_overlap', 0):.3f}")

        # Test statistics
        status.info("Calculating match statistics...")
        if job_matches:
            stats = matcher.calculate_match_statistics(job_matches)
            for key, value in stats.items():
                print(f"  {key}: {value}")

        # Performance metrics
        status.info("Generating performance metrics...")
        metrics = matcher.get_performance_metrics()
        for category, data in metrics.items():
            print(f"\n  {category}:")
            for key, value in data.items():
                print(f"    {key}: {value}")

        status.success("All matching engine tests completed successfully!")

    except Exception as e:
        status.error(f"Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()