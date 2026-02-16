"""
Multi-Modal Similarity Engine for Resume Matcher
Implements multiple similarity algorithms and intelligent aggregation
"""

import asyncio
import math
import numpy as np
from typing import Dict, Any, List, Optional, Tuple, Set
from dataclasses import dataclass
from datetime import datetime
import re
from collections import Counter

from src.core.enhanced_config import get_enhanced_config_manager, is_feature_enabled
from src.core.cache_service import get_cache_service
from src.utils.logger import get_logger

logger = get_logger(__name__, "similarity")

@dataclass
class SimilarityResult:
    """Result from a similarity calculation"""
    score: float
    method: str
    confidence: float
    details: Dict[str, Any]
    processing_time_ms: float

@dataclass
class AggregatedSimilarityResult:
    """Aggregated result from multiple similarity methods"""
    overall_score: float
    method_scores: Dict[str, SimilarityResult]
    confidence: float
    explanation: str
    metadata: Dict[str, Any]
    processing_time_ms: float = 0.0

class SemanticSimilarityCalculator:
    """Semantic similarity using text embeddings"""

    def __init__(self):
        self.config = get_enhanced_config_manager().get_similarity_config()
        self.method_config = self.config.get('methods', {}).get('semantic', {})

    async def calculate_similarity(self, resume_text: str, job_text: str) -> SimilarityResult:
        """Calculate semantic similarity between resume and job descriptions"""
        start_time = datetime.now()

        try:
            # For now, use a simple TF-IDF based approach as a semantic proxy
            # In production, this would use sentence transformers or similar
            similarity_score = self._calculate_text_similarity(resume_text, job_text)

            # Calculate confidence based on text length and overlap
            confidence = self._calculate_confidence(resume_text, job_text, similarity_score)

            processing_time = (datetime.now() - start_time).total_seconds() * 1000

            return SimilarityResult(
                score=similarity_score,
                method="semantic",
                confidence=confidence,
                details={
                    "resume_length": len(resume_text),
                    "job_length": len(job_text),
                    "common_words": self._get_common_words(resume_text, job_text)
                },
                processing_time_ms=processing_time
            )

        except Exception as e:
            logger.error(f"Semantic similarity calculation failed: {str(e)}")
            return SimilarityResult(
                score=0.0,
                method="semantic",
                confidence=0.0,
                details={"error": str(e)},
                processing_time_ms=0.0
            )

    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """Calculate TF-IDF based similarity as semantic proxy"""
        # Clean and tokenize texts
        words1 = self._tokenize_text(text1.lower())
        words2 = self._tokenize_text(text2.lower())

        if not words1 or not words2:
            return 0.0

        # Calculate TF (Term Frequency)
        tf1 = Counter(words1)
        tf2 = Counter(words2)

        # Get all unique words
        all_words = set(words1) | set(words2)

        # Calculate TF-IDF vectors (simplified - no IDF component for now)
        vec1 = [tf1.get(word, 0) for word in all_words]
        vec2 = [tf2.get(word, 0) for word in all_words]

        # Calculate cosine similarity
        return self._cosine_similarity(vec1, vec2)

    def _tokenize_text(self, text: str) -> List[str]:
        """Tokenize text into meaningful words"""
        # Remove special characters and split
        text = re.sub(r'[^\w\s]', ' ', text)
        words = text.split()

        # Filter out stop words and short words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'
        }

        return [word for word in words if len(word) > 2 and word not in stop_words]

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        if not vec1 or not vec2:
            return 0.0

        # Calculate dot product
        dot_product = sum(a * b for a, b in zip(vec1, vec2))

        # Calculate magnitudes
        magnitude1 = math.sqrt(sum(a * a for a in vec1))
        magnitude2 = math.sqrt(sum(a * a for a in vec2))

        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0

        return dot_product / (magnitude1 * magnitude2)

    def _calculate_confidence(self, text1: str, text2: str, score: float) -> float:
        """Calculate confidence in the similarity score"""
        # Base confidence on text lengths and score
        min_length = 50  # Minimum text length for high confidence
        len1, len2 = len(text1), len(text2)

        # Length factor (0-1)
        length_factor = min(1.0, min(len1, len2) / min_length)

        # Score factor (higher scores get higher confidence)
        score_factor = score

        # Combine factors
        confidence = (length_factor * 0.6) + (score_factor * 0.4)

        return min(1.0, confidence)

    def _get_common_words(self, text1: str, text2: str) -> List[str]:
        """Get common meaningful words between texts"""
        words1 = set(self._tokenize_text(text1.lower()))
        words2 = set(self._tokenize_text(text2.lower()))

        common = words1 & words2
        return sorted(list(common))[:10]  # Return top 10 common words

