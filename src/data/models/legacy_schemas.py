from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, date
from enum import Enum

# Enums for controlled values
class RemoteWorkPreference(str, Enum):
    REQUIRED = "required"
    PREFERRED = "preferred"
    NO_PREFERENCE = "no_preference"

class RemoteWorkPolicy(str, Enum):
    FULLY_REMOTE = "fully_remote"
    HYBRID = "hybrid"
    ON_SITE = "on_site"

class SkillRequirement(str, Enum):
    REQUIRED = "required"
    NICE_TO_HAVE = "nice_to_have"
    PREFERRED = "preferred"

class MessageType(str, Enum):
    PROPOSAL = "proposal"
    COUNTER_PROPOSAL = "counter_proposal"
    ACCEPTANCE = "acceptance"
    REJECTION = "rejection"
    CLARIFICATION = "clarification"
    INTERVENTION = "intervention"

class NegotiationStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    AGREEMENT = "agreement"
    NO_AGREEMENT = "no_agreement"
    TIMEOUT = "timeout"
    TERMINATED = "terminated"

class AgentType(str, Enum):
    JOB_SEEKER = "job_seeker"
    EMPLOYER = "employer"
    MEDIATOR = "mediator"

class BiasType(str, Enum):
    SALARY = "salary"
    GENDER = "gender"
    EDUCATION = "education"
    EXPERIENCE = "experience"
    CULTURAL = "cultural"
    SYSTEMIC = "systemic"

# Base Resume Schema (Original)
class Resume(BaseModel):
    resume_id: str
    name: str
    email: str
    location: str
    years_experience: int
    skills: List[str]
    experience_text: str
    education: str

    def to_search_text(self) -> str:
        """Convert resume to searchable text for embedding generation"""
        return f"""
        {self.name} with {self.years_experience} years experience.
        Skills: {', '.join(self.skills)}.
        Location: {self.location}.
        Experience: {self.experience_text}
        Education: {self.education}
        """

# Enhanced Resume Schema with Agentic Features
class EnhancedResume(Resume):
    # Salary & Compensation Preferences
    salary_expectation_min: int = Field(ge=0, description="Minimum salary expectation")
    salary_expectation_max: int = Field(ge=0, description="Maximum salary expectation")

    # Work Preferences
    remote_work_preference: RemoteWorkPreference = RemoteWorkPreference.NO_PREFERENCE
    preferred_locations: List[str] = Field(default_factory=list)

    # Cultural & Professional Values
    cultural_values: List[str] = Field(
        default_factory=list,
        description="Values like innovation, work_life_balance, diversity, growth"
    )
    career_goals: str = ""

    # Negotiation Priorities (ordered by importance)
    negotiation_priorities: List[str] = Field(
        default=["salary", "benefits", "growth", "location"],
        description="Ordered list of negotiation priorities"
    )

    # Flexibility Indicators
    salary_flexibility_percent: float = Field(
        default=0.1,
        ge=0.0,
        le=0.5,
        description="Salary negotiation flexibility (0.1 = 10%)"
    )
    location_flexibility: bool = True
    start_date_flexibility_days: int = Field(default=14, ge=0)

    # Professional Development
    learning_interests: List[str] = Field(default_factory=list)
    certification_goals: List[str] = Field(default_factory=list)

    # Bias Detection Fields (Optional for fairness monitoring)
    demographic_info: Optional[Dict[str, str]] = None

    # Agent Personality (affects negotiation style)
    negotiation_style: str = Field(
        default="balanced",
        description="aggressive, conservative, balanced, collaborative"
    )

    @validator('salary_expectation_max')
    def validate_salary_range(cls, v, values):
        if 'salary_expectation_min' in values and v < values['salary_expectation_min']:
            raise ValueError('Maximum salary must be greater than minimum salary')
        return v

    def to_search_text(self) -> str:
        """Enhanced search text including preferences and goals"""
        base_text = super().to_search_text()
        return f"""
        {base_text}
        Career goals: {self.career_goals}
        Cultural values: {', '.join(self.cultural_values)}
        Learning interests: {', '.join(self.learning_interests)}
        Remote work preference: {self.remote_work_preference}
        """

# Base Job Schema (Original)
class Job(BaseModel):
    job_id: str
    title: str
    company: str
    location: str
    required_experience: int
    required_skills: List[str]
    description: str
    salary_range: str

    def to_search_text(self) -> str:
        """Convert job to searchable text for embedding generation"""
        return f"""
        {self.title} at {self.company}.
        Location: {self.location}.
        Required: {self.required_experience} years experience.
        Skills needed: {', '.join(self.required_skills)}.
        Description: {self.description}
        Salary: {self.salary_range}
        """

