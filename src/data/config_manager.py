"""
Configuration Manager for Resume Matcher
Handles loading, validation, and dynamic updates of JSON configuration files
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime
import threading
from src.utils.logger import get_logger, StatusReporter

class ConfigurationManager:
    """Centralized configuration management system"""

    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.logger = get_logger(__name__, "system")
        self.status = StatusReporter(__name__, "system")
        self._configs: Dict[str, Dict[str, Any]] = {}
        self._config_timestamps: Dict[str, float] = {}
        self._lock = threading.RLock()

        # Ensure config directory exists
        self.config_dir.mkdir(exist_ok=True)

        # Load all configurations at startup
        self._load_all_configurations()

    def _load_all_configurations(self):
        """Load all JSON configuration files"""
        config_files = [
            "resume_fields.json",
            "job_fields.json",
            "salary_config.json",
            "scoring_weights.json"
        ]

        for config_file in config_files:
            config_name = config_file.replace('.json', '')
            try:
                self.load_config(config_name)
                self.status.success(f"Loaded configuration: {config_name}")
            except Exception as e:
                self.status.error(f"Failed to load {config_name}: {str(e)}")
                raise

    def load_config(self, config_name: str) -> Dict[str, Any]:
        """Load a specific configuration file"""
        config_file = self.config_dir / f"{config_name}.json"

        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_file}")

        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = json.load(f)

            # Validate configuration structure
            self._validate_config(config_name, config_data)

            with self._lock:
                self._configs[config_name] = config_data
                self._config_timestamps[config_name] = config_file.stat().st_mtime

            self.logger.info(f"Configuration {config_name} loaded successfully")
            return config_data

        except json.JSONDecodeError as e:
            error_msg = f"Invalid JSON in {config_file}: {str(e)}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
        except Exception as e:
            error_msg = f"Error loading {config_file}: {str(e)}"
            self.logger.error(error_msg)
            raise

    def get_config(self, config_name: str) -> Dict[str, Any]:
        """Get configuration data with automatic reload if file changed"""
        config_file = self.config_dir / f"{config_name}.json"

        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_file}")

        # Check if file has been modified
        current_mtime = config_file.stat().st_mtime
        if (config_name not in self._config_timestamps or
            current_mtime > self._config_timestamps.get(config_name, 0)):

            self.logger.info(f"Configuration {config_name} changed, reloading...")
            return self.load_config(config_name)

        return self._configs.get(config_name, {})

    def get_field_config(self, config_name: str, field_path: str) -> Any:
        """
        Get a specific field value from configuration using dot notation

        Args:
            config_name: Configuration file name (without .json)
            field_path: Dot-separated path to field (e.g., "fields.basic_info.name.weight")
        """
        config = self.get_config(config_name)

        try:
            value = config
            for key in field_path.split('.'):
                value = value[key]
            return value
        except (KeyError, TypeError) as e:
            error_msg = f"Field {field_path} not found in {config_name}: {str(e)}"
            self.logger.error(error_msg)
            raise KeyError(error_msg)

    def update_field_weight(self, config_name: str, field_path: str, new_weight: float):
        """Update a field weight dynamically"""
        if not 0 <= new_weight <= 100:
            raise ValueError("Weight must be between 0 and 100")

        config = self.get_config(config_name)

        # Navigate to the field and update weight
        current = config
        path_parts = field_path.split('.')

        for key in path_parts[:-2]:  # Navigate to parent of weight field
            current = current[key]

        field_name = path_parts[-2]
        if field_name in current and 'weight' in current[field_name]:
            old_weight = current[field_name]['weight']
            current[field_name]['weight'] = new_weight

            # Save updated configuration
            self.save_config(config_name, config)

            self.logger.info(f"Updated {field_path} weight from {old_weight} to {new_weight}")
            return True
        else:
            raise KeyError(f"Field {field_path} weight not found")

    def save_config(self, config_name: str, config_data: Dict[str, Any]):
        """Save configuration data to file"""
        config_file = self.config_dir / f"{config_name}.json"

        # Validate before saving
        self._validate_config(config_name, config_data)

        try:
            # Create backup of existing file
            backup_file = config_file.with_suffix('.json.backup')
            if config_file.exists():
                config_file.rename(backup_file)

            # Save new configuration
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)

            # Update in-memory cache
            with self._lock:
                self._configs[config_name] = config_data
                self._config_timestamps[config_name] = config_file.stat().st_mtime

            self.logger.info(f"Configuration {config_name} saved successfully")

        except Exception as e:
            # Restore backup if save failed
            if backup_file.exists():
                backup_file.rename(config_file)
            error_msg = f"Failed to save {config_name}: {str(e)}"
            self.logger.error(error_msg)
            raise

    def _validate_config(self, config_name: str, config_data: Dict[str, Any]):
        """Validate configuration structure and data"""

        # Check required top-level keys
        required_keys = {
            'resume_fields': ['fields', 'validation_rules', 'scoring_weights', 'metadata'],
            'job_fields': ['fields', 'validation_rules', 'scoring_weights', 'metadata'],
            'salary_config': ['salary_bands', 'location_adjustments', 'negotiation_parameters', 'metadata'],
            'scoring_weights': ['scoring_categories', 'weighting_profiles', 'threshold_settings', 'metadata']
        }

        if config_name in required_keys:
            missing_keys = [key for key in required_keys[config_name] if key not in config_data]
            if missing_keys:
                raise ValueError(f"Missing required keys in {config_name}: {missing_keys}")

        # Validate metadata
        if 'metadata' in config_data:
            metadata = config_data['metadata']
            if 'version' not in metadata:
                self.logger.warning(f"No version specified in {config_name} metadata")

        # Validate weights sum to reasonable totals
        if config_name in ['resume_fields', 'job_fields']:
            self._validate_field_weights(config_name, config_data)

    def _validate_field_weights(self, config_name: str, config_data: Dict[str, Any]):
        """Validate that field weights are reasonable"""
        if 'fields' not in config_data:
            return

        total_weight = 0
        for category in config_data['fields'].values():
            for field_config in category.values():
                if isinstance(field_config, dict) and 'weight' in field_config:
                    weight = field_config['weight']
                    if not isinstance(weight, (int, float)) or weight < 0 or weight > 100:
                        raise ValueError(f"Invalid weight {weight} in {config_name}")
                    total_weight += weight

        if total_weight > 500:  # Reasonable upper bound
            self.logger.warning(f"Total weights in {config_name} are very high: {total_weight}")

    def get_all_field_weights(self, config_name: str) -> Dict[str, float]:
        """Get all field weights for a configuration"""
        config = self.get_config(config_name)
        weights = {}

        if 'fields' in config:
            for category_name, category in config['fields'].items():
                for field_name, field_config in category.items():
                    if isinstance(field_config, dict) and 'weight' in field_config:
                        full_field_name = f"{category_name}.{field_name}"
                        weights[full_field_name] = field_config['weight']

        return weights

    def update_multiple_weights(self, config_name: str, weight_updates: Dict[str, float]):
        """Update multiple field weights in a single operation"""
        config = self.get_config(config_name)

        # Validate all weights first
        for field_path, new_weight in weight_updates.items():
            if not 0 <= new_weight <= 100:
                raise ValueError(f"Weight {new_weight} for {field_path} must be between 0 and 100")

        # Apply all updates
        changes_made = []
        for field_path, new_weight in weight_updates.items():
            try:
                # Navigate to field
                current = config
                path_parts = field_path.split('.')

                for key in path_parts[:-2]:
                    current = current[key]

                field_name = path_parts[-2]
                if field_name in current and 'weight' in current[field_name]:
                    old_weight = current[field_name]['weight']
                    current[field_name]['weight'] = new_weight
                    changes_made.append(f"{field_path}: {old_weight} -> {new_weight}")

            except (KeyError, IndexError) as e:
                self.logger.error(f"Failed to update {field_path}: {str(e)}")

        if changes_made:
            # Save updated configuration
            self.save_config(config_name, config)
            self.logger.info(f"Updated {len(changes_made)} weights in {config_name}")
            for change in changes_made:
                self.logger.debug(f"Weight change: {change}")

        return len(changes_made)

    def get_scoring_profile(self, profile_name: str = "balanced") -> Dict[str, float]:
        """Get scoring weights for a specific profile"""
        scoring_config = self.get_config("scoring_weights")

        if 'weighting_profiles' not in scoring_config:
            raise ValueError("No weighting profiles found in scoring configuration")

        profiles = scoring_config['weighting_profiles']
        if profile_name not in profiles:
            available_profiles = list(profiles.keys())
            raise ValueError(f"Profile '{profile_name}' not found. Available profiles: {available_profiles}")

        return profiles[profile_name]

    def list_available_profiles(self) -> List[str]:
        """List all available scoring profiles"""
        scoring_config = self.get_config("scoring_weights")
        return list(scoring_config.get('weighting_profiles', {}).keys())

# Global configuration manager instance
_config_manager = None

def get_config_manager() -> ConfigurationManager:
    """Get the global configuration manager instance"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigurationManager()
    return _config_manager

# Convenience functions for common operations
def get_field_weight(config_name: str, field_path: str) -> float:
    """Get the weight of a specific field"""
    return get_config_manager().get_field_config(config_name, f"{field_path}.weight")

def update_field_weight(config_name: str, field_path: str, new_weight: float):
    """Update the weight of a specific field"""
    return get_config_manager().update_field_weight(config_name, field_path, new_weight)

def get_scoring_weights(profile_name: str = "balanced") -> Dict[str, float]:
    """Get scoring weights for a profile"""
    return get_config_manager().get_scoring_profile(profile_name)

if __name__ == "__main__":
    # Demo of configuration management
    config_mgr = ConfigurationManager()

    # Test loading configurations
    resume_config = config_mgr.get_config("resume_fields")
    print("Resume fields loaded:", len(resume_config.get('fields', {})))

    # Test getting field weights
    weights = config_mgr.get_all_field_weights("resume_fields")
    print("Field weights:", len(weights))

    # Test scoring profiles
    profiles = config_mgr.list_available_profiles()
    print("Available profiles:", profiles)

    balanced_weights = config_mgr.get_scoring_profile("balanced")
    print("Balanced profile weights:", balanced_weights)