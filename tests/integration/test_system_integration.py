"""
Integration Tests for System Components

This module contains comprehensive integration tests that verify the interaction
between all major system components working together.
"""

import pytest
import asyncio
import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.data.config_manager import ConfigurationManager
from src.data.models.schemas import ModelFactory
from src.core.plugin_system import PluginManager
from src.core.plugin_integration import PluginManagerIntegration
from src.matching.matcher import ResumeJobMatcher
from tests.conftest import AsyncTestCase


@pytest.mark.integration
class TestFullSystemIntegration(AsyncTestCase):
    """Comprehensive integration tests for the complete system."""

    @pytest.fixture
    def complete_system(self, temp_dir):
        """Create a complete integrated system with all components."""
        # Setup directories
        config_dir = temp_dir / "config"
        plugins_dir = temp_dir / "plugins"
        logs_dir = temp_dir / "logs"

        for directory in [config_dir, plugins_dir, logs_dir]:
            directory.mkdir(exist_ok=True)

        # Create comprehensive configuration files
        resume_config = {
            "fields": {
                "basic_info": {
                    "resume_id": {"type": "string", "required": True, "weight": 0},
                    "name": {"type": "string", "required": True, "weight": 5, "min_length": 2},
                    "email": {"type": "email", "required": True, "weight": 3},
                    "phone": {"type": "string", "required": False, "weight": 2},
                    "location": {"type": "string", "required": False, "weight": 8}
                },
                "experience": {
                    "skills": {"type": "array", "required": True, "weight": 30},
                    "years_experience": {"type": "integer", "required": True, "weight": 20, "min_value": 0},
                    "experience_text": {"type": "string", "required": False, "weight": 15}
                },
                "education": {
                    "education": {"type": "string", "required": False, "weight": 10}
                },
                "preferences": {
                    "salary_expectation_min": {"type": "integer", "required": False, "weight": 15, "min_value": 20000},
                    "salary_expectation_max": {"type": "integer", "required": False, "weight": 15, "min_value": 20000}
                }
            },
            "validation_rules": {
                "salary_range_validation": True,
                "skills_minimum_count": 1
            },
            "scoring_weights": {"total_weight": 100},
            "metadata": {"version": "1.0", "last_updated": "2024-01-15"}
        }

        job_config = {
            "fields": {
                "basic_info": {
                    "job_id": {"type": "string", "required": True, "weight": 0},
                    "title": {"type": "string", "required": True, "weight": 10, "min_length": 3},
                    "company": {"type": "string", "required": True, "weight": 8},
                    "location": {"type": "string", "required": True, "weight": 15},
                    "description": {"type": "string", "required": False, "weight": 5}
                },
                "requirements": {
                    "required_skills": {"type": "array", "required": True, "weight": 35},
                    "experience_required": {"type": "integer", "required": True, "weight": 25, "min_value": 0},
                    "education_required": {"type": "string", "required": False, "weight": 10}
                },
                "compensation": {
                    "salary_range_min": {"type": "integer", "required": True, "weight": 20, "min_value": 20000},
                    "salary_range_max": {"type": "integer", "required": True, "weight": 20, "min_value": 20000}
                }
            },
            "validation_rules": {
                "salary_range_validation": True,
                "skills_minimum_count": 1
            },
            "scoring_weights": {"total_weight": 100},
            "metadata": {"version": "1.0", "last_updated": "2024-01-15"}
        }

        scoring_config = {
            "scoring_categories": {
                "skills_matching": {"weight": 35, "description": "Technical skills alignment"},
                "experience_matching": {"weight": 25, "description": "Experience level compatibility"},
                "location_compatibility": {"weight": 15, "description": "Location and remote work alignment"},
                "salary_alignment": {"weight": 15, "description": "Salary expectations alignment"},
                "education_match": {"weight": 10, "description": "Educational background match"}
            },
            "weighting_profiles": {
                "balanced": {
                    "skills_matching": 35,
                    "experience_matching": 25,
                    "location_compatibility": 15,
                    "salary_alignment": 15,
                    "education_match": 10
                },
                "skills_focused": {
                    "skills_matching": 50,
                    "experience_matching": 30,
                    "location_compatibility": 10,
                    "salary_alignment": 5,
                    "education_match": 5
                },
                "experience_focused": {
                    "skills_matching": 20,
                    "experience_matching": 45,
                    "location_compatibility": 15,
                    "salary_alignment": 15,
                    "education_match": 5
                },
                "culture_focused": {
                    "skills_matching": 25,
                    "experience_matching": 20,
                    "location_compatibility": 25,
                    "salary_alignment": 20,
                    "education_match": 10
                }
            },
            "threshold_settings": {
                "minimum_match_score": {"default": 60, "skills_focused": 70, "experience_focused": 65},
                "excellent_match_score": {"default": 85},
                "good_match_score": {"default": 75}
            },
            "matching_algorithms": {
                "skills": {
                    "primary": "semantic_similarity",
                    "fallback": "keyword_matching",
                    "fuzzy_matching": True
                },
                "experience": {
                    "calculation_method": "weighted_difference",
                    "overqualification_penalty": 0.1
                }
            },
            "metadata": {"version": "1.0", "last_updated": "2024-01-15"}
        }

        plugin_config = {
            "plugins": {
                "enhanced_skills_matcher": {
                    "enabled": True,
                    "auto_activate": True,
                    "config": {
                        "similarity_threshold": 0.75,
                        "use_semantic_matching": True,
                        "skill_synonyms": {
                            "JS": "JavaScript",
                            "React.js": "React",
                            "Node": "Node.js"
                        }
                    }
                },
                "experience_analyzer": {
                    "enabled": True,
                    "auto_activate": True,
                    "config": {
                        "experience_weight_curve": "logarithmic",
                        "seniority_levels": {
                            "junior": {"min": 0, "max": 2},
                            "mid": {"min": 2, "max": 5},
                            "senior": {"min": 5, "max": 10},
                            "expert": {"min": 10, "max": 50}
                        }
                    }
                },
                "salary_negotiator": {
                    "enabled": False,  # Disabled for testing
                    "auto_activate": False,
                    "config": {
                        "negotiation_flexibility": 0.15,
                        "market_rate_adjustment": True
                    }
                }
            },
            "plugin_settings": {
                "auto_discovery": True,
                "hot_reload": False,
                "max_concurrent_plugins": 5,
                "plugin_timeout": 30
            },
            "metadata": {"version": "1.0", "last_updated": "2024-01-15"}
        }

        # Save all configuration files
        configs = {
            "resume_fields.json": resume_config,
            "job_fields.json": job_config,
            "scoring_weights.json": scoring_config,
            "plugins.json": plugin_config
        }

        for filename, config in configs.items():
            (config_dir / filename).write_text(json.dumps(config, indent=2))

        # Create system components
        config_mgr = ConfigurationManager(str(config_dir))
        model_factory = ModelFactory()
        model_factory.config_manager = config_mgr

        plugin_mgr = PluginManager(str(plugins_dir))
        plugin_integration = PluginManagerIntegration()
        plugin_integration.config_manager = config_mgr
        plugin_integration.plugin_manager = plugin_mgr

        matcher = ResumeJobMatcher()

        return {
            'config_manager': config_mgr,
            'model_factory': model_factory,
            'plugin_manager': plugin_mgr,
            'plugin_integration': plugin_integration,
            'matcher': matcher,
            'directories': {
                'config': config_dir,
                'plugins': plugins_dir,
                'logs': logs_dir
            }
        }

    def test_complete_system_initialization(self, complete_system):
        """Test that all system components initialize correctly together."""
        components = complete_system

        # Test configuration loading
        resume_config = components['config_manager'].get_config("resume_fields")
        job_config = components['config_manager'].get_config("job_fields")
        scoring_config = components['config_manager'].get_config("scoring_weights")
        plugin_config = components['config_manager'].get_config("plugins")

        # Verify all configurations loaded
        assert "fields" in resume_config
        assert "fields" in job_config
        assert "weighting_profiles" in scoring_config
        assert "plugins" in plugin_config

        # Test model factory initialization
        ResumeModel = components['model_factory'].get_resume_model()
        JobModel = components['model_factory'].get_job_model()

        assert ResumeModel is not None
        assert JobModel is not None

        # Verify model fields from configuration
        assert 'resume_id' in ResumeModel.__fields__
        assert 'name' in ResumeModel.__fields__
        assert 'skills' in ResumeModel.__fields__

        assert 'job_id' in JobModel.__fields__
        assert 'title' in JobModel.__fields__
        assert 'required_skills' in JobModel.__fields__

    def test_end_to_end_matching_workflow(self, complete_system):
        """Test complete end-to-end matching workflow."""
        components = complete_system

        # Create test resume using the integrated system
        resume = components['model_factory'].create_resume(
            resume_id="integration_resume_001",
            name="Alice Johnson",
            email="alice.johnson@example.com",
            phone="+1-555-0123",
            location="San Francisco, CA",
            skills=["Python", "Django", "PostgreSQL", "React", "Docker"],
            years_experience=6,
            experience_text="Senior software engineer with full-stack experience in web applications",
            education="MS Computer Science",
            salary_expectation_min=130000,
            salary_expectation_max=160000
        )

        # Create test job using the integrated system
        job = components['model_factory'].create_job(
            job_id="integration_job_001",
            title="Senior Full-Stack Developer",
            company="TechInnovate Inc.",
            location="San Francisco, CA",
            description="Looking for an experienced full-stack developer to lead web application development",
            required_skills=["Python", "Django", "React", "PostgreSQL"],
            experience_required=5,
            education_required="BS Computer Science or equivalent",
            salary_range_min=125000,
            salary_range_max=155000
        )

        # Test matching with different profiles
        profiles_to_test = ["balanced", "skills_focused", "experience_focused"]
        match_results = {}

        for profile in profiles_to_test:
            # Get scoring weights for profile
            scoring_weights = components['config_manager'].get_scoring_profile(profile)

            # Convert models to dictionaries for matching
            resume_dict = resume.dict()
            job_dict = job.dict()

            # Mock the individual matchers for controlled testing
            with patch.object(components['matcher'].skills_matcher, 'match_skills') as mock_skills, \
                 patch.object(components['matcher'].experience_matcher, 'match_experience') as mock_exp, \
                 patch.object(components['matcher'].location_matcher, 'match_location') as mock_loc, \
                 patch.object(components['matcher'].salary_matcher, 'match_salary_compatibility') as mock_sal:

                # Set realistic match scores
                mock_skills.return_value = 0.88  # High skills match
                mock_exp.return_value = 0.92     # Excellent experience match
                mock_loc.return_value = 1.0      # Perfect location match
                mock_sal.return_value = 0.85     # Good salary alignment

                # Calculate match score
                match_score = components['matcher'].calculate_match_score(
                    resume_dict, job_dict, scoring_weights
                )

                match_results[profile] = match_score

        # Verify all profiles produced valid scores
        for profile, score in match_results.items():
            assert 0.0 <= score <= 1.0, f"Invalid score for {profile}: {score}"
            assert score > 0.8, f"Expected high score for good match in {profile}: {score}"

        # Skills-focused should potentially score differently than experience-focused
        assert isinstance(match_results["skills_focused"], float)
        assert isinstance(match_results["experience_focused"], float)

    async def test_plugin_system_integration(self, complete_system):
        """Test plugin system integration with the complete system."""
        components = complete_system

        # Test plugin configuration loading
        plugin_config = components['config_manager'].get_config("plugins")

        # Verify plugin configurations
        assert "enhanced_skills_matcher" in plugin_config["plugins"]
        assert plugin_config["plugins"]["enhanced_skills_matcher"]["enabled"] is True

        # Test plugin manager integration
        plugin_status = components['plugin_integration'].get_plugin_status()

        # Verify plugin status structure
        assert "plugin_info" in plugin_status
        assert "total_plugins" in plugin_status
        assert "active_plugins" in plugin_status

        # Test plugin configuration updates
        await components['plugin_integration'].reload_plugin_config()

        # Should complete without errors
        assert True  # If we reach here, reload was successful

    def test_configuration_system_integration(self, complete_system):
        """Test configuration system integration across all components."""
        components = complete_system

        # Test dynamic configuration updates
        original_weight = components['config_manager'].get_field_config(
            "resume_fields", "fields.experience.skills.weight"
        )
        assert original_weight == 30

        # Update field weight
        success = components['config_manager'].update_field_weight(
            "resume_fields", "fields.experience.skills", 35.0
        )
        assert success is True

        # Verify update
        updated_weight = components['config_manager'].get_field_config(
            "resume_fields", "fields.experience.skills.weight"
        )
        assert updated_weight == 35.0

        # Test that model factory picks up changes (would need refresh)
        refreshed_model = components['model_factory'].get_resume_model(refresh=True)
        assert refreshed_model is not None

        # Test scoring profile retrieval
        balanced_profile = components['config_manager'].get_scoring_profile("balanced")
        skills_profile = components['config_manager'].get_scoring_profile("skills_focused")

        assert balanced_profile["skills_matching"] == 35
        assert skills_profile["skills_matching"] == 50

        # Test multiple weight updates
        weight_updates = {
            "fields.basic_info.name": 8.0,
            "fields.experience.years_experience": 22.0
        }

        changes_count = components['config_manager'].update_multiple_weights(
            "resume_fields", weight_updates
        )
        assert changes_count == 2

    def test_validation_system_integration(self, complete_system):
        """Test validation system integration across components."""
        components = complete_system

        # Test successful validation through the complete system
        valid_resume = components['model_factory'].create_resume(
            resume_id="valid_resume_001",
            name="John Doe",
            email="john@example.com",
            skills=["Python", "JavaScript"],
            years_experience=5,
            location="Remote",
            salary_expectation_min=90000,
            salary_expectation_max=120000
        )

        assert valid_resume.resume_id == "valid_resume_001"
        assert valid_resume.years_experience == 5

        # Test validation failures
        from pydantic import ValidationError

        # Invalid email format
        with pytest.raises(ValidationError):
            components['model_factory'].create_resume(
                resume_id="invalid_resume_001",
                name="Jane Doe",
                email="invalid-email",
                skills=["Java"],
                years_experience=3
            )

        # Invalid salary range (min > max)
        with pytest.raises(ValidationError):
            components['model_factory'].create_resume(
                resume_id="invalid_resume_002",
                name="Bob Smith",
                email="bob@example.com",
                skills=["C++"],
                years_experience=4,
                salary_expectation_min=150000,
                salary_expectation_max=100000
            )

        # Test job validation
        valid_job = components['model_factory'].create_job(
            job_id="valid_job_001",
            title="Software Engineer",
            company="TechCorp",
            location="San Francisco, CA",
            required_skills=["Python", "React"],
            experience_required=3,
            salary_range_min=100000,
            salary_range_max=140000
        )

        assert valid_job.job_id == "valid_job_001"
        assert valid_job.experience_required == 3

    def test_error_handling_integration(self, complete_system):
        """Test error handling across integrated components."""
        components = complete_system

        # Test configuration file error handling
        with pytest.raises(FileNotFoundError):
            components['config_manager'].load_config("nonexistent_config")

        # Test invalid configuration updates
        with pytest.raises(ValueError):
            components['config_manager'].update_field_weight(
                "resume_fields", "fields.basic_info.name", 150.0  # Invalid weight > 100
            )

        # Test model creation with missing required fields
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            components['model_factory'].create_resume(
                resume_id="",  # Empty required field
                name="Test User"
            )

        # Test plugin operations on non-existent plugins
        result = await components['plugin_integration'].activate_plugin_by_name("nonexistent_plugin")
        assert result is False

    def test_performance_integration(self, complete_system):
        """Test system performance with integrated components."""
        import time
        components = complete_system

        # Test configuration loading performance
        start_time = time.time()

        for _ in range(50):
            components['config_manager'].get_config("resume_fields")
            components['config_manager'].get_config("job_fields")
            components['config_manager'].get_config("scoring_weights")

        config_time = time.time() - start_time

        # Test model creation performance
        start_time = time.time()

        resumes = []
        for i in range(20):
            resume = components['model_factory'].create_resume(
                resume_id=f"perf_resume_{i:03d}",
                name=f"Performance User {i}",
                email=f"perf{i}@example.com",
                skills=["Python", "JavaScript"],
                years_experience=i % 10 + 1
            )
            resumes.append(resume)

        model_time = time.time() - start_time

        # Verify performance benchmarks
        assert config_time < 1.0, f"Configuration loading too slow: {config_time:.3f}s"
        assert model_time < 2.0, f"Model creation too slow: {model_time:.3f}s"
        assert len(resumes) == 20

    def test_data_consistency_integration(self, complete_system):
        """Test data consistency across integrated components."""
        components = complete_system

        # Create resume and job
        resume = components['model_factory'].create_resume(
            resume_id="consistency_resume_001",
            name="Consistency Test User",
            email="consistency@example.com",
            skills=["Python", "Django", "PostgreSQL"],
            years_experience=4,
            salary_expectation_min=100000,
            salary_expectation_max=130000
        )

        job = components['model_factory'].create_job(
            job_id="consistency_job_001",
            title="Backend Developer",
            company="ConsistencyCorp",
            location="Remote",
            required_skills=["Python", "Django"],
            experience_required=3,
            salary_range_min=95000,
            salary_range_max=125000
        )

        # Verify data consistency
        assert resume.resume_id == "consistency_resume_001"
        assert job.job_id == "consistency_job_001"

        # Test serialization consistency
        resume_dict = resume.dict()
        job_dict = job.dict()

        assert resume_dict["resume_id"] == resume.resume_id
        assert job_dict["job_id"] == job.job_id
        assert resume_dict["skills"] == resume.skills
        assert job_dict["required_skills"] == job.required_skills

        # Test configuration consistency
        resume_config = components['config_manager'].get_config("resume_fields")
        job_config = components['config_manager'].get_config("job_fields")

        # Verify field definitions match what models support
        resume_fields = set(resume_config["fields"]["basic_info"].keys()) | \
                       set(resume_config["fields"]["experience"].keys()) | \
                       set(resume_config["fields"]["education"].keys()) | \
                       set(resume_config["fields"]["preferences"].keys())

        job_fields = set(job_config["fields"]["basic_info"].keys()) | \
                    set(job_config["fields"]["requirements"].keys()) | \
                    set(job_config["fields"]["compensation"].keys())

        # Check that key fields are present in both config and models
        assert "name" in resume_fields
        assert "skills" in resume_fields
        assert "title" in job_fields
        assert "required_skills" in job_fields

    def test_system_shutdown_integration(self, complete_system):
        """Test graceful system shutdown integration."""
        components = complete_system

        # Test plugin system shutdown
        async def shutdown_sequence():
            await components['plugin_integration'].shutdown_plugins()
            return True

        # Should complete without errors
        result = asyncio.run(shutdown_sequence())
        assert result is True

        # Test that system can still function after plugin shutdown
        resume = components['model_factory'].create_resume(
            resume_id="shutdown_test_resume",
            name="Shutdown Test User",
            email="shutdown@example.com",
            skills=["Python"],
            years_experience=2
        )

        assert resume.resume_id == "shutdown_test_resume"

        # Configuration system should still work
        config = components['config_manager'].get_config("resume_fields")
        assert "fields" in config