# Enhanced Job Schema with Agentic Features
class EnhancedJob(Job):
    # Compensation & Benefits
    salary_budget_min: int = Field(ge=0)
    salary_budget_max: int = Field(ge=0)
    benefits: List[str] = Field(
        default_factory=list,
        description="health, dental, 401k_match, stock_options, etc."
    )

    # Work Environment
    remote_work_policy: RemoteWorkPolicy = RemoteWorkPolicy.ON_SITE
    company_culture: List[str] = Field(
        default_factory=list,
        description="Culture attributes like innovative, collaborative, fast_paced"
    )
    team_size: Optional[int] = None

    # Growth & Development
    growth_opportunities: List[str] = Field(
        default_factory=list,
        description="promotion_path, mentorship, conference_budget, etc."
    )
    training_budget_annual: Optional[int] = None

    # Skill Requirements with Flexibility
    nice_to_have_skills: List[str] = Field(default_factory=list)
    skill_flexibility: Dict[str, SkillRequirement] = Field(
        default_factory=dict,
        description="Skill requirement levels: required, preferred, nice_to_have"
    )

    # Hiring Flexibility
    salary_flexibility_percent: float = Field(
        default=0.15,
        ge=0.0,
        le=0.3,
        description="Budget flexibility for exceptional candidates"
    )
    experience_flexibility_years: int = Field(
        default=1,
        description="Years of experience flexibility (±)"
    )

    # Timeline
    start_date_target: Optional[date] = None
    start_date_flexibility_days: int = Field(default=30, ge=0)

    # Agent Personality (affects hiring/negotiation style)
    hiring_urgency: str = Field(
        default="normal",
        description="low, normal, high, urgent"
    )
    negotiation_style: str = Field(
        default="standard",
        description="conservative, standard, flexible, aggressive"
    )

    @validator('salary_budget_max')
    def validate_salary_budget(cls, v, values):
        if 'salary_budget_min' in values and v < values['salary_budget_min']:
            raise ValueError('Maximum budget must be greater than minimum budget')
        return v

    def to_search_text(self) -> str:
        """Enhanced search text including culture and growth opportunities"""
        base_text = super().to_search_text()
        return f"""
        {base_text}
        Company culture: {', '.join(self.company_culture)}
        Growth opportunities: {', '.join(self.growth_opportunities)}
        Benefits: {', '.join(self.benefits)}
        Remote policy: {self.remote_work_policy}
        """

# Negotiation Message Schema
class NegotiationMessage(BaseModel):
    message_id: str = Field(description="Unique message identifier")
    negotiation_id: str = Field(description="Parent negotiation identifier")

    # Message Routing
    sender_id: str = Field(description="Agent ID sending the message")
    recipient_id: str = Field(description="Agent ID receiving the message")
    sender_type: AgentType
    recipient_type: AgentType

    # Message Content
    message_type: MessageType
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    round_number: int = Field(ge=1, le=3)

    # Message Payload
    content: Dict[str, Any] = Field(
        description="Message content varies by type and context"
    )

    # Metadata
    response_to_message_id: Optional[str] = None

    # Bias & Fairness Monitoring
    bias_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    fairness_score: Optional[float] = Field(None, ge=0.0, le=1.0)

    # Processing Status
    processed: bool = False
    processing_time_ms: Optional[int] = None

# Agent State Schema
class AgentState(BaseModel):
    agent_id: str
    agent_type: AgentType

    # Agent Configuration
    personality_config: Dict[str, Any] = Field(default_factory=dict)
    negotiation_strategy: str = "default"

    # Current Context
    active_negotiations: List[str] = Field(default_factory=list)
    memory: Dict[str, Any] = Field(default_factory=dict)

    # Performance Metrics
    total_negotiations: int = 0
    successful_negotiations: int = 0
    average_negotiation_time: Optional[float] = None

    # Status
    status: str = Field(default="active")  # active, busy, offline, error
    last_activity: datetime = Field(default_factory=datetime.utcnow)

    # Resource Usage
    current_load: float = Field(default=0.0, ge=0.0, le=1.0)
    max_concurrent_negotiations: int = Field(default=5)

# Negotiation Session Schema
class NegotiationSession(BaseModel):
    negotiation_id: str

    # Participants
    job_seeker_id: str
    employer_id: str
    mediator_id: str

    # Match Context
    resume: EnhancedResume
    job: EnhancedJob
    initial_match_score: float = Field(ge=0.0, le=1.0)

    # Negotiation Status
    status: NegotiationStatus = NegotiationStatus.PENDING
    current_round: int = Field(default=1, ge=1, le=3)

    # Timing
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    last_activity_at: datetime = Field(default_factory=datetime.utcnow)

    # Configuration
    max_rounds: int = Field(default=3, ge=1, le=5)
    round_timeout_minutes: int = Field(default=5)
    total_timeout_minutes: int = Field(default=20)

    # Message History
    messages: List[NegotiationMessage] = Field(default_factory=list)

    # Current State
    current_offers: Dict[str, Any] = Field(default_factory=dict)
    unresolved_issues: List[str] = Field(default_factory=list)

    # Monitoring
    bias_alerts: List[str] = Field(default_factory=list)
    fairness_interventions: List[str] = Field(default_factory=list)