class KeywordSimilarityCalculator:
    """Keyword-based similarity using TF-IDF"""

    def __init__(self):
        self.config = get_enhanced_config_manager().get_similarity_config()
        self.method_config = self.config.get('methods', {}).get('keyword', {})

    async def calculate_similarity(self, resume_keywords: List[str], job_keywords: List[str]) -> SimilarityResult:
        """Calculate keyword-based similarity"""
        start_time = datetime.now()

        try:
            # Extract keywords from text if strings are provided
            if isinstance(resume_keywords, str):
                resume_keywords = self._extract_keywords(resume_keywords)
            if isinstance(job_keywords, str):
                job_keywords = self._extract_keywords(job_keywords)

            # Calculate Jaccard similarity
            similarity_score = self._calculate_jaccard_similarity(resume_keywords, job_keywords)

            # Calculate TF-IDF weighted similarity
            tfidf_score = self._calculate_tfidf_similarity(resume_keywords, job_keywords)

            # Combine scores
            final_score = (similarity_score * 0.6) + (tfidf_score * 0.4)

            # Calculate confidence
            confidence = self._calculate_keyword_confidence(resume_keywords, job_keywords, final_score)

            processing_time = (datetime.now() - start_time).total_seconds() * 1000

            return SimilarityResult(
                score=final_score,
                method="keyword",
                confidence=confidence,
                details={
                    "resume_keywords": len(resume_keywords),
                    "job_keywords": len(job_keywords),
                    "common_keywords": list(set(resume_keywords) & set(job_keywords)),
                    "jaccard_score": similarity_score,
                    "tfidf_score": tfidf_score
                },
                processing_time_ms=processing_time
            )

        except Exception as e:
            logger.error(f"Keyword similarity calculation failed: {str(e)}")
            return SimilarityResult(
                score=0.0,
                method="keyword",
                confidence=0.0,
                details={"error": str(e)},
                processing_time_ms=0.0
            )

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text"""
        # Simple keyword extraction - in production, use NLP libraries
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())

        # Remove common stop words
        stop_words = {
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had',
            'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his',
            'how', 'man', 'new', 'now', 'old', 'see', 'two', 'way', 'who', 'boy',
            'did', 'its', 'let', 'put', 'say', 'she', 'too', 'use'
        }

        keywords = [word for word in words if word not in stop_words and len(word) > 2]

        # Return unique keywords with frequency
        keyword_counts = Counter(keywords)
        return list(keyword_counts.keys())

    def _calculate_jaccard_similarity(self, list1: List[str], list2: List[str]) -> float:
        """Calculate Jaccard similarity between two lists"""
        set1, set2 = set(list1), set(list2)

        if not set1 and not set2:
            return 1.0

        if not set1 or not set2:
            return 0.0

        intersection = len(set1 & set2)
        union = len(set1 | set2)

        return intersection / union if union > 0 else 0.0

    def _calculate_tfidf_similarity(self, keywords1: List[str], keywords2: List[str]) -> float:
        """Calculate TF-IDF weighted similarity"""
        # Simple TF calculation (frequency in document)
        tf1 = Counter(keywords1)
        tf2 = Counter(keywords2)

        # Get all unique terms
        all_terms = set(keywords1) | set(keywords2)

        if not all_terms:
            return 0.0

        # Calculate cosine similarity of TF vectors
        vec1 = [tf1.get(term, 0) for term in all_terms]
        vec2 = [tf2.get(term, 0) for term in all_terms]

        # Normalize vectors
        norm1 = math.sqrt(sum(x * x for x in vec1))
        norm2 = math.sqrt(sum(x * x for x in vec2))

        if norm1 == 0 or norm2 == 0:
            return 0.0

        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        return dot_product / (norm1 * norm2)

    def _calculate_keyword_confidence(self, keywords1: List[str], keywords2: List[str], score: float) -> float:
        """Calculate confidence in keyword similarity"""
        # Base confidence on number of keywords and score
        min_keywords = 5  # Minimum keywords for high confidence

        keyword_factor = min(1.0, min(len(keywords1), len(keywords2)) / min_keywords)
        score_factor = score

        confidence = (keyword_factor * 0.7) + (score_factor * 0.3)
        return min(1.0, confidence)

class SkillsSimilarityCalculator:
    """Skills-based similarity using skill matching"""

    def __init__(self):
        self.config = get_enhanced_config_manager().get_similarity_config()
        self.method_config = self.config.get('methods', {}).get('skills', {})

    async def calculate_similarity(self, resume_skills: List[str], job_skills: List[str]) -> SimilarityResult:
        """Calculate skills-based similarity"""
        start_time = datetime.now()

        try:
            # Normalize skills (lowercase, remove spaces)
            resume_skills_norm = [self._normalize_skill(skill) for skill in resume_skills]
            job_skills_norm = [self._normalize_skill(skill) for skill in job_skills]

            # Calculate exact match similarity
            exact_score = self._calculate_exact_match_similarity(resume_skills_norm, job_skills_norm)

            # Calculate fuzzy match similarity
            fuzzy_score = self._calculate_fuzzy_match_similarity(resume_skills_norm, job_skills_norm)

            # Calculate category-based similarity (e.g., programming languages, frameworks)
            category_score = self._calculate_category_similarity(resume_skills_norm, job_skills_norm)

            # Combine scores with weights
            final_score = (exact_score * 0.5) + (fuzzy_score * 0.3) + (category_score * 0.2)

            # Calculate confidence
            confidence = self._calculate_skills_confidence(resume_skills, job_skills, final_score)

            processing_time = (datetime.now() - start_time).total_seconds() * 1000

            return SimilarityResult(
                score=final_score,
                method="skills",
                confidence=confidence,
                details={
                    "resume_skills_count": len(resume_skills),
                    "job_skills_count": len(job_skills),
                    "exact_matches": self._get_exact_matches(resume_skills_norm, job_skills_norm),
                    "fuzzy_matches": self._get_fuzzy_matches(resume_skills_norm, job_skills_norm),
                    "exact_score": exact_score,
                    "fuzzy_score": fuzzy_score,
                    "category_score": category_score
                },
                processing_time_ms=processing_time
            )

        except Exception as e:
            logger.error(f"Skills similarity calculation failed: {str(e)}")
            return SimilarityResult(
                score=0.0,
                method="skills",
                confidence=0.0,
                details={"error": str(e)},
                processing_time_ms=0.0
            )

    def _normalize_skill(self, skill: str) -> str:
        """Normalize skill name for comparison"""
        return re.sub(r'[^\w]', '', skill.lower().strip())

    def _calculate_exact_match_similarity(self, skills1: List[str], skills2: List[str]) -> float:
        """Calculate exact match Jaccard similarity"""
        set1, set2 = set(skills1), set(skills2)

        if not set1 and not set2:
            return 1.0
        if not set1 or not set2:
            return 0.0

        intersection = len(set1 & set2)
        union = len(set1 | set2)

        return intersection / union if union > 0 else 0.0

    def _calculate_fuzzy_match_similarity(self, skills1: List[str], skills2: List[str]) -> float:
        """Calculate fuzzy string matching similarity"""
        if not skills1 or not skills2:
            return 0.0

        total_matches = 0
        total_comparisons = 0

        for skill1 in skills1:
            best_match = 0
            for skill2 in skills2:
                similarity = self._string_similarity(skill1, skill2)
                best_match = max(best_match, similarity)

            if best_match > 0.7:  # Threshold for fuzzy match
                total_matches += best_match
            total_comparisons += 1

        return total_matches / total_comparisons if total_comparisons > 0 else 0.0

    def _string_similarity(self, str1: str, str2: str) -> float:
        """Calculate string similarity using Levenshtein-like approach"""
        if str1 == str2:
            return 1.0

        # Calculate simple character-based similarity
        len1, len2 = len(str1), len(str2)
        if len1 == 0 or len2 == 0:
            return 0.0

        # Count common characters
        common_chars = 0
        for char in set(str1):
            if char in str2:
                common_chars += min(str1.count(char), str2.count(char))

        max_len = max(len1, len2)
        return common_chars / max_len

    def _calculate_category_similarity(self, skills1: List[str], skills2: List[str]) -> float:
        """Calculate similarity based on skill categories"""
        # Define skill categories
        categories = {
            'programming': ['python', 'java', 'javascript', 'c++', 'csharp', 'php', 'ruby', 'go', 'rust', 'swift', 'kotlin'],
            'web': ['html', 'css', 'react', 'angular', 'vue', 'nodejs', 'express', 'django', 'flask', 'rails'],
            'database': ['sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch', 'oracle', 'sqlite'],
            'cloud': ['aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'ansible'],
            'data': ['pandas', 'numpy', 'scikit-learn', 'tensorflow', 'pytorch', 'spark', 'hadoop', 'tableau'],
            'mobile': ['android', 'ios', 'react-native', 'flutter', 'xamarin']
        }

        # Categorize skills
        cats1 = self._categorize_skills(skills1, categories)
        cats2 = self._categorize_skills(skills2, categories)

        # Calculate category overlap
        if not cats1 and not cats2:
            return 1.0
        if not cats1 or not cats2:
            return 0.0

        common_categories = set(cats1.keys()) & set(cats2.keys())
        total_categories = set(cats1.keys()) | set(cats2.keys())

        if not total_categories:
            return 0.0

        category_score = len(common_categories) / len(total_categories)

        # Weight by category depth (more skills in common categories = higher score)
        depth_score = 0
        for category in common_categories:
            min_count = min(cats1[category], cats2[category])
            max_count = max(cats1[category], cats2[category])
            depth_score += min_count / max_count if max_count > 0 else 0

        depth_score = depth_score / len(common_categories) if common_categories else 0

        return (category_score * 0.6) + (depth_score * 0.4)

    def _categorize_skills(self, skills: List[str], categories: Dict[str, List[str]]) -> Dict[str, int]:
        """Categorize skills into predefined categories"""
        skill_categories = {}

        for skill in skills:
            for category, category_skills in categories.items():
                for category_skill in category_skills:
                    if category_skill in skill or skill in category_skill:
                        skill_categories[category] = skill_categories.get(category, 0) + 1
                        break

        return skill_categories

    def _get_exact_matches(self, skills1: List[str], skills2: List[str]) -> List[str]:
        """Get list of exact skill matches"""
        return list(set(skills1) & set(skills2))

    def _get_fuzzy_matches(self, skills1: List[str], skills2: List[str]) -> List[Tuple[str, str, float]]:
        """Get list of fuzzy skill matches"""
        matches = []
        for skill1 in skills1:
            for skill2 in skills2:
                similarity = self._string_similarity(skill1, skill2)
                if similarity > 0.7 and skill1 != skill2:
                    matches.append((skill1, skill2, similarity))

        # Sort by similarity and return top matches
        matches.sort(key=lambda x: x[2], reverse=True)
        return matches[:5]

    def _calculate_skills_confidence(self, skills1: List[str], skills2: List[str], score: float) -> float:
        """Calculate confidence in skills similarity"""
        min_skills = 3  # Minimum skills for high confidence

        skill_factor = min(1.0, min(len(skills1), len(skills2)) / min_skills)
        score_factor = score

        confidence = (skill_factor * 0.8) + (score_factor * 0.2)
        return min(1.0, confidence)

class ExperienceSimilarityCalculator:
    """Experience-based similarity using Gaussian similarity"""

    def __init__(self):
        self.config = get_enhanced_config_manager().get_similarity_config()
        self.method_config = self.config.get('methods', {}).get('experience', {})

    async def calculate_similarity(self, resume_experience: Dict[str, Any], job_experience: Dict[str, Any]) -> SimilarityResult:
        """Calculate experience-based similarity"""
        start_time = datetime.now()

        try:
            # Extract years of experience
            resume_years = self._extract_years_experience(resume_experience)
            job_years_min = self._extract_min_years_required(job_experience)
            job_years_preferred = self._extract_preferred_years(job_experience)

            # Calculate experience level match
            level_score = self._calculate_experience_level_match(resume_years, job_years_min, job_years_preferred)

            # Calculate role progression match
            progression_score = self._calculate_role_progression_match(resume_experience, job_experience)

            # Calculate industry experience match
            industry_score = self._calculate_industry_match(resume_experience, job_experience)

            # Combine scores
            final_score = (level_score * 0.5) + (progression_score * 0.3) + (industry_score * 0.2)

            # Calculate confidence
            confidence = self._calculate_experience_confidence(resume_experience, job_experience, final_score)

            processing_time = (datetime.now() - start_time).total_seconds() * 1000

            return SimilarityResult(
                score=final_score,
                method="experience",
                confidence=confidence,
                details={
                    "resume_years": resume_years,
                    "job_years_min": job_years_min,
                    "job_years_preferred": job_years_preferred,
                    "level_score": level_score,
                    "progression_score": progression_score,
                    "industry_score": industry_score,
                    "experience_match": "under" if resume_years < job_years_min else "meets" if resume_years <= job_years_preferred else "exceeds"
                },
                processing_time_ms=processing_time
            )

        except Exception as e:
            logger.error(f"Experience similarity calculation failed: {str(e)}")
            return SimilarityResult(
                score=0.0,
                method="experience",
                confidence=0.0,
                details={"error": str(e)},
                processing_time_ms=0.0
            )

    def _extract_years_experience(self, experience_data: Dict[str, Any]) -> int:
        """Extract years of experience from resume data"""
        if isinstance(experience_data, dict):
            return experience_data.get('years_experience', 0)
        elif isinstance(experience_data, (int, float)):
            return int(experience_data)
        else:
            return 0

    def _extract_min_years_required(self, job_data: Dict[str, Any]) -> int:
        """Extract minimum years required from job data"""
        if isinstance(job_data, dict):
            return job_data.get('min_years_experience', job_data.get('years_experience', 0))
        elif isinstance(job_data, (int, float)):
            return int(job_data)
        else:
            return 0

    def _extract_preferred_years(self, job_data: Dict[str, Any]) -> int:
        """Extract preferred years from job data"""
        if isinstance(job_data, dict):
            min_years = job_data.get('min_years_experience', job_data.get('years_experience', 0))
            preferred = job_data.get('preferred_years_experience', min_years + 2)
            return max(min_years, preferred)
        else:
            min_years = self._extract_min_years_required(job_data)
            return min_years + 2

    def _calculate_experience_level_match(self, resume_years: int, job_min: int, job_preferred: int) -> float:
        """Calculate experience level match using Gaussian similarity"""
        if job_min == 0:
            return 1.0  # No experience requirement

        # Gaussian similarity centered on preferred years
        center = job_preferred if job_preferred > job_min else job_min
        sigma = max(1, (job_preferred - job_min) / 2)  # Standard deviation

        # Calculate Gaussian similarity
        if sigma == 0:
            return 1.0 if resume_years == center else 0.5

        exponent = -((resume_years - center) ** 2) / (2 * sigma ** 2)
        gaussian_score = math.exp(exponent)

        # Apply penalty for being under minimum
        if resume_years < job_min:
            penalty = (job_min - resume_years) / job_min
            gaussian_score *= (1 - penalty * 0.5)  # 50% penalty for each year under

        return max(0.0, min(1.0, gaussian_score))

    def _calculate_role_progression_match(self, resume_exp: Dict[str, Any], job_exp: Dict[str, Any]) -> float:
        """Calculate role progression match"""
        # Simple role level matching
        resume_roles = resume_exp.get('job_titles', []) if isinstance(resume_exp, dict) else []
        job_level = self._determine_job_level(job_exp)

        if not resume_roles:
            return 0.5  # Neutral score if no role information

        # Determine highest role level from resume
        resume_level = max([self._determine_role_level(role) for role in resume_roles], default=0)

        # Calculate level match
        level_diff = abs(resume_level - job_level)

        if level_diff == 0:
            return 1.0  # Perfect match
        elif level_diff == 1:
            return 0.8  # Close match
        elif level_diff == 2:
            return 0.6  # Reasonable match
        else:
            return 0.4  # Poor match

    def _determine_job_level(self, job_data: Dict[str, Any]) -> int:
        """Determine job level from job data"""
        if isinstance(job_data, dict):
            title = job_data.get('title', '').lower()
        else:
            title = str(job_data).lower()

        return self._determine_role_level(title)

    def _determine_role_level(self, title: str) -> int:
        """Determine role level from title (0=entry, 1=mid, 2=senior, 3=lead, 4=director)"""
        title = title.lower()

        if any(word in title for word in ['director', 'vp', 'vice president', 'head of']):
            return 4
        elif any(word in title for word in ['lead', 'principal', 'staff', 'architect']):
            return 3
        elif any(word in title for word in ['senior', 'sr']):
            return 2
        elif any(word in title for word in ['junior', 'jr', 'associate', 'entry']):
            return 0
        else:
            return 1  # Mid-level default

    def _calculate_industry_match(self, resume_exp: Dict[str, Any], job_exp: Dict[str, Any]) -> float:
        """Calculate industry experience match"""
        # Simple industry matching - in production, use industry taxonomies
        resume_industries = self._extract_industries(resume_exp)
        job_industry = self._extract_job_industry(job_exp)

        if not resume_industries or not job_industry:
            return 0.7  # Neutral score if no industry information

        # Check for direct industry match
        if job_industry.lower() in [ind.lower() for ind in resume_industries]:
            return 1.0

        # Check for related industries (simplified)
        tech_industries = ['technology', 'software', 'it', 'computer', 'tech', 'startup']
        finance_industries = ['finance', 'banking', 'investment', 'fintech', 'insurance']
        healthcare_industries = ['healthcare', 'medical', 'pharma', 'biotech', 'health']

        job_ind_lower = job_industry.lower()
        resume_ind_lower = [ind.lower() for ind in resume_industries]

        for industry_group in [tech_industries, finance_industries, healthcare_industries]:
            if (any(ind in job_ind_lower for ind in industry_group) and
                any(any(ind in resume_ind for ind in industry_group) for resume_ind in resume_ind_lower)):
                return 0.8  # Related industry match

        return 0.5  # No clear industry match

    def _extract_industries(self, resume_exp: Dict[str, Any]) -> List[str]:
        """Extract industries from resume experience"""
        if isinstance(resume_exp, dict):
            return resume_exp.get('industries', [])
        return []

    def _extract_job_industry(self, job_exp: Dict[str, Any]) -> str:
        """Extract industry from job data"""
        if isinstance(job_exp, dict):
            return job_exp.get('industry', job_exp.get('company_industry', ''))
        return ''

    def _calculate_experience_confidence(self, resume_exp: Dict[str, Any], job_exp: Dict[str, Any], score: float) -> float:
        """Calculate confidence in experience similarity"""
        # Base confidence on data completeness
        resume_completeness = len([k for k, v in resume_exp.items() if v]) / 5 if isinstance(resume_exp, dict) else 0.2
        job_completeness = len([k for k, v in job_exp.items() if v]) / 3 if isinstance(job_exp, dict) else 0.2

        data_factor = (resume_completeness + job_completeness) / 2
        score_factor = score

        confidence = (data_factor * 0.6) + (score_factor * 0.4)
        return min(1.0, confidence)

class MultiModalSimilarityEngine:
    """Main engine that orchestrates all similarity calculations"""

    def __init__(self):
        self.config = get_enhanced_config_manager().get_similarity_config()
        self.cache = get_cache_service()

        # Initialize calculators
        self.semantic_calc = SemanticSimilarityCalculator()
        self.keyword_calc = KeywordSimilarityCalculator()
        self.skills_calc = SkillsSimilarityCalculator()
        self.experience_calc = ExperienceSimilarityCalculator()

    async def calculate_similarity(self, resume_data: Dict[str, Any], job_data: Dict[str, Any]) -> AggregatedSimilarityResult:
        """Calculate multi-modal similarity between resume and job"""
        if not is_feature_enabled('multi_modal_similarity'):
            raise ValueError("Multi-modal similarity feature is disabled")

        # Check cache first
        cache_key = f"multimodal:{hash(str(resume_data))}:{hash(str(job_data))}"
        cached_result = self.cache.get_json(cache_key)
        if cached_result:
            logger.info("Retrieved cached multi-modal similarity result")
            return AggregatedSimilarityResult(**cached_result)

        start_time = datetime.now()

        try:
            # Prepare data for each method
            resume_text = self._extract_text_content(resume_data)
            job_text = self._extract_text_content(job_data)
            resume_keywords = self._extract_keywords(resume_data)
            job_keywords = self._extract_keywords(job_data)
            resume_skills = resume_data.get('skills', [])
            job_skills = job_data.get('required_skills', job_data.get('skills', []))
            resume_experience = self._extract_experience_data(resume_data)
            job_experience = self._extract_experience_data(job_data)

            # Calculate similarities in parallel
            method_results = {}
            methods = self.config.get('methods', {})

            # Run enabled similarity methods
            tasks = []
            if methods.get('semantic', {}).get('enabled', True):
                tasks.append(('semantic', self.semantic_calc.calculate_similarity(resume_text, job_text)))

            if methods.get('keyword', {}).get('enabled', True):
                tasks.append(('keyword', self.keyword_calc.calculate_similarity(resume_keywords, job_keywords)))

            if methods.get('skills', {}).get('enabled', True):
                tasks.append(('skills', self.skills_calc.calculate_similarity(resume_skills, job_skills)))

            if methods.get('experience', {}).get('enabled', True):
                tasks.append(('experience', self.experience_calc.calculate_similarity(resume_experience, job_experience)))

            # Execute all calculations
            for method_name, task in tasks:
                try:
                    result = await task
                    method_results[method_name] = result
                    logger.debug(f"{method_name} similarity: {result.score:.3f} (confidence: {result.confidence:.3f})")
                except Exception as e:
                    logger.error(f"Failed to calculate {method_name} similarity: {str(e)}")
                    method_results[method_name] = SimilarityResult(
                        score=0.0, method=method_name, confidence=0.0,
                        details={"error": str(e)}, processing_time_ms=0.0
                    )

            # Aggregate results
            aggregated_result = self._aggregate_similarities(method_results)

            # Cache result
            cache_ttl = self.config.get('cache_ttl_hours', 24) * 3600
            if self.config.get('cache_similarities', True):
                self.cache.set_json(cache_key, aggregated_result.__dict__, cache_ttl)

            processing_time = (datetime.now() - start_time).total_seconds() * 1000
            logger.info(f"Multi-modal similarity calculated in {processing_time:.1f}ms: {aggregated_result.overall_score:.3f}")

            return aggregated_result

        except Exception as e:
            logger.error(f"Multi-modal similarity calculation failed: {str(e)}")
            raise

    def _extract_text_content(self, data: Dict[str, Any]) -> str:
        """Extract text content for semantic analysis"""
        text_parts = []

        # Add various text fields
        for field in ['summary', 'description', 'title', 'name']:
            if field in data and data[field]:
                text_parts.append(str(data[field]))

        # Add skills as text
        if 'skills' in data and data['skills']:
            text_parts.append(' '.join(data['skills']))

        # Add experience descriptions
        if 'experience' in data:
            exp = data['experience']
            if isinstance(exp, dict):
                for key in ['job_titles', 'descriptions']:
                    if key in exp:
                        if isinstance(exp[key], list):
                            text_parts.extend([str(item) for item in exp[key]])
                        else:
                            text_parts.append(str(exp[key]))

        return ' '.join(text_parts)

    def _extract_keywords(self, data: Dict[str, Any]) -> List[str]:
        """Extract keywords from data"""
        keywords = []

        # Extract from text content
        text_content = self._extract_text_content(data)
        if text_content:
            # Simple keyword extraction
            words = re.findall(r'\b[a-zA-Z]{3,}\b', text_content.lower())
            keywords.extend(words)

        # Add skills as keywords
        if 'skills' in data and data['skills']:
            keywords.extend([skill.lower() for skill in data['skills']])

        return list(set(keywords))  # Remove duplicates

    def _extract_experience_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract experience data for experience similarity"""
        experience_data = {}

        # Years of experience
        experience_data['years_experience'] = data.get('years_experience', 0)

        # Job titles
        if 'experience' in data and isinstance(data['experience'], dict):
            experience_data['job_titles'] = data['experience'].get('job_titles', [])
            experience_data['industries'] = data['experience'].get('industries', [])

        # For job data, extract requirements
        if 'min_years_experience' in data:
            experience_data['min_years_experience'] = data['min_years_experience']
        if 'preferred_years_experience' in data:
            experience_data['preferred_years_experience'] = data['preferred_years_experience']

        # Job title/level
        if 'title' in data:
            experience_data['title'] = data['title']

        # Industry
        if 'industry' in data:
            experience_data['industry'] = data['industry']

        return experience_data

    def _aggregate_similarities(self, method_results: Dict[str, SimilarityResult]) -> AggregatedSimilarityResult:
        """Aggregate similarity results from different methods"""
        methods_config = self.config.get('methods', {})
        aggregation_method = self.config.get('aggregation_method', 'weighted_average')

        if aggregation_method == 'weighted_average':
            return self._weighted_average_aggregation(method_results, methods_config)
        else:
            # Fallback to simple average
            return self._simple_average_aggregation(method_results)

    def _weighted_average_aggregation(self, method_results: Dict[str, SimilarityResult],
                                    methods_config: Dict[str, Any]) -> AggregatedSimilarityResult:
        """Aggregate using weighted average"""
        total_score = 0.0
        total_weight = 0.0
        total_confidence = 0.0
        explanations = []

        for method_name, result in method_results.items():
            method_config = methods_config.get(method_name, {})
            weight = method_config.get('weight', 0.25)  # Default equal weight

            # Weight by confidence
            confidence_weighted_score = result.score * result.confidence
            effective_weight = weight * result.confidence

            total_score += confidence_weighted_score * weight
            total_weight += effective_weight
            total_confidence += result.confidence

            # Generate explanation
            explanations.append(
                f"{method_name}: {result.score:.2f} (confidence: {result.confidence:.2f}, weight: {weight:.2f})"
            )

        # Calculate final aggregated score
        overall_score = total_score / total_weight if total_weight > 0 else 0.0
        overall_confidence = total_confidence / len(method_results) if method_results else 0.0

        # Generate explanation
        explanation = f"Weighted average of {len(method_results)} methods: " + "; ".join(explanations)

        return AggregatedSimilarityResult(
            overall_score=min(1.0, max(0.0, overall_score)),
            method_scores=method_results,
            confidence=min(1.0, max(0.0, overall_confidence)),
            explanation=explanation,
            processing_time_ms=sum(r.processing_time_ms for r in method_results.values()),
            metadata={
                "aggregation_method": "weighted_average",
                "methods_used": list(method_results.keys()),
                "total_weight": total_weight,
                "processing_time": sum(r.processing_time_ms for r in method_results.values())
            }
        )

    def _simple_average_aggregation(self, method_results: Dict[str, SimilarityResult]) -> AggregatedSimilarityResult:
        """Simple average aggregation as fallback"""
        if not method_results:
            return AggregatedSimilarityResult(
                overall_score=0.0,
                method_scores={},
                confidence=0.0,
                explanation="No similarity methods produced results",
                processing_time_ms=0.0,
                metadata={}
            )

        scores = [result.score for result in method_results.values()]
        confidences = [result.confidence for result in method_results.values()]

        overall_score = sum(scores) / len(scores)
        overall_confidence = sum(confidences) / len(confidences)

        explanation = f"Simple average of {len(method_results)} methods: " + \
                     "; ".join([f"{name}: {result.score:.2f}" for name, result in method_results.items()])

        return AggregatedSimilarityResult(
            overall_score=overall_score,
            method_scores=method_results,
            confidence=overall_confidence,
            explanation=explanation,
            processing_time_ms=sum(r.processing_time_ms for r in method_results.values()),
            metadata={
                "aggregation_method": "simple_average",
                "methods_used": list(method_results.keys())
            }
        )

    def get_engine_stats(self) -> Dict[str, Any]:
        """Get statistics about the similarity engine"""
        return {
            "feature_enabled": is_feature_enabled('multi_modal_similarity'),
            "config": self.config,
            "available_methods": {
                "semantic": bool(self.semantic_calc),
                "keyword": bool(self.keyword_calc),
                "skills": bool(self.skills_calc),
                "experience": bool(self.experience_calc)
            },
            "enabled_methods": {
                method: config.get('enabled', True)
                for method, config in self.config.get('methods', {}).items()
            }
        }

# Global similarity engine instance
_similarity_engine: Optional[MultiModalSimilarityEngine] = None

def get_similarity_engine() -> MultiModalSimilarityEngine:
    """Get global similarity engine instance"""
    global _similarity_engine
    if _similarity_engine is None:
        _similarity_engine = MultiModalSimilarityEngine()
    return _similarity_engine

async def calculate_multimodal_similarity(resume_data: Dict[str, Any], job_data: Dict[str, Any]) -> AggregatedSimilarityResult:
    """Convenience function to calculate multi-modal similarity"""
    engine = get_similarity_engine()
    return await engine.calculate_similarity(resume_data, job_data)