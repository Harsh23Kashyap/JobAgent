"""
Test Infrastructure and Configuration

This module provides the foundational testing infrastructure for the Resume Matcher
system, including fixtures, utilities, and configuration for comprehensive testing.
"""

import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Generator, AsyncGenerator
import json
import os

from src.utils.logger import get_logger
from src.data.config_manager import ConfigurationManager
from src.data.models.schemas import ModelFactory
from src.core.plugin_system import PluginManager
from src.core.plugin_integration import PluginManagerIntegration

logger = get_logger(__name__, "tests")


class TestConfig:
    """Test configuration and constants."""

    # Test data paths
    TEST_DATA_DIR = Path("tests/fixtures/data")
    TEST_CONFIG_DIR = Path("tests/fixtures/config")
    TEST_PLUGINS_DIR = Path("tests/fixtures/plugins")

    # Test database settings
    TEST_DB_URL = "sqlite:///:memory:"

    # Test API settings
    TEST_API_BASE_URL = "http://localhost:8000"

    # Coverage settings
    MIN_COVERAGE_PERCENTAGE = 95.0

    # Performance test settings
    MAX_API_RESPONSE_TIME = 2.0  # seconds
    MAX_MATCHING_TIME = 1.0      # seconds


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def test_config():
    """Provide test configuration."""
    return TestConfig()


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    shutil.rmtree(temp_path)


@pytest.fixture
def test_config_manager(temp_dir):
    """Create a test configuration manager with temporary files."""
    config_dir = temp_dir / "config"
    config_dir.mkdir(exist_ok=True)

    # Create test configuration files
    _create_test_configs(config_dir)

    # Create configuration manager
    config_mgr = ConfigurationManager(str(config_dir))
    return config_mgr


@pytest.fixture
def test_model_factory(test_config_manager):
    """Create a test model factory with test configurations."""
    factory = ModelFactory()
    factory.config_manager = test_config_manager
    return factory


@pytest.fixture
def test_plugin_manager(temp_dir):
    """Create a test plugin manager with temporary plugin directory."""
    plugins_dir = temp_dir / "plugins"
    plugins_dir.mkdir(exist_ok=True)

    plugin_mgr = PluginManager(str(plugins_dir))
    return plugin_mgr


@pytest.fixture
async def test_plugin_integration(test_config_manager, test_plugin_manager):
    """Create a test plugin integration instance."""
    integration = PluginManagerIntegration()
    integration.config_manager = test_config_manager
    integration.plugin_manager = test_plugin_manager

    yield integration

    # Cleanup
    await integration.shutdown_plugins()


def _create_test_configs(config_dir: Path):
    """Create test configuration files."""

    # Resume fields configuration
    resume_config = {
        "fields": {
            "basic_info": {
                "resume_id": {"type": "string", "required": True, "weight": 0},
                "name": {"type": "string", "required": True, "weight": 5},
                "email": {"type": "email", "required": True, "weight": 3},
                "location": {"type": "string", "required": False, "weight": 8}
            },
            "skills": {
                "skills": {"type": "array", "required": True, "weight": 30},
                "years_experience": {"type": "integer", "required": True, "weight": 20}
            },
            "preferences": {
                "salary_expectation_min": {"type": "integer", "required": False, "weight": 15},
                "salary_expectation_max": {"type": "integer", "required": False, "weight": 15}
            }
        },
        "validation_rules": {},
        "scoring_weights": {"total_weight": 100},
        "metadata": {"version": "1.0", "description": "Test resume fields configuration"}
    }

    # Job fields configuration
    job_config = {
        "fields": {
            "basic_info": {
                "job_id": {"type": "string", "required": True, "weight": 0},
                "title": {"type": "string", "required": True, "weight": 10},
                "company": {"type": "string", "required": True, "weight": 8},
                "location": {"type": "string", "required": True, "weight": 15}
            },
            "requirements": {
                "required_skills": {"type": "array", "required": True, "weight": 35},
                "experience_required": {"type": "integer", "required": True, "weight": 25}
            },
            "compensation": {
                "salary_range_min": {"type": "integer", "required": True, "weight": 20},
                "salary_range_max": {"type": "integer", "required": True, "weight": 20}
            }
        },
        "validation_rules": {},
        "scoring_weights": {"total_weight": 100},
        "metadata": {"version": "1.0", "description": "Test job fields configuration"}
    }

    # Salary configuration
    salary_config = {
        "salary_bands": {
            "entry_level": {
                "min_experience": 0,
                "max_experience": 2,
                "base_salary_ranges": {
                    "software_engineer": {"min": 60000, "max": 85000}
                }
            }
        },
        "location_adjustments": {
            "san_francisco": {"multiplier": 1.4},
            "other": {"multiplier": 1.0}
        },
        "negotiation_parameters": {
            "flexibility_ranges": {
                "salary": {"min_flexibility_percent": 5, "max_flexibility_percent": 20}
            }
        },
        "metadata": {"version": "1.0", "description": "Test salary configuration"}
    }

    # Scoring weights configuration
    scoring_config = {
        "scoring_categories": {
            "skills_matching": {"weight": 35},
            "experience_matching": {"weight": 25},
            "location_compatibility": {"weight": 15},
            "salary_alignment": {"weight": 15},
            "cultural_fit": {"weight": 10}
        },
        "weighting_profiles": {
            "balanced": {
                "skills_matching": 35,
                "experience_matching": 25,
                "location_compatibility": 15,
                "salary_alignment": 15,
                "cultural_fit": 10
            }
        },
        "threshold_settings": {
            "minimum_match_score": {"default": 60}
        },
        "metadata": {"version": "1.0", "description": "Test scoring configuration"}
    }

    # Plugin configuration
    plugins_config = {
        "plugins": {},
        "plugin_settings": {
            "auto_discovery": True,
            "hot_reload": False
        },
        "metadata": {"version": "1.0", "description": "Test plugins configuration"}
    }

    # Write configuration files
    configs = {
        "resume_fields.json": resume_config,
        "job_fields.json": job_config,
        "salary_config.json": salary_config,
        "scoring_weights.json": scoring_config,
        "plugins.json": plugins_config
    }

    for filename, config in configs.items():
        config_file = config_dir / filename
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)