# Final Negotiation Outcome Schema
class NegotiationOutcome(BaseModel):
    negotiation_id: str

    # Participants
    job_seeker_id: str
    employer_id: str
    mediator_id: str

    # Final Status
    final_status: NegotiationStatus
    completion_reason: str  # "mutual_agreement", "timeout", "rejection", "bias_intervention"

    # Final Terms (if agreement reached)
    agreed_terms: Optional[Dict[str, Any]] = None
    # Example agreed_terms:
    # {
    #   "salary": 125000,
    #   "benefits": ["health", "dental", "401k_match"],
    #   "remote_policy": "hybrid_3_days",
    #   "start_date": "2024-03-15",
    #   "growth_plan": "promotion_review_18_months",
    #   "training_budget": 3000
    # }

    # Process Metrics
    total_rounds: int
    total_messages: int
    duration_minutes: float

    # Quality Metrics
    participant_satisfaction: Optional[Dict[str, float]] = None
    fairness_final_score: float = Field(ge=0.0, le=1.0)
    bias_final_score: float = Field(ge=0.0, le=1.0)

    # Audit Information
    bias_alerts_count: int = 0
    mediator_interventions_count: int = 0
    message_history: List[NegotiationMessage] = Field(default_factory=list)

    # Performance Data
    agent_performance_scores: Dict[str, float] = Field(default_factory=dict)

    # Compliance
    regulatory_compliance_check: bool = True
    compliance_notes: List[str] = Field(default_factory=list)

# Bias Detection Result Schema
class BiasDetectionResult(BaseModel):
    detection_id: str
    message_id: str
    negotiation_id: str

    # Detection Details
    bias_score: float = Field(ge=0.0, le=1.0)
    bias_type: BiasType
    confidence: float = Field(ge=0.0, le=1.0)

    # Detection Results
    flagged_content: List[str] = Field(default_factory=list)
    explanation: str
    severity: str = Field(default="low")  # low, medium, high, critical

    # Action Taken
    intervention_triggered: bool = False
    intervention_type: Optional[str] = None

    # Context
    protected_attributes_involved: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# Fairness Metrics Schema
class FairnessMetrics(BaseModel):
    metrics_id: str
    calculation_date: datetime = Field(default_factory=datetime.utcnow)

    # Period Covered
    period_start: datetime
    period_end: datetime
    total_negotiations: int

    # Statistical Parity Metrics
    success_rate_by_gender: Dict[str, float] = Field(default_factory=dict)
    success_rate_by_ethnicity: Dict[str, float] = Field(default_factory=dict)
    success_rate_by_education: Dict[str, float] = Field(default_factory=dict)

    # Salary Fairness
    salary_distribution_by_group: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    pay_gap_analysis: Dict[str, float] = Field(default_factory=dict)

    # Process Fairness
    average_negotiation_rounds_by_group: Dict[str, float] = Field(default_factory=dict)
    response_time_fairness: Dict[str, float] = Field(default_factory=dict)

    # Overall Scores
    overall_fairness_score: float = Field(ge=0.0, le=1.0)
    regulatory_compliance_score: float = Field(ge=0.0, le=1.0)

    # Recommendations
    improvement_recommendations: List[str] = Field(default_factory=list)
    flagged_patterns: List[str] = Field(default_factory=list)

# System Configuration Schema
class SystemConfig(BaseModel):
    # AI Model Settings
    embedding_model: str = "all-MiniLM-L6-v2"
    similarity_threshold: float = Field(default=0.8, ge=0.0, le=1.0)

    # Negotiation Settings
    max_negotiation_rounds: int = Field(default=3, ge=1, le=5)
    round_timeout_minutes: int = Field(default=5)
    total_timeout_minutes: int = Field(default=20)

    # Bias Detection Settings
    bias_detection_enabled: bool = True
    bias_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    auto_intervention_threshold: float = Field(default=0.8, ge=0.0, le=1.0)

    # Fairness Monitoring
    fairness_monitoring_enabled: bool = True
    fairness_reporting_frequency_days: int = Field(default=7, ge=1)

    # Performance Settings
    max_concurrent_negotiations: int = Field(default=100, ge=1)
    agent_pool_size: int = Field(default=50, ge=1)

    # Communication Settings
    redis_url: str = "redis://localhost:6379"
    websocket_enabled: bool = True

    # Database Settings
    chroma_persist_dir: str = "./chroma_db"
    sqlite_db_path: str = "./matcher.db"