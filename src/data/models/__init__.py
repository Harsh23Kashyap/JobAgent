"""
Basic Data Models for Resume Matcher

This module provides simple Pydantic models for resumes and jobs.
These are basic implementations that can be enhanced as needed.
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, date
from enum import Enum

# Basic enums
class RemoteWorkPreference(str, Enum):
    REQUIRED = "required"
    PREFERRED = "preferred"
    NO_PREFERENCE = "no_preference"
    NOT_PREFERRED = "not_preferred"

class RemoteWorkPolicy(str, Enum):
    FULLY_REMOTE = "fully_remote"
    HYBRID = "hybrid"
    ON_SITE = "on_site"
    FLEXIBLE = "flexible"

class ExperienceLevel(str, Enum):
    ENTRY = "entry"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    EXECUTIVE = "executive"

class EmploymentType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERN = "intern"
    FREELANCE = "freelance"

# Resume Model
class ResumeModel(BaseModel):
    """Basic Resume model"""
    resume_id: str = Field(..., description="Unique identifier for the resume")

    # Personal Information
    full_name: str = Field(..., description="Full name of the candidate")
    email: str = Field(..., description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    location: Optional[str] = Field(None, description="Current location")

    # Professional Information
    title: Optional[str] = Field(None, description="Professional title")
    summary: Optional[str] = Field(None, description="Professional summary")

    # Experience
    total_years_experience: Optional[int] = Field(None, ge=0, le=50, description="Total years of experience")
    experience_level: Optional[ExperienceLevel] = Field(None, description="Experience level")

    # Skills and Qualifications
    skills: List[str] = Field(default_factory=list, description="List of skills")
    certifications: List[str] = Field(default_factory=list, description="List of certifications")
    education: Optional[str] = Field(None, description="Education background")

    # Work Preferences
    remote_work_preference: Optional[RemoteWorkPreference] = Field(None, description="Remote work preference")
    employment_type_preference: List[EmploymentType] = Field(default_factory=list, description="Preferred employment types")

    # Salary
    salary_expectation_min: Optional[int] = Field(None, ge=0, description="Minimum salary expectation")
    salary_expectation_max: Optional[int] = Field(None, ge=0, description="Maximum salary expectation")

    # Metadata
    created_at: datetime = Field(default_factory=datetime.now, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.now, description="Last update timestamp")

    # Additional data for parsed resumes
    extracted_data: Optional[Dict[str, Any]] = Field(None, description="Raw extracted data from parsing")
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Parsing confidence score")

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    @validator('email')
    def validate_email(cls, v):
        if v:
            import re
            pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
            if not re.match(pattern, v):
                raise ValueError('Must be a valid email address')
        return v

    @validator('salary_expectation_max')
    def validate_salary_range(cls, v, values):
        salary_min = values.get('salary_expectation_min')
        if salary_min and v and salary_min >= v:
            raise ValueError('Maximum salary must be greater than minimum salary')
        return v

# Job Model
class JobModel(BaseModel):
    """Basic Job model"""
    job_id: str = Field(..., description="Unique identifier for the job")

    # Basic Information
    title: str = Field(..., description="Job title")
    company: str = Field(..., description="Company name")
    location: Optional[str] = Field(None, description="Job location")
    description: str = Field(..., description="Job description")

    # Job Details
    employment_type: EmploymentType = Field(default=EmploymentType.FULL_TIME, description="Employment type")
    experience_level: ExperienceLevel = Field(default=ExperienceLevel.MID, description="Required experience level")

    # Requirements
    required_skills: List[str] = Field(default_factory=list, description="Required skills")
    preferred_skills: List[str] = Field(default_factory=list, description="Preferred skills")
    min_years_experience: Optional[int] = Field(None, ge=0, le=50, description="Minimum years of experience required")
    education_requirements: Optional[str] = Field(None, description="Education requirements")

    # Work Arrangement
    remote_work_policy: Optional[RemoteWorkPolicy] = Field(None, description="Remote work policy")

    # Compensation
    salary_min: Optional[int] = Field(None, ge=0, description="Minimum salary")
    salary_max: Optional[int] = Field(None, ge=0, description="Maximum salary")
    currency: str = Field(default="USD", description="Salary currency")

    # Metadata
    posted_at: datetime = Field(default_factory=datetime.now, description="Job posting date")
    created_at: datetime = Field(default_factory=datetime.now, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.now, description="Last update timestamp")

    # Scraping metadata (for jobs scraped from URLs)
    scraped_from_url: Optional[str] = Field(None, description="URL the job was scraped from")
    last_scraped_at: Optional[str] = Field(None, description="Last scraping timestamp")

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    @validator('salary_max')
    def validate_salary_range(cls, v, values):
        salary_min = values.get('salary_min')
        if salary_min and v and salary_min >= v:
            raise ValueError('Maximum salary must be greater than minimum salary')
        return v

    @validator('min_years_experience')
    def validate_experience_consistency(cls, v, values):
        exp_level = values.get('experience_level')
        if v and exp_level:
            # Basic consistency check
            level_ranges = {
                ExperienceLevel.ENTRY: (0, 2),
                ExperienceLevel.MID: (2, 8),
                ExperienceLevel.SENIOR: (5, 15),
                ExperienceLevel.LEAD: (7, 20),
                ExperienceLevel.EXECUTIVE: (10, 50)
            }
            min_range, max_range = level_ranges.get(exp_level, (0, 50))
            if not (min_range <= v <= max_range):
                raise ValueError(f'Experience requirement {v} years inconsistent with level {exp_level}')
        return v

# Simple matching result model
class MatchResult(BaseModel):
    """Simple match result between a resume and job"""
    job_id: str
    resume_id: str
    similarity_score: float = Field(ge=0.0, le=1.0)
    match_factors: Dict[str, float] = Field(default_factory=dict)
    explanation: str = ""
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

# Export commonly used models
__all__ = [
    'ResumeModel',
    'JobModel',
    'MatchResult',
    'RemoteWorkPreference',
    'RemoteWorkPolicy',
    'ExperienceLevel',
    'EmploymentType'
]