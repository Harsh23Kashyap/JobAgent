"""
Dynamic Data Models for Resume Matcher
Generated from JSON configuration files for maximum flexibility
"""

from pydantic import BaseModel, Field, validator, create_model
from typing import List, Optional, Dict, Any, Union, Type
from datetime import datetime, date
from enum import Enum
import json
from pathlib import Path

from src.data.config_manager import get_config_manager
from src.utils.logger import get_logger

logger = get_logger(__name__, "core")

# Base enums - these are still defined statically for core functionality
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

class DegreeLevel(str, Enum):
    HIGH_SCHOOL = "high_school"
    ASSOCIATE = "associate"
    BACHELOR = "bachelor"
    MASTER = "master"
    PHD = "phd"
    EQUIVALENT_EXPERIENCE = "equivalent_experience"
    OTHER = "other"

class CompanySize(str, Enum):
    STARTUP_1_10 = "startup_1_10"
    SMALL_11_50 = "small_11_50"
    MEDIUM_51_200 = "medium_51_200"
    LARGE_201_1000 = "large_201_1000"
    ENTERPRISE_1000_PLUS = "enterprise_1000_plus"

# Dynamic model generator
class DynamicModelGenerator:
    """Generates Pydantic models from JSON configuration"""

    def __init__(self):
        self.config_manager = get_config_manager()

    def _convert_type(self, field_config: Dict[str, Any]) -> Type:
        """Convert configuration type to Python type"""
        field_type = field_config.get('type', 'string')

        type_mapping = {
            'string': str,
            'integer': int,
            'float': float,
            'boolean': bool,
            'array': List[str],  # Default to List[str], can be overridden
            'object': Dict[str, Any],
            'text': str,
            'email': str,
            'date': date,
            'datetime': datetime
        }

        python_type = type_mapping.get(field_type, str)

        # Handle array types with specific item types
        if field_type == 'array' and 'items' in field_config:
            item_config = field_config['items']
            if isinstance(item_config, dict) and 'type' in item_config:
                item_type = self._convert_type(item_config)
                python_type = List[item_type]

        # Handle optional fields
        if not field_config.get('required', True):
            python_type = Optional[python_type]

        return python_type

    def _create_validators(self, field_name: str, field_config: Dict[str, Any]) -> Dict[str, Any]:
        """Create Pydantic validators from configuration"""
        validators = {}

        # Length validation
        if 'min_length' in field_config:
            def min_length_validator(cls, v):
                if len(str(v)) < field_config['min_length']:
                    raise ValueError(f'{field_name} must be at least {field_config["min_length"]} characters')
                return v
            validators[f'{field_name}_min_length'] = validator(field_name, allow_reuse=True)(min_length_validator)

        if 'max_length' in field_config:
            def max_length_validator(cls, v):
                if len(str(v)) > field_config['max_length']:
                    raise ValueError(f'{field_name} must be at most {field_config["max_length"]} characters')
                return v
            validators[f'{field_name}_max_length'] = validator(field_name, allow_reuse=True)(max_length_validator)

        # Value validation
        if 'min_value' in field_config:
            def min_value_validator(cls, v):
                if v < field_config['min_value']:
                    raise ValueError(f'{field_name} must be at least {field_config["min_value"]}')
                return v
            validators[f'{field_name}_min_value'] = validator(field_name, allow_reuse=True)(min_value_validator)

        if 'max_value' in field_config:
            def max_value_validator(cls, v):
                if v > field_config['max_value']:
                    raise ValueError(f'{field_name} must be at most {field_config["max_value"]}')
                return v
            validators[f'{field_name}_max_value'] = validator(field_name, allow_reuse=True)(max_value_validator)

        # Email validation
        if field_config.get('type') == 'email':
            def email_validator(cls, v):
                import re
                pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
                if not re.match(pattern, v):
                    raise ValueError(f'{field_name} must be a valid email address')
                return v
            validators[f'{field_name}_email'] = validator(field_name, allow_reuse=True)(email_validator)

        return validators

    def generate_resume_model(self) -> Type[BaseModel]:
        """Generate Resume model from configuration"""
        config = self.config_manager.get_config("resume_fields")
        fields_config = config.get('fields', {})

        model_fields = {}
        validators = {}

        # Process each category of fields
        for category_name, category_fields in fields_config.items():
            for field_name, field_config in category_fields.items():
                if not isinstance(field_config, dict):
                    continue

                # Convert type
                field_type = self._convert_type(field_config)

                # Create Field with validation
                field_args = {}
                if 'description' in field_config:
                    field_args['description'] = field_config['description']

                if field_config.get('required', True):
                    model_fields[field_name] = (field_type, Field(**field_args))
                else:
                    model_fields[field_name] = (field_type, Field(None, **field_args))

                # Add validators
                field_validators = self._create_validators(field_name, field_config)
                validators.update(field_validators)

        # Add custom validators
        def validate_salary_range(cls, v, values):
            """Ensure max salary > min salary"""
            salary_min = values.get('salary_expectation_min')
            salary_max = values.get('salary_expectation_max')

            if salary_min and salary_max and salary_min >= salary_max:
                raise ValueError('Maximum salary must be greater than minimum salary')
            return v

        validators['salary_range_validator'] = validator('salary_expectation_max', allow_reuse=True)(validate_salary_range)

        # Create the model
        DynamicResume = create_model(
            'Resume',
            **model_fields,
            __validators__=validators,
            __base__=BaseModel
        )

        return DynamicResume

    def generate_job_model(self) -> Type[BaseModel]:
        """Generate Job model from configuration"""
        config = self.config_manager.get_config("job_fields")
        fields_config = config.get('fields', {})

        model_fields = {}
        validators = {}

        # Process each category of fields
        for category_name, category_fields in fields_config.items():
            for field_name, field_config in category_fields.items():
                if not isinstance(field_config, dict):
                    continue

                # Convert type
                field_type = self._convert_type(field_config)

                # Create Field with validation
                field_args = {}
                if 'description' in field_config:
                    field_args['description'] = field_config['description']

                if field_config.get('required', True):
                    model_fields[field_name] = (field_type, Field(**field_args))
                else:
                    model_fields[field_name] = (field_type, Field(None, **field_args))

                # Add validators
                field_validators = self._create_validators(field_name, field_config)
                validators.update(field_validators)

        # Add custom validators
        def validate_salary_range(cls, v, values):
            """Ensure max salary > min salary"""
            salary_min = values.get('salary_range_min')
            salary_max = values.get('salary_range_max')

            if salary_min and salary_max and salary_min >= salary_max:
                raise ValueError('Maximum salary must be greater than minimum salary')
            return v

        validators['salary_range_validator'] = validator('salary_range_max', allow_reuse=True)(validate_salary_range)

        # Create the model
        DynamicJob = create_model(
            'Job',
            **model_fields,
            __validators__=validators,
            __base__=BaseModel
        )

        return DynamicJob

