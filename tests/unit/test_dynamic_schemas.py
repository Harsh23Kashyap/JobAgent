"""
Unit Tests for Dynamic Schema Generation

This module contains comprehensive unit tests for the dynamic schema generation
system, including model creation, validation, and field management.
"""

import pytest
from unittest.mock import patch, MagicMock
from pydantic import ValidationError
from typing import List, Optional

from src.data.models.schemas import (
    DynamicModelGenerator, ModelFactory, get_model_factory,
    create_resume, create_job, get_resume_fields, get_job_fields
)
from tests.conftest import AsyncTestCase


class TestDynamicModelGenerator(AsyncTestCase):
    """Test cases for DynamicModelGenerator class."""

    def test_initialization(self):
        """Test DynamicModelGenerator initialization."""
        generator = DynamicModelGenerator()

        assert generator.config_manager is not None
        assert hasattr(generator, '_convert_type')
        assert hasattr(generator, '_create_validators')

    def test_convert_type_basic_types(self):
        """Test basic type conversion."""
        generator = DynamicModelGenerator()

        # Test string type
        field_config = {"type": "string", "required": True}
        python_type = generator._convert_type(field_config)
        assert python_type == str

        # Test integer type
        field_config = {"type": "integer", "required": True}
        python_type = generator._convert_type(field_config)
        assert python_type == int

        # Test boolean type
        field_config = {"type": "boolean", "required": True}
        python_type = generator._convert_type(field_config)
        assert python_type == bool

    def test_convert_type_optional_fields(self):
        """Test optional field type conversion."""
        generator = DynamicModelGenerator()

        field_config = {"type": "string", "required": False}
        python_type = generator._convert_type(field_config)

        # Should be Optional[str]
        assert hasattr(python_type, '__origin__')
        assert python_type.__origin__ is Optional.__origin__

    def test_convert_type_array_fields(self):
        """Test array field type conversion."""
        generator = DynamicModelGenerator()

        # Basic array
        field_config = {"type": "array", "required": True}
        python_type = generator._convert_type(field_config)
        assert python_type == List[str]  # Default array type

        # Array with specific item type
        field_config = {
            "type": "array",
            "required": True,
            "items": {"type": "integer"}
        }
        python_type = generator._convert_type(field_config)
        assert python_type == List[int]

    def test_create_validators_length_validation(self):
        """Test length validators creation."""
        generator = DynamicModelGenerator()

        field_config = {
            "type": "string",
            "min_length": 2,
            "max_length": 50
        }

        validators = generator._create_validators("test_field", field_config)

        assert "test_field_min_length" in validators
        assert "test_field_max_length" in validators
        assert callable(validators["test_field_min_length"])
        assert callable(validators["test_field_max_length"])

    def test_create_validators_value_validation(self):
        """Test value validators creation."""
        generator = DynamicModelGenerator()

        field_config = {
            "type": "integer",
            "min_value": 0,
            "max_value": 100
        }

        validators = generator._create_validators("test_field", field_config)

        assert "test_field_min_value" in validators
        assert "test_field_max_value" in validators

    def test_create_validators_email_validation(self):
        """Test email validator creation."""
        generator = DynamicModelGenerator()

        field_config = {"type": "email"}
        validators = generator._create_validators("test_field", field_config)

        assert "test_field_email" in validators
        assert callable(validators["test_field_email"])

    @patch('src.data.models.schemas.get_config_manager')
    def test_generate_resume_model_success(self, mock_get_config_manager):
        """Test successful resume model generation."""
        # Mock config manager
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "basic_info": {
                    "resume_id": {
                        "type": "string",
                        "required": True,
                        "description": "Resume ID"
                    },
                    "name": {
                        "type": "string",
                        "required": True,
                        "min_length": 2,
                        "description": "Full name"
                    }
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        generator = DynamicModelGenerator()
        ResumeModel = generator.generate_resume_model()

        # Test model creation
        assert ResumeModel.__name__ == "Resume"
        assert hasattr(ResumeModel, '__fields__')
        assert 'resume_id' in ResumeModel.__fields__
        assert 'name' in ResumeModel.__fields__

    @patch('src.data.models.schemas.get_config_manager')
    def test_generate_job_model_success(self, mock_get_config_manager):
        """Test successful job model generation."""
        # Mock config manager
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "basic_info": {
                    "job_id": {
                        "type": "string",
                        "required": True,
                        "description": "Job ID"
                    },
                    "title": {
                        "type": "string",
                        "required": True,
                        "min_length": 5,
                        "description": "Job title"
                    }
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        generator = DynamicModelGenerator()
        JobModel = generator.generate_job_model()

        # Test model creation
        assert JobModel.__name__ == "Job"
        assert hasattr(JobModel, '__fields__')
        assert 'job_id' in JobModel.__fields__
        assert 'title' in JobModel.__fields__

    @patch('src.data.models.schemas.get_config_manager')
    def test_salary_range_validator(self, mock_get_config_manager):
        """Test salary range validation in generated models."""
        # Mock config for resume with salary fields
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "salary": {
                    "salary_expectation_min": {
                        "type": "integer",
                        "required": False,
                        "description": "Minimum salary expectation"
                    },
                    "salary_expectation_max": {
                        "type": "integer",
                        "required": False,
                        "description": "Maximum salary expectation"
                    }
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        generator = DynamicModelGenerator()
        ResumeModel = generator.generate_resume_model()

        # Test valid salary range
        valid_resume = ResumeModel(
            salary_expectation_min=50000,
            salary_expectation_max=70000
        )
        assert valid_resume.salary_expectation_min == 50000
        assert valid_resume.salary_expectation_max == 70000

        # Test invalid salary range (max < min)
        with pytest.raises(ValidationError):
            ResumeModel(
                salary_expectation_min=70000,
                salary_expectation_max=50000
            )


class TestModelFactory(AsyncTestCase):
    """Test cases for ModelFactory class."""

    def test_initialization(self):
        """Test ModelFactory initialization."""
        factory = ModelFactory()

        assert factory.generator is not None
        assert factory._resume_model is None
        assert factory._job_model is None

    @patch('src.data.models.schemas.get_config_manager')
    def test_get_resume_model_caching(self, mock_get_config_manager):
        """Test resume model caching in factory."""
        # Mock config manager
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "basic": {
                    "resume_id": {"type": "string", "required": True}
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        factory = ModelFactory()

        # First call should create model
        model1 = factory.get_resume_model()
        assert model1 is not None
        assert factory._resume_model is not None

        # Second call should return cached model
        model2 = factory.get_resume_model()
        assert model1 is model2

        # Refresh should create new model
        model3 = factory.get_resume_model(refresh=True)
        assert model3 is not model1

    @patch('src.data.models.schemas.get_config_manager')
    def test_get_job_model_caching(self, mock_get_config_manager):
        """Test job model caching in factory."""
        # Mock config manager
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "basic": {
                    "job_id": {"type": "string", "required": True}
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        factory = ModelFactory()

        # First call should create model
        model1 = factory.get_job_model()
        assert model1 is not None
        assert factory._job_model is not None

        # Second call should return cached model
        model2 = factory.get_job_model()
        assert model1 is model2

    @patch('src.data.models.schemas.get_config_manager')
    def test_create_resume(self, mock_get_config_manager):
        """Test resume instance creation."""
        # Mock config manager
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "basic": {
                    "resume_id": {"type": "string", "required": True},
                    "name": {"type": "string", "required": True}
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        factory = ModelFactory()
        resume = factory.create_resume(resume_id="test_001", name="John Doe")

        assert resume.resume_id == "test_001"
        assert resume.name == "John Doe"

    @patch('src.data.models.schemas.get_config_manager')
    def test_create_job(self, mock_get_config_manager):
        """Test job instance creation."""
        # Mock config manager
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "basic": {
                    "job_id": {"type": "string", "required": True},
                    "title": {"type": "string", "required": True}
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        factory = ModelFactory()
        job = factory.create_job(job_id="job_001", title="Software Engineer")

        assert job.job_id == "job_001"
        assert job.title == "Software Engineer"


class TestGlobalModelFactory:
    """Test cases for global model factory instance."""

    def test_get_model_factory_singleton(self):
        """Test that get_model_factory returns singleton instance."""
        factory1 = get_model_factory()
        factory2 = get_model_factory()

        assert factory1 is factory2
        assert isinstance(factory1, ModelFactory)

    @patch('src.data.models.schemas._model_factory', None)
    def test_get_model_factory_creates_new_instance(self):
        """Test that get_model_factory creates new instance when none exists."""
        factory = get_model_factory()

        assert isinstance(factory, ModelFactory)


class TestConvenienceFunctions:
    """Test cases for convenience functions."""

    @patch('src.data.models.schemas.get_model_factory')
    def test_create_resume_function(self, mock_get_factory):
        """Test create_resume convenience function."""
        # Mock factory
        mock_factory = MagicMock()
        mock_resume = MagicMock()
        mock_factory.create_resume.return_value = mock_resume
        mock_get_factory.return_value = mock_factory

        result = create_resume(resume_id="test_001", name="John Doe")

        assert result is mock_resume
        mock_factory.create_resume.assert_called_once_with(resume_id="test_001", name="John Doe")

    @patch('src.data.models.schemas.get_model_factory')
    def test_create_job_function(self, mock_get_factory):
        """Test create_job convenience function."""
        # Mock factory
        mock_factory = MagicMock()
        mock_job = MagicMock()
        mock_factory.create_job.return_value = mock_job
        mock_get_factory.return_value = mock_factory

        result = create_job(job_id="job_001", title="Engineer")

        assert result is mock_job
        mock_factory.create_job.assert_called_once_with(job_id="job_001", title="Engineer")

    @patch('src.data.models.schemas.get_config_manager')
    def test_get_resume_fields_function(self, mock_get_config_manager):
        """Test get_resume_fields convenience function."""
        # Mock config manager
        mock_config_manager = MagicMock()
        expected_fields = {"basic": {"name": {"type": "string"}}}
        mock_config_manager.get_config.return_value = {"fields": expected_fields}
        mock_get_config_manager.return_value = mock_config_manager

        result = get_resume_fields()

        assert result == expected_fields
        mock_config_manager.get_config.assert_called_once_with("resume_fields")

    @patch('src.data.models.schemas.get_config_manager')
    def test_get_job_fields_function(self, mock_get_config_manager):
        """Test get_job_fields convenience function."""
        # Mock config manager
        mock_config_manager = MagicMock()
        expected_fields = {"basic": {"title": {"type": "string"}}}
        mock_config_manager.get_config.return_value = {"fields": expected_fields}
        mock_get_config_manager.return_value = mock_config_manager

        result = get_job_fields()

        assert result == expected_fields
        mock_config_manager.get_config.assert_called_once_with("job_fields")


class TestModelValidation:
    """Test cases for dynamic model validation."""

    @patch('src.data.models.schemas.get_config_manager')
    def test_required_field_validation(self, mock_get_config_manager):
        """Test required field validation in generated models."""
        # Mock config with required field
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "basic": {
                    "name": {
                        "type": "string",
                        "required": True,
                        "description": "Full name"
                    }
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        generator = DynamicModelGenerator()
        Model = generator.generate_resume_model()

        # Test missing required field
        with pytest.raises(ValidationError) as exc_info:
            Model()

        # Should complain about missing 'name' field
        error_details = exc_info.value.errors()
        field_errors = [error['loc'] for error in error_details]
        assert ('name',) in field_errors

    @patch('src.data.models.schemas.get_config_manager')
    def test_string_length_validation(self, mock_get_config_manager):
        """Test string length validation in generated models."""
        # Mock config with length constraints
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "basic": {
                    "name": {
                        "type": "string",
                        "required": True,
                        "min_length": 2,
                        "max_length": 10,
                        "description": "Name with length constraints"
                    }
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        generator = DynamicModelGenerator()
        Model = generator.generate_resume_model()

        # Test valid length
        valid_instance = Model(name="John")
        assert valid_instance.name == "John"

        # Test too short
        with pytest.raises(ValidationError):
            Model(name="A")

        # Test too long
        with pytest.raises(ValidationError):
            Model(name="Very Long Name That Exceeds Limit")

    @patch('src.data.models.schemas.get_config_manager')
    def test_integer_value_validation(self, mock_get_config_manager):
        """Test integer value validation in generated models."""
        # Mock config with value constraints
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "basic": {
                    "age": {
                        "type": "integer",
                        "required": True,
                        "min_value": 0,
                        "max_value": 150,
                        "description": "Age with value constraints"
                    }
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        generator = DynamicModelGenerator()
        Model = generator.generate_resume_model()

        # Test valid value
        valid_instance = Model(age=25)
        assert valid_instance.age == 25

        # Test too low
        with pytest.raises(ValidationError):
            Model(age=-1)

        # Test too high
        with pytest.raises(ValidationError):
            Model(age=200)

    @patch('src.data.models.schemas.get_config_manager')
    def test_email_validation(self, mock_get_config_manager):
        """Test email validation in generated models."""
        # Mock config with email field
        mock_config_manager = MagicMock()
        mock_config_manager.get_config.return_value = {
            "fields": {
                "basic": {
                    "email": {
                        "type": "email",
                        "required": True,
                        "description": "Email address"
                    }
                }
            }
        }
        mock_get_config_manager.return_value = mock_config_manager

        generator = DynamicModelGenerator()
        Model = generator.generate_resume_model()

        # Test valid email
        valid_instance = Model(email="test@example.com")
        assert valid_instance.email == "test@example.com"

        # Test invalid email
        with pytest.raises(ValidationError):
            Model(email="invalid-email")


# Integration test with actual configuration
@pytest.mark.integration
class TestDynamicModelIntegration:
    """Integration tests with actual configuration files."""

    def test_resume_model_generation_with_real_config(self, test_config_manager):
        """Test resume model generation with real configuration."""
        # Create generator with real config manager
        generator = DynamicModelGenerator()
        generator.config_manager = test_config_manager

        # Generate model
        ResumeModel = generator.generate_resume_model()

        # Test model has expected fields from test config
        assert 'resume_id' in ResumeModel.__fields__
        assert 'name' in ResumeModel.__fields__
        assert 'email' in ResumeModel.__fields__
        assert 'skills' in ResumeModel.__fields__

        # Test instance creation
        resume = ResumeModel(
            resume_id="test_001",
            name="John Doe",
            email="john@example.com",
            skills=["Python", "JavaScript"]
        )

        assert resume.resume_id == "test_001"
        assert resume.name == "John Doe"
        assert resume.email == "john@example.com"
        assert resume.skills == ["Python", "JavaScript"]

    def test_job_model_generation_with_real_config(self, test_config_manager):
        """Test job model generation with real configuration."""
        # Create generator with real config manager
        generator = DynamicModelGenerator()
        generator.config_manager = test_config_manager

        # Generate model
        JobModel = generator.generate_job_model()

        # Test model has expected fields from test config
        assert 'job_id' in JobModel.__fields__
        assert 'title' in JobModel.__fields__
        assert 'company' in JobModel.__fields__
        assert 'required_skills' in JobModel.__fields__

        # Test instance creation
        job = JobModel(
            job_id="job_001",
            title="Software Engineer",
            company="TechCorp",
            required_skills=["Python", "React"],
            experience_required=3,
            salary_range_min=100000,
            salary_range_max=150000
        )

        assert job.job_id == "job_001"
        assert job.title == "Software Engineer"
        assert job.company == "TechCorp"
        assert job.required_skills == ["Python", "React"]