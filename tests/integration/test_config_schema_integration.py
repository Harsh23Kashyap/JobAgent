"""
Integration Tests for Configuration and Schema System

This module contains integration tests that verify the interaction between
the configuration manager and dynamic schema generation system.
"""

import pytest
import json
import tempfile
from pathlib import Path
from typing import Dict, Any

from src.data.config_manager import ConfigurationManager, get_config_manager
from src.data.models.schemas import ModelFactory, DynamicModelGenerator, get_model_factory
from tests.conftest import AsyncTestCase


@pytest.mark.integration
class TestConfigurationSchemaIntegration:
    """Integration tests for configuration and schema system."""

    @pytest.fixture
    def temp_config_dir(self, temp_dir):
        """Create temporary configuration directory with test files."""
        config_dir = temp_dir / "config"
        config_dir.mkdir(exist_ok=True)

        # Create test configuration files
        resume_config = {
            "fields": {
                "basic_info": {
                    "resume_id": {"type": "string", "required": True, "weight": 0},
                    "name": {"type": "string", "required": True, "weight": 5, "min_length": 2},
                    "email": {"type": "email", "required": True, "weight": 3}
                },
                "skills": {
                    "skills": {"type": "array", "required": True, "weight": 30},
                    "years_experience": {"type": "integer", "required": True, "weight": 20, "min_value": 0}
                }
            },
            "validation_rules": {},
            "scoring_weights": {"total_weight": 100},
            "metadata": {"version": "1.0"}
        }

        job_config = {
            "fields": {
                "basic_info": {
                    "job_id": {"type": "string", "required": True, "weight": 0},
                    "title": {"type": "string", "required": True, "weight": 10, "min_length": 3},
                    "company": {"type": "string", "required": True, "weight": 8}
                },
                "requirements": {
                    "required_skills": {"type": "array", "required": True, "weight": 35},
                    "experience_required": {"type": "integer", "required": True, "weight": 25, "min_value": 0}
                }
            },
            "validation_rules": {},
            "scoring_weights": {"total_weight": 100},
            "metadata": {"version": "1.0"}
        }

        # Write configuration files
        (config_dir / "resume_fields.json").write_text(json.dumps(resume_config, indent=2))
        (config_dir / "job_fields.json").write_text(json.dumps(job_config, indent=2))

        return config_dir

    def test_configuration_loading_and_model_generation(self, temp_config_dir):
        """Test that configuration loading works with model generation."""
        # Create configuration manager
        config_mgr = ConfigurationManager(str(temp_config_dir))

        # Load configuration
        resume_config = config_mgr.get_config("resume_fields")
        assert "fields" in resume_config
        assert "basic_info" in resume_config["fields"]

        # Create model generator with this config manager
        generator = DynamicModelGenerator()
        generator.config_manager = config_mgr

        # Generate resume model
        ResumeModel = generator.generate_resume_model()

        # Verify model has expected fields
        assert hasattr(ResumeModel, '__fields__')
        assert 'resume_id' in ResumeModel.__fields__
        assert 'name' in ResumeModel.__fields__
        assert 'email' in ResumeModel.__fields__
        assert 'skills' in ResumeModel.__fields__
        assert 'years_experience' in ResumeModel.__fields__

    def test_configuration_updates_reflect_in_models(self, temp_config_dir):
        """Test that configuration updates are reflected in generated models."""
        config_mgr = ConfigurationManager(str(temp_config_dir))
        generator = DynamicModelGenerator()
        generator.config_manager = config_mgr

        # Generate initial model
        ResumeModel1 = generator.generate_resume_model()
        initial_fields = set(ResumeModel1.__fields__.keys())

        # Update configuration to add new field
        resume_config = config_mgr.get_config("resume_fields")
        resume_config["fields"]["basic_info"]["phone"] = {
            "type": "string", "required": False, "weight": 2
        }

        config_mgr.save_config("resume_fields", resume_config)

        # Generate new model (should include new field)
        ResumeModel2 = generator.generate_resume_model()
        updated_fields = set(ResumeModel2.__fields__.keys())

        # Verify new field is included
        assert "phone" in updated_fields
        assert "phone" not in initial_fields

    def test_field_weight_updates_integration(self, temp_config_dir):
        """Test field weight updates through configuration manager."""
        config_mgr = ConfigurationManager(str(temp_config_dir))

        # Get initial weight
        initial_weight = config_mgr.get_field_config("resume_fields", "fields.basic_info.name.weight")
        assert initial_weight == 5

        # Update weight
        success = config_mgr.update_field_weight("resume_fields", "fields.basic_info.name", 15.0)
        assert success is True

        # Verify update
        updated_weight = config_mgr.get_field_config("resume_fields", "fields.basic_info.name.weight")
        assert updated_weight == 15.0

        # Verify configuration was saved
        reloaded_config = config_mgr.get_config("resume_fields")
        saved_weight = reloaded_config["fields"]["basic_info"]["name"]["weight"]
        assert saved_weight == 15.0

    def test_model_factory_integration(self, temp_config_dir):
        """Test ModelFactory integration with configuration system."""
        config_mgr = ConfigurationManager(str(temp_config_dir))
        factory = ModelFactory()
        factory.config_manager = config_mgr

        # Create resume instance
        resume = factory.create_resume(
            resume_id="test_001",
            name="John Doe",
            email="john@example.com",
            skills=["Python", "JavaScript"],
            years_experience=5
        )

        # Verify instance creation
        assert resume.resume_id == "test_001"
        assert resume.name == "John Doe"
        assert resume.skills == ["Python", "JavaScript"]

        # Create job instance
        job = factory.create_job(
            job_id="job_001",
            title="Software Engineer",
            company="TechCorp",
            required_skills=["Python", "React"],
            experience_required=3
        )

        # Verify job creation
        assert job.job_id == "job_001"
        assert job.title == "Software Engineer"

    def test_validation_rules_integration(self, temp_config_dir):
        """Test that validation rules from configuration are applied."""
        config_mgr = ConfigurationManager(str(temp_config_dir))
        generator = DynamicModelGenerator()
        generator.config_manager = config_mgr

        # Generate model
        ResumeModel = generator.generate_resume_model()

        # Test valid instance
        valid_resume = ResumeModel(
            resume_id="test_001",
            name="John Doe",
            email="john@example.com",
            skills=["Python"],
            years_experience=5
        )
        assert valid_resume.name == "John Doe"

        # Test validation failure (name too short based on min_length: 2)
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            ResumeModel(
                resume_id="test_001",
                name="J",  # Too short
                email="john@example.com",
                skills=["Python"],
                years_experience=5
            )

        # Test validation failure (negative experience)
        with pytest.raises(ValidationError):
            ResumeModel(
                resume_id="test_001",
                name="John Doe",
                email="john@example.com",
                skills=["Python"],
                years_experience=-1  # Negative value
            )

    def test_concurrent_configuration_access(self, temp_config_dir):
        """Test concurrent access to configuration and model generation."""
        import threading
        import time

        config_mgr = ConfigurationManager(str(temp_config_dir))
        results = []
        errors = []

        def create_and_use_model(thread_id):
            try:
                generator = DynamicModelGenerator()
                generator.config_manager = config_mgr

                # Generate model
                ResumeModel = generator.generate_resume_model()

                # Create instance
                resume = ResumeModel(
                    resume_id=f"resume_{thread_id}",
                    name=f"User {thread_id}",
                    email=f"user{thread_id}@example.com",
                    skills=["Python"],
                    years_experience=thread_id % 10 + 1
                )

                results.append(resume.resume_id)

            except Exception as e:
                errors.append(str(e))

        # Create multiple threads
        threads = []
        for i in range(10):
            thread = threading.Thread(target=create_and_use_model, args=(i,))
            threads.append(thread)

        # Start all threads
        for thread in threads:
            thread.start()

        # Wait for completion
        for thread in threads:
            thread.join()

        # Verify results
        assert len(errors) == 0, f"Errors occurred: {errors}"
        assert len(results) == 10
        assert len(set(results)) == 10  # All unique resume IDs

    def test_configuration_hot_reload(self, temp_config_dir):
        """Test configuration hot-reloading functionality."""
        config_mgr = ConfigurationManager(str(temp_config_dir))

        # Get initial configuration
        initial_config = config_mgr.get_config("resume_fields")
        initial_version = initial_config["metadata"]["version"]

        # Modify configuration file directly
        config_file = temp_config_dir / "resume_fields.json"
        with open(config_file, 'r') as f:
            config_data = json.load(f)

        config_data["metadata"]["version"] = "2.0"
        config_data["fields"]["basic_info"]["middle_name"] = {
            "type": "string", "required": False, "weight": 1
        }

        with open(config_file, 'w') as f:
            json.dump(config_data, f, indent=2)

        # Get configuration again (should auto-reload)
        updated_config = config_mgr.get_config("resume_fields")

        # Verify changes were loaded
        assert updated_config["metadata"]["version"] == "2.0"
        assert "middle_name" in updated_config["fields"]["basic_info"]

        # Verify model reflects changes
        generator = DynamicModelGenerator()
        generator.config_manager = config_mgr
        ResumeModel = generator.generate_resume_model()

        assert "middle_name" in ResumeModel.__fields__

    def test_multiple_configuration_files_integration(self, temp_config_dir):
        """Test working with multiple configuration files."""
        config_mgr = ConfigurationManager(str(temp_config_dir))

        # Create additional configuration file
        scoring_config = {
            "scoring_categories": {
                "skills_matching": {"weight": 35},
                "experience_matching": {"weight": 25},
                "location_compatibility": {"weight": 20},
                "salary_alignment": {"weight": 20}
            },
            "weighting_profiles": {
                "skills_focused": {
                    "skills_matching": 50,
                    "experience_matching": 20,
                    "location_compatibility": 15,
                    "salary_alignment": 15
                }
            },
            "metadata": {"version": "1.0"}
        }

        config_mgr.save_config("scoring_weights", scoring_config)

        # Load and verify multiple configs
        resume_config = config_mgr.get_config("resume_fields")
        job_config = config_mgr.get_config("job_fields")
        scoring_config_loaded = config_mgr.get_config("scoring_weights")

        assert "fields" in resume_config
        assert "fields" in job_config
        assert "scoring_categories" in scoring_config_loaded

        # Verify they can be used together
        factory = ModelFactory()
        factory.config_manager = config_mgr

        # Get scoring profile
        profile = config_mgr.get_scoring_profile("skills_focused")
        assert profile["skills_matching"] == 50

        # Create models
        resume = factory.create_resume(
            resume_id="test_001", name="Test User",
            email="test@example.com", skills=["Python"], years_experience=3
        )
        job = factory.create_job(
            job_id="job_001", title="Developer", company="TechCorp",
            required_skills=["Python"], experience_required=2
        )

        assert resume.resume_id == "test_001"
        assert job.job_id == "job_001"


@pytest.mark.integration
class TestConfigurationBackupAndRecovery:
    """Integration tests for configuration backup and recovery."""

    def test_configuration_backup_on_update(self, temp_dir):
        """Test that backups are created when configurations are updated."""
        config_dir = temp_dir / "config"
        config_dir.mkdir()

        # Create initial configuration
        initial_config = {
            "fields": {"test_field": {"type": "string", "weight": 10}},
            "metadata": {"version": "1.0"}
        }

        config_mgr = ConfigurationManager(str(config_dir))
        config_mgr.save_config("test_config", initial_config)

        # Verify initial file exists
        config_file = config_dir / "test_config.json"
        assert config_file.exists()

        # Update configuration
        updated_config = initial_config.copy()
        updated_config["metadata"]["version"] = "2.0"
        config_mgr.save_config("test_config", updated_config)

        # Verify backup was created
        backup_file = config_dir / "test_config.json.backup"
        assert backup_file.exists()

        # Verify backup contains original data
        with open(backup_file, 'r') as f:
            backup_data = json.load(f)
        assert backup_data["metadata"]["version"] == "1.0"

        # Verify current file has updated data
        current_config = config_mgr.get_config("test_config")
        assert current_config["metadata"]["version"] == "2.0"

    def test_configuration_recovery_from_backup(self, temp_dir):
        """Test configuration recovery from backup files."""
        config_dir = temp_dir / "config"
        config_dir.mkdir()

        config_mgr = ConfigurationManager(str(config_dir))

        # Create and save initial config
        original_config = {
            "fields": {"name": {"type": "string", "weight": 5}},
            "metadata": {"version": "1.0"}
        }
        config_mgr.save_config("recovery_test", original_config)

        # Create corrupted current file
        config_file = config_dir / "recovery_test.json"
        config_file.write_text("{ invalid json }")

        # Recovery should use backup
        backup_file = config_dir / "recovery_test.json.backup"
        assert backup_file.exists()

        # Manual recovery process (would be part of recovery mechanism)
        with open(backup_file, 'r') as f:
            backup_data = json.load(f)

        # Restore from backup
        config_mgr.save_config("recovery_test", backup_data)

        # Verify recovery
        recovered_config = config_mgr.get_config("recovery_test")
        assert recovered_config["metadata"]["version"] == "1.0"
        assert "name" in recovered_config["fields"]

    def test_configuration_validation_prevents_corruption(self, temp_dir):
        """Test that validation prevents saving corrupted configurations."""
        config_dir = temp_dir / "config"
        config_dir.mkdir()

        config_mgr = ConfigurationManager(str(config_dir))

        # Try to save invalid configuration
        invalid_config = {
            "fields": {"test_field": {"weight": 150}},  # Invalid weight > 100
            "metadata": {"version": "1.0"}
        }

        # Should raise validation error
        with pytest.raises(ValueError, match="Invalid weight"):
            config_mgr.save_config("resume_fields", invalid_config)

        # Original file should not exist or be unchanged
        config_file = config_dir / "resume_fields.json"
        if config_file.exists():
            # If file exists, it should not contain the invalid data
            current_config = config_mgr.get_config("resume_fields")
            # Should not have the invalid field
            assert "test_field" not in current_config.get("fields", {})


@pytest.mark.integration
class TestSchemaValidationIntegration:
    """Integration tests for schema validation across the system."""

    @pytest.fixture
    def integrated_system(self, temp_dir):
        """Create integrated system with config manager and model factory."""
        config_dir = temp_dir / "config"
        config_dir.mkdir()

        # Create comprehensive configuration
        resume_config = {
            "fields": {
                "basic_info": {
                    "resume_id": {"type": "string", "required": True, "weight": 0},
                    "name": {"type": "string", "required": True, "weight": 5, "min_length": 2, "max_length": 100},
                    "email": {"type": "email", "required": True, "weight": 3},
                    "phone": {"type": "string", "required": False, "weight": 2}
                },
                "experience": {
                    "years_experience": {"type": "integer", "required": True, "weight": 20, "min_value": 0, "max_value": 50},
                    "skills": {"type": "array", "required": True, "weight": 30}
                },
                "preferences": {
                    "salary_expectation_min": {"type": "integer", "required": False, "weight": 15, "min_value": 20000},
                    "salary_expectation_max": {"type": "integer", "required": False, "weight": 15, "min_value": 20000}
                }
            },
            "validation_rules": {},
            "scoring_weights": {"total_weight": 100},
            "metadata": {"version": "1.0"}
        }

        (config_dir / "resume_fields.json").write_text(json.dumps(resume_config, indent=2))

        config_mgr = ConfigurationManager(str(config_dir))
        factory = ModelFactory()
        factory.config_manager = config_mgr

        return config_mgr, factory

    def test_end_to_end_validation_workflow(self, integrated_system):
        """Test end-to-end validation workflow."""
        config_mgr, factory = integrated_system

        # Test valid resume creation
        valid_resume = factory.create_resume(
            resume_id="resume_001",
            name="John Doe",
            email="john@example.com",
            phone="+1-555-0123",
            years_experience=5,
            skills=["Python", "JavaScript", "React"],
            salary_expectation_min=100000,
            salary_expectation_max=150000
        )

        assert valid_resume.resume_id == "resume_001"
        assert valid_resume.years_experience == 5
        assert len(valid_resume.skills) == 3

        # Test validation failures
        from pydantic import ValidationError

        # Invalid email
        with pytest.raises(ValidationError):
            factory.create_resume(
                resume_id="resume_002",
                name="Jane Doe",
                email="invalid-email",
                years_experience=3,
                skills=["Java"]
            )

        # Name too short
        with pytest.raises(ValidationError):
            factory.create_resume(
                resume_id="resume_003",
                name="A",  # Too short
                email="jane@example.com",
                years_experience=3,
                skills=["Java"]
            )

        # Invalid salary range
        with pytest.raises(ValidationError):
            factory.create_resume(
                resume_id="resume_004",
                name="Bob Smith",
                email="bob@example.com",
                years_experience=3,
                skills=["Java"],
                salary_expectation_min=150000,
                salary_expectation_max=100000  # Max < Min
            )

    def test_dynamic_validation_rule_updates(self, integrated_system):
        """Test that validation rules can be updated dynamically."""
        config_mgr, factory = integrated_system

        # Initially, create resume with 1 year experience
        resume1 = factory.create_resume(
            resume_id="resume_001",
            name="Junior Dev",
            email="junior@example.com",
            years_experience=1,
            skills=["Python"]
        )
        assert resume1.years_experience == 1

        # Update minimum experience requirement
        resume_config = config_mgr.get_config("resume_fields")
        resume_config["fields"]["experience"]["years_experience"]["min_value"] = 2
        config_mgr.save_config("resume_fields", resume_config)

        # Now creating resume with 1 year should fail
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            factory.create_resume(
                resume_id="resume_002",
                name="Another Junior",
                email="junior2@example.com",
                years_experience=1,  # Now below minimum
                skills=["Python"]
            )

        # But 2+ years should work
        resume3 = factory.create_resume(
            resume_id="resume_003",
            name="Senior Dev",
            email="senior@example.com",
            years_experience=2,
            skills=["Python"]
        )
        assert resume3.years_experience == 2

    def test_cross_field_validation_integration(self, integrated_system):
        """Test cross-field validation (salary range consistency)."""
        config_mgr, factory = integrated_system

        # Valid salary range
        resume1 = factory.create_resume(
            resume_id="resume_001",
            name="John Doe",
            email="john@example.com",
            years_experience=5,
            skills=["Python"],
            salary_expectation_min=80000,
            salary_expectation_max=120000
        )
        assert resume1.salary_expectation_min < resume1.salary_expectation_max

        # Test salary range validation at model level
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            factory.create_resume(
                resume_id="resume_002",
                name="Jane Doe",
                email="jane@example.com",
                years_experience=3,
                skills=["Java"],
                salary_expectation_min=120000,
                salary_expectation_max=80000  # Invalid range
            )

    def test_configuration_schema_evolution(self, integrated_system):
        """Test schema evolution when configuration changes."""
        config_mgr, factory = integrated_system

        # Create resume with initial schema
        resume1 = factory.create_resume(
            resume_id="resume_001",
            name="John Doe",
            email="john@example.com",
            years_experience=5,
            skills=["Python"]
        )

        # Add new field to configuration
        resume_config = config_mgr.get_config("resume_fields")
        resume_config["fields"]["basic_info"]["linkedin_url"] = {
            "type": "string", "required": False, "weight": 2
        }
        config_mgr.save_config("resume_fields", resume_config)

        # New resumes can include the new field
        resume2 = factory.create_resume(
            resume_id="resume_002",
            name="Jane Doe",
            email="jane@example.com",
            years_experience=3,
            skills=["Java"],
            linkedin_url="https://linkedin.com/in/janedoe"
        )

        assert hasattr(resume2, 'linkedin_url')
        assert resume2.linkedin_url == "https://linkedin.com/in/janedoe"

        # Old resumes still work (backward compatibility)
        resume3 = factory.create_resume(
            resume_id="resume_003",
            name="Bob Smith",
            email="bob@example.com",
            years_experience=7,
            skills=["C++"]
            # No linkedin_url provided - should still work
        )

        assert hasattr(resume3, 'linkedin_url')
        # Should be None or empty since it's not required
        assert resume3.linkedin_url is None or resume3.linkedin_url == ""