# Static models that don't need to be configurable

class Match(BaseModel):
    """Match between a resume and job"""
    resume_id: str
    job_id: str
    similarity_score: float = Field(ge=0.0, le=1.0, description="Similarity score between 0 and 1")
    explanation: str = Field(description="Explanation of the match")
    match_details: Optional[Dict[str, Any]] = Field(description="Detailed matching breakdown")
    timestamp: datetime = Field(default_factory=datetime.now)

class AgentMessage(BaseModel):
    """Message between agents"""
    sender_id: str
    recipient_id: str
    content: str
    message_type: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Optional[Dict[str, Any]] = None

class NegotiationMessage(BaseModel):
    """Negotiation message with full context"""
    negotiation_id: str
    sender_id: str
    recipient_id: str
    message_type: MessageType
    content: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    round_number: int = Field(ge=1, le=10)
    bias_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    fairness_score: Optional[float] = Field(None, ge=0.0, le=1.0)

class BiasDetectionResult(BaseModel):
    """Result of bias detection analysis"""
    bias_type: BiasType
    bias_score: float = Field(ge=0.0, le=1.0, description="Bias score from 0 (no bias) to 1 (high bias)")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in the bias detection")
    explanation: str
    recommendations: List[str] = Field(default_factory=list)
    detected_at: datetime = Field(default_factory=datetime.now)
    context: Optional[Dict[str, Any]] = None

class NegotiationOutcome(BaseModel):
    """Final outcome of a negotiation"""
    negotiation_id: str
    job_seeker_id: str
    employer_id: str
    final_status: NegotiationStatus
    agreed_salary: Optional[int] = None
    agreed_benefits: Optional[List[str]] = None
    agreed_start_date: Optional[date] = None
    agreed_remote_policy: Optional[str] = None
    total_rounds: int = Field(ge=1)
    duration_minutes: int = Field(ge=0)
    bias_alerts: List[str] = Field(default_factory=list)
    fairness_final_score: float = Field(ge=0.0, le=1.0)
    message_history: List[NegotiationMessage] = Field(default_factory=list)
    mediator_interventions: List[str] = Field(default_factory=list)
    completed_at: datetime = Field(default_factory=datetime.now)

# Model factory to generate dynamic models
class ModelFactory:
    """Factory for creating dynamic models"""

    def __init__(self):
        self.generator = DynamicModelGenerator()
        self._resume_model = None
        self._job_model = None

    def get_resume_model(self, refresh: bool = False) -> Type[BaseModel]:
        """Get Resume model (cached unless refresh=True)"""
        if self._resume_model is None or refresh:
            self._resume_model = self.generator.generate_resume_model()
            logger.info("Resume model generated from configuration")
        return self._resume_model

    def get_job_model(self, refresh: bool = False) -> Type[BaseModel]:
        """Get Job model (cached unless refresh=True)"""
        if self._job_model is None or refresh:
            self._job_model = self.generator.generate_job_model()
            logger.info("Job model generated from configuration")
        return self._job_model

    def create_resume(self, **kwargs) -> BaseModel:
        """Create a Resume instance"""
        ResumeModel = self.get_resume_model()
        return ResumeModel(**kwargs)

    def create_job(self, **kwargs) -> BaseModel:
        """Create a Job instance"""
        JobModel = self.get_job_model()
        return JobModel(**kwargs)

# Global model factory
_model_factory = None

def get_model_factory() -> ModelFactory:
    """Get the global model factory instance"""
    global _model_factory
    if _model_factory is None:
        _model_factory = ModelFactory()
    return _model_factory

# Convenience functions
def create_resume(**kwargs) -> BaseModel:
    """Create a Resume instance with current configuration"""
    return get_model_factory().create_resume(**kwargs)

def create_job(**kwargs) -> BaseModel:
    """Create a Job instance with current configuration"""
    return get_model_factory().create_job(**kwargs)

def get_resume_fields() -> Dict[str, Any]:
    """Get all resume field configurations"""
    config_manager = get_config_manager()
    return config_manager.get_config("resume_fields").get("fields", {})

def get_job_fields() -> Dict[str, Any]:
    """Get all job field configurations"""
    config_manager = get_config_manager()
    return config_manager.get_config("job_fields").get("fields", {})

if __name__ == "__main__":
    # Demo of dynamic model generation
    factory = ModelFactory()

    # Generate models
    ResumeModel = factory.get_resume_model()
    JobModel = factory.get_job_model()

    print("Resume fields:", list(ResumeModel.__fields__.keys())[:10])
    print("Job fields:", list(JobModel.__fields__.keys())[:10])

    # Test model creation
    try:
        resume = factory.create_resume(
            resume_id="test_001",
            name="John Doe",
            email="john@example.com",
            location="San Francisco, CA",
            years_experience=5,
            skills=["Python", "JavaScript"],
            experience_text="Senior developer with full-stack experience",
            education="BS Computer Science",
            salary_expectation_min=120000,
            salary_expectation_max=160000
        )
        print("Resume created successfully:", resume.name)
    except Exception as e:
        print("Resume creation error:", e)