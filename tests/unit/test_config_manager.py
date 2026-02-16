"""
Unit Tests for Configuration Manager

This module contains comprehensive unit tests for the ConfigurationManager
class and related configuration management functionality.
"""

import pytest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch, mock_open

from src.data.config_manager import ConfigurationManager, get_config_manager
from tests.conftest import AsyncTestCase


class TestConfigurationManager(AsyncTestCase):
    """Test cases for ConfigurationManager class."""

    def test_initialization(self, temp_dir):
        """Test ConfigurationManager initialization."""
        config_dir = temp_dir / "config"
        config_mgr = ConfigurationManager(str(config_dir))

        assert config_mgr.config_dir == config_dir
        assert config_dir.exists()
        assert isinstance(config_mgr._configs, dict)
        assert isinstance(config_mgr._config_timestamps, dict)

    def test_load_config_success(self, test_config_manager):
        """Test successful configuration loading."""
        config = test_config_manager.get_config("resume_fields")

        assert "fields" in config
        assert "validation_rules" in config
        assert "metadata" in config
        assert config["metadata"]["version"] == "1.0"

    def test_load_config_file_not_found(self, temp_dir):
        """Test loading non-existent configuration file."""
        config_mgr = ConfigurationManager(str(temp_dir))

        with pytest.raises(FileNotFoundError):
            config_mgr.load_config("non_existent_config")

    def test_load_config_invalid_json(self, temp_dir):
        """Test loading configuration with invalid JSON."""
        config_dir = temp_dir / "config"
        config_dir.mkdir(exist_ok=True)

        # Create invalid JSON file
        invalid_config = config_dir / "invalid.json"
        invalid_config.write_text("{ invalid json }")

        config_mgr = ConfigurationManager(str(config_dir))

        with pytest.raises(ValueError, match="Invalid JSON"):
            config_mgr.load_config("invalid")

    def test_get_config_auto_reload(self, test_config_manager, temp_dir):
        """Test automatic configuration reloading when file changes."""
        # Get initial config
        config1 = test_config_manager.get_config("resume_fields")
        initial_version = config1["metadata"]["version"]

        # Modify the config file
        config_file = test_config_manager.config_dir / "resume_fields.json"
        with open(config_file, 'r') as f:
            config_data = json.load(f)

        config_data["metadata"]["version"] = "2.0"

        with open(config_file, 'w') as f:
            json.dump(config_data, f, indent=2)

        # Get config again - should reload automatically
        config2 = test_config_manager.get_config("resume_fields")
        new_version = config2["metadata"]["version"]

        assert initial_version != new_version
        assert new_version == "2.0"

    def test_get_field_config_success(self, test_config_manager):
        """Test successful field configuration retrieval."""
        weight = test_config_manager.get_field_config("resume_fields", "fields.basic_info.name.weight")
        assert weight == 5

        email_type = test_config_manager.get_field_config("resume_fields", "fields.basic_info.email.type")
        assert email_type == "email"

    def test_get_field_config_not_found(self, test_config_manager):
        """Test field configuration retrieval for non-existent path."""
        with pytest.raises(KeyError, match="Field .* not found"):
            test_config_manager.get_field_config("resume_fields", "non_existent.field.path")

    def test_update_field_weight_success(self, test_config_manager):
        """Test successful field weight update."""
        original_weight = test_config_manager.get_field_config("resume_fields", "fields.basic_info.name.weight")
        new_weight = 15.0

        result = test_config_manager.update_field_weight("resume_fields", "fields.basic_info.name", new_weight)
        updated_weight = test_config_manager.get_field_config("resume_fields", "fields.basic_info.name.weight")

        assert result is True
        assert updated_weight == new_weight
        assert updated_weight != original_weight

    def test_update_field_weight_invalid_range(self, test_config_manager):
        """Test field weight update with invalid range."""
        with pytest.raises(ValueError, match="Weight must be between 0 and 100"):
            test_config_manager.update_field_weight("resume_fields", "fields.basic_info.name", 150.0)

        with pytest.raises(ValueError, match="Weight must be between 0 and 100"):
            test_config_manager.update_field_weight("resume_fields", "fields.basic_info.name", -5.0)

    def test_update_field_weight_field_not_found(self, test_config_manager):
        """Test field weight update for non-existent field."""
        with pytest.raises(KeyError, match="Field .* weight not found"):
            test_config_manager.update_field_weight("resume_fields", "fields.non_existent.field", 50.0)

    def test_save_config_success(self, test_config_manager, temp_dir):
        """Test successful configuration saving."""
        config_name = "test_save_config"
        config_data = {
            "test_field": {"value": 123},
            "metadata": {"version": "1.0"}
        }

        # Save config
        test_config_manager.save_config(config_name, config_data)

        # Verify file was created
        config_file = test_config_manager.config_dir / f"{config_name}.json"
        assert config_file.exists()

        # Verify content
        loaded_config = test_config_manager.get_config(config_name)
        assert loaded_config["test_field"]["value"] == 123

    def test_save_config_backup_creation(self, test_config_manager):
        """Test that backup is created when saving over existing config."""
        config_name = "resume_fields"
        original_config = test_config_manager.get_config(config_name)

        # Modify and save
        modified_config = original_config.copy()
        modified_config["metadata"]["version"] = "backup_test"

        test_config_manager.save_config(config_name, modified_config)

        # Check backup was created
        backup_file = test_config_manager.config_dir / f"{config_name}.json.backup"
        assert backup_file.exists()

    def test_validate_config_missing_required_keys(self, test_config_manager):
        """Test configuration validation with missing required keys."""
        invalid_config = {"invalid": "config"}

        with pytest.raises(ValueError, match="Missing required keys"):
            test_config_manager._validate_config("resume_fields", invalid_config)

    def test_validate_field_weights_invalid_weight(self, test_config_manager):
        """Test field weight validation with invalid weights."""
        config_data = {
            "fields": {
                "test_category": {
                    "test_field": {"weight": 150}  # Invalid weight > 100
                }
            },
            "validation_rules": {},
            "scoring_weights": {},
            "metadata": {"version": "1.0"}
        }

        with pytest.raises(ValueError, match="Invalid weight"):
            test_config_manager._validate_config("resume_fields", config_data)

    def test_get_all_field_weights(self, test_config_manager):
        """Test retrieving all field weights."""
        weights = test_config_manager.get_all_field_weights("resume_fields")

        assert isinstance(weights, dict)
        assert "basic_info.name" in weights
        assert "skills.skills" in weights
        assert weights["basic_info.name"] == 5
        assert weights["skills.skills"] == 30

    def test_update_multiple_weights_success(self, test_config_manager):
        """Test updating multiple field weights."""
        weight_updates = {
            "fields.basic_info.name": 10.0,
            "fields.skills.skills": 35.0
        }

        changes_count = test_config_manager.update_multiple_weights("resume_fields", weight_updates)

        assert changes_count == 2

        # Verify updates
        updated_weights = test_config_manager.get_all_field_weights("resume_fields")
        assert updated_weights["basic_info.name"] == 10.0
        assert updated_weights["skills.skills"] == 35.0

    def test_update_multiple_weights_invalid_weight(self, test_config_manager):
        """Test updating multiple field weights with invalid weight."""
        weight_updates = {
            "fields.basic_info.name": 150.0,  # Invalid
            "fields.skills.skills": 35.0
        }

        with pytest.raises(ValueError, match="Weight .* must be between 0 and 100"):
            test_config_manager.update_multiple_weights("resume_fields", weight_updates)

    def test_get_scoring_profile_success(self, test_config_manager):
        """Test successful scoring profile retrieval."""
        profile = test_config_manager.get_scoring_profile("balanced")

        assert isinstance(profile, dict)
        assert "skills_matching" in profile
        assert profile["skills_matching"] == 35

    def test_get_scoring_profile_not_found(self, test_config_manager):
        """Test scoring profile retrieval for non-existent profile."""
        with pytest.raises(ValueError, match="Profile .* not found"):
            test_config_manager.get_scoring_profile("non_existent_profile")

    def test_list_available_profiles(self, test_config_manager):
        """Test listing available scoring profiles."""
        profiles = test_config_manager.list_available_profiles()

        assert isinstance(profiles, list)
        assert "balanced" in profiles


class TestConfigurationManagerGlobalInstance:
    """Test cases for global configuration manager instance."""

    def test_get_config_manager_singleton(self):
        """Test that get_config_manager returns singleton instance."""
        mgr1 = get_config_manager()
        mgr2 = get_config_manager()

        assert mgr1 is mgr2
        assert isinstance(mgr1, ConfigurationManager)

    @patch('src.data.config_manager._config_manager', None)
    def test_get_config_manager_creates_new_instance(self):
        """Test that get_config_manager creates new instance when none exists."""
        mgr = get_config_manager()

        assert isinstance(mgr, ConfigurationManager)


class TestConfigurationManagerConvenienceFunctions:
    """Test cases for convenience functions."""

    def test_get_field_weight(self, test_config_manager):
        """Test get_field_weight convenience function."""
        from src.data.config_manager import get_field_weight

        # Mock get_config_manager to return our test manager
        with patch('src.data.config_manager.get_config_manager', return_value=test_config_manager):
            weight = get_field_weight("resume_fields", "fields.basic_info.name")
            assert weight == 5

    def test_update_field_weight_function(self, test_config_manager):
        """Test update_field_weight convenience function."""
        from src.data.config_manager import update_field_weight

        with patch('src.data.config_manager.get_config_manager', return_value=test_config_manager):
            result = update_field_weight("resume_fields", "fields.basic_info.name", 20.0)
            assert result is True

    def test_get_scoring_weights_function(self, test_config_manager):
        """Test get_scoring_weights convenience function."""
        from src.data.config_manager import get_scoring_weights

        with patch('src.data.config_manager.get_config_manager', return_value=test_config_manager):
            weights = get_scoring_weights("balanced")
            assert isinstance(weights, dict)
            assert "skills_matching" in weights


class TestConfigurationManagerErrorHandling:
    """Test cases for error handling scenarios."""

    def test_config_loading_file_permissions(self, temp_dir):
        """Test configuration loading with file permission issues."""
        config_dir = temp_dir / "config"
        config_dir.mkdir(exist_ok=True)

        # Create a config file
        config_file = config_dir / "test.json"
        config_file.write_text('{"test": "data"}')

        # Make file unreadable (on Unix systems)
        import stat
        try:
            config_file.chmod(0o000)
            config_mgr = ConfigurationManager(str(config_dir))

            with pytest.raises(Exception):  # Could be PermissionError or other
                config_mgr.load_config("test")

        finally:
            # Restore permissions for cleanup
            config_file.chmod(stat.S_IRUSR | stat.S_IWUSR)

    def test_config_directory_creation_failure(self):
        """Test configuration manager with invalid directory path."""
        # Try to create config manager with invalid path
        invalid_path = "/invalid/path/that/cannot/be/created"

        # This should not raise an exception during initialization
        # but might cause issues during actual config loading
        config_mgr = ConfigurationManager(invalid_path)
        assert config_mgr.config_dir == Path(invalid_path)

    def test_concurrent_config_access(self, test_config_manager):
        """Test concurrent access to configuration."""
        import threading
        import time

        results = []
        errors = []

        def access_config():
            try:
                for _ in range(10):
                    config = test_config_manager.get_config("resume_fields")
                    results.append(config["metadata"]["version"])
                    time.sleep(0.001)
            except Exception as e:
                errors.append(e)

        # Create multiple threads accessing config
        threads = []
        for _ in range(5):
            thread = threading.Thread(target=access_config)
            threads.append(thread)
            thread.start()

        # Wait for all threads to complete
        for thread in threads:
            thread.join()

        # Check results
        assert len(errors) == 0, f"Errors occurred during concurrent access: {errors}"
        assert len(results) == 50  # 5 threads * 10 accesses each
        assert all(version == "1.0" for version in results)


# Performance tests
@pytest.mark.performance
class TestConfigurationManagerPerformance:
    """Performance tests for ConfigurationManager."""

    def test_config_loading_performance(self, test_config_manager):
        """Test configuration loading performance."""
        import time

        start_time = time.time()

        # Load configuration multiple times
        for _ in range(100):
            test_config_manager.get_config("resume_fields")

        end_time = time.time()
        total_time = end_time - start_time

        # Should be able to load config 100 times in less than 1 second
        assert total_time < 1.0, f"Configuration loading too slow: {total_time:.3f}s"

    def test_field_weight_update_performance(self, test_config_manager):
        """Test field weight update performance."""
        import time

        start_time = time.time()

        # Update weights multiple times
        for i in range(50):
            weight = 10.0 + (i % 90)  # Cycle between 10-99
            test_config_manager.update_field_weight("resume_fields", "fields.basic_info.name", weight)

        end_time = time.time()
        total_time = end_time - start_time

        # Should be able to update weights 50 times in less than 2 seconds
        assert total_time < 2.0, f"Weight updates too slow: {total_time:.3f}s"