class TestDataFactory:
    """Factory for creating test data objects."""

    @staticmethod
    def create_test_resume(resume_id: str = "test_resume_001", **kwargs) -> Dict[str, Any]:
        """Create a test resume dictionary."""
        default_data = {
            "resume_id": resume_id,
            "name": "John Doe",
            "email": "john.doe@example.com",
            "location": "San Francisco, CA",
            "years_experience": 5,
            "skills": ["Python", "JavaScript", "React", "Docker"],
            "experience_text": "Senior software engineer with full-stack experience",
            "education": "BS Computer Science",
            "salary_expectation_min": 120000,
            "salary_expectation_max": 160000
        }
        default_data.update(kwargs)
        return default_data

    @staticmethod
    def create_test_job(job_id: str = "test_job_001", **kwargs) -> Dict[str, Any]:
        """Create a test job dictionary."""
        default_data = {
            "job_id": job_id,
            "title": "Senior Software Engineer",
            "company": "TechCorp Inc.",
            "location": "San Francisco, CA",
            "description": "Looking for an experienced software engineer",
            "required_skills": ["Python", "React", "AWS"],
            "experience_required": 4,
            "salary_range_min": 130000,
            "salary_range_max": 170000
        }
        default_data.update(kwargs)
        return default_data

    @staticmethod
    def create_test_negotiation_message(message_id: str = "test_msg_001", **kwargs) -> Dict[str, Any]:
        """Create a test negotiation message dictionary."""
        from src.data.models.legacy_schemas import MessageType, AgentType

        default_data = {
            "message_id": message_id,
            "negotiation_id": "test_negotiation_001",
            "sender_id": "sender_001",
            "recipient_id": "recipient_001",
            "sender_type": AgentType.EMPLOYER,
            "recipient_type": AgentType.JOB_SEEKER,
            "message_type": MessageType.PROPOSAL,
            "content": {"salary_offer": 150000, "benefits": ["health", "dental"]},
            "round_number": 1
        }
        default_data.update(kwargs)
        return default_data


@pytest.fixture
def test_data_factory():
    """Provide test data factory."""
    return TestDataFactory()


@pytest.fixture
def sample_resume_data(test_data_factory):
    """Provide sample resume data."""
    return test_data_factory.create_test_resume()


@pytest.fixture
def sample_job_data(test_data_factory):
    """Provide sample job data."""
    return test_data_factory.create_test_job()


@pytest.fixture
def sample_negotiation_message(test_data_factory):
    """Provide sample negotiation message data."""
    return test_data_factory.create_test_negotiation_message()


class AsyncTestCase:
    """Base class for async test cases with utilities."""

    @staticmethod
    async def wait_for_condition(condition_func, timeout: float = 5.0, interval: float = 0.1):
        """Wait for a condition to become true."""
        import time
        start_time = time.time()

        while time.time() - start_time < timeout:
            if condition_func():
                return True
            await asyncio.sleep(interval)

        return False

    @staticmethod
    def assert_dict_contains(actual: Dict, expected: Dict, message: str = ""):
        """Assert that actual dictionary contains all expected key-value pairs."""
        for key, value in expected.items():
            assert key in actual, f"{message}: Missing key '{key}' in actual dict"
            assert actual[key] == value, f"{message}: Expected {key}={value}, got {actual[key]}"


# Test utilities
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "functional: mark test as a functional test"
    )
    config.addinivalue_line(
        "markers", "performance: mark test as a performance test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on test location."""
    for item in items:
        # Add markers based on test file location
        if "unit" in str(item.fspath):
            item.add_marker(pytest.mark.unit)
        elif "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        elif "functional" in str(item.fspath):
            item.add_marker(pytest.mark.functional)

        # Mark slow tests
        if "slow" in item.name or "performance" in item.name:
            item.add_marker(pytest.mark.slow)