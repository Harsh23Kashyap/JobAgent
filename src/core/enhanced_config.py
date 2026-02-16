"""
Enhanced Configuration Manager for Resume Matcher
Handles all advanced features including Redis, PDF processing, LLM integration, etc.
"""

import os
import json
import threading
from typing import Dict, Any, Optional, List, Union
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from src.utils.logger import get_logger

logger = get_logger(__name__, "config")

@dataclass
class FeatureConfig:
    """Configuration for a specific feature"""
    enabled: bool = False
    config: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    last_updated: Optional[datetime] = None

@dataclass
class EnhancedConfigState:
    """State tracking for enhanced configuration"""
    features_loaded: Dict[str, bool] = field(default_factory=dict)
    cache_hits: int = 0
    cache_misses: int = 0
    last_reload: Optional[datetime] = None
    errors: List[str] = field(default_factory=list)

class EnhancedConfigurationManager:
    """
    Enhanced configuration manager supporting all advanced features
    with feature flags, dependency management, and runtime controls
    """

    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self._config_cache: Dict[str, Dict[str, Any]] = {}
        self._feature_configs: Dict[str, FeatureConfig] = {}
        self._cache_lock = threading.RLock()
        self._state = EnhancedConfigState()

        # Load enhanced features configuration
        self._load_enhanced_features()

        logger.info(f"Enhanced configuration manager initialized with {len(self._feature_configs)} features")

    def _load_enhanced_features(self) -> None:
        """Load enhanced features configuration"""
        try:
            enhanced_config_path = self.config_dir / "enhanced_features.json"

            if not enhanced_config_path.exists():
                logger.warning("Enhanced features config not found, using defaults")
                self._create_default_enhanced_config()
                return

            with open(enhanced_config_path, 'r') as f:
                config = json.load(f)

            features = config.get('features', {})

            # Load each feature configuration
            for feature_name, enabled in features.items():
                feature_config_key = f"{feature_name}_config"
                feature_specific_config = config.get(feature_config_key, {})

                self._feature_configs[feature_name] = FeatureConfig(
                    enabled=enabled,
                    config=feature_specific_config,
                    dependencies=self._get_feature_dependencies(feature_name, config),
                    last_updated=datetime.now()
                )

                self._state.features_loaded[feature_name] = True
                logger.debug(f"Loaded feature config: {feature_name} (enabled: {enabled})")

            self._state.last_reload = datetime.now()
            logger.info(f"Enhanced features configuration loaded: {len(self._feature_configs)} features")

        except Exception as e:
            error_msg = f"Failed to load enhanced features config: {str(e)}"
            logger.error(error_msg)
            self._state.errors.append(error_msg)
            self._create_default_enhanced_config()

    def _get_feature_dependencies(self, feature_name: str, config: Dict[str, Any]) -> List[str]:
        """Get dependencies for a feature from validation rules"""
        validation_rules = config.get('validation_rules', {})
        feature_deps = validation_rules.get('feature_dependencies', {})
        return feature_deps.get(feature_name, [])

    def _create_default_enhanced_config(self) -> None:
        """Create default enhanced features configuration"""
        default_features = {
            'redis_integration': False,
            'pdf_processing': True,
            'multi_modal_similarity': True,
            'job_url_parsing': True,
            'llm_integration': False,
            'interview_ratings': True,
            'job_suggestions': True
        }

        for feature_name, enabled in default_features.items():
            self._feature_configs[feature_name] = FeatureConfig(
                enabled=enabled,
                config={},
                dependencies=[],
                last_updated=datetime.now()
            )

        logger.info("Created default enhanced features configuration")

    def is_feature_enabled(self, feature_name: str) -> bool:
        """Check if a feature is enabled"""
        feature_config = self._feature_configs.get(feature_name)
        if not feature_config:
            return False

        # Check dependencies
        if not self._check_dependencies(feature_name):
            return False

        return feature_config.enabled

    def _check_dependencies(self, feature_name: str) -> bool:
        """Check if all dependencies for a feature are satisfied"""
        feature_config = self._feature_configs.get(feature_name)
        if not feature_config:
            return False

        for dep in feature_config.dependencies:
            if not self.is_feature_enabled(dep):
                logger.warning(f"Feature {feature_name} disabled: dependency {dep} not satisfied")
                return False

        return True

    def get_feature_config(self, feature_name: str) -> Dict[str, Any]:
        """Get configuration for a specific feature"""
        with self._cache_lock:
            feature_config = self._feature_configs.get(feature_name)
            if not feature_config:
                self._state.cache_misses += 1
                return {}

            if not feature_config.enabled:
                return {"enabled": False}

            self._state.cache_hits += 1
            return {
                "enabled": True,
                **feature_config.config
            }

    def get_redis_config(self) -> Dict[str, Any]:
        """Get Redis configuration"""
        if not self.is_feature_enabled('redis_integration'):
            return {"enabled": False, "fallback_to_memory": True}

        return self.get_feature_config('redis_integration')

    def get_pdf_processing_config(self) -> Dict[str, Any]:
        """Get PDF processing configuration"""
        return self.get_feature_config('pdf_processing')

    def get_similarity_config(self) -> Dict[str, Any]:
        """Get multi-modal similarity configuration"""
        return self.get_feature_config('multi_modal_similarity')

    def get_job_parsing_config(self) -> Dict[str, Any]:
        """Get job URL parsing configuration"""
        return self.get_feature_config('job_url_parsing')

    def get_llm_config(self) -> Dict[str, Any]:
        """Get LLM integration configuration"""
        config = self.get_feature_config('llm_integration')

        # Add environment variables for API keys
        if config.get('enabled', False):
            config['api_keys'] = {
                'openai': os.getenv('OPENAI_API_KEY'),
                'gemini': os.getenv('GEMINI_API_KEY')
            }

        return config

    def get_interview_rating_config(self) -> Dict[str, Any]:
        """Get interview rating configuration"""
        return self.get_feature_config('interview_ratings')

    def get_job_suggestions_config(self) -> Dict[str, Any]:
        """Get job suggestions configuration"""
        return self.get_feature_config('job_suggestions')

    def enable_feature(self, feature_name: str, save_to_disk: bool = True) -> bool:
        """Enable a feature at runtime"""
        if feature_name not in self._feature_configs:
            logger.error(f"Unknown feature: {feature_name}")
            return False

        # Check dependencies first
        if not self._check_dependencies(feature_name):
            logger.error(f"Cannot enable {feature_name}: dependencies not satisfied")
            return False

        with self._cache_lock:
            self._feature_configs[feature_name].enabled = True
            self._feature_configs[feature_name].last_updated = datetime.now()

        logger.info(f"Feature enabled: {feature_name}")

        if save_to_disk:
            self._save_enhanced_config()

        return True

    def disable_feature(self, feature_name: str, save_to_disk: bool = True) -> bool:
        """Disable a feature at runtime"""
        if feature_name not in self._feature_configs:
            logger.error(f"Unknown feature: {feature_name}")
            return False

        with self._cache_lock:
            self._feature_configs[feature_name].enabled = False
            self._feature_configs[feature_name].last_updated = datetime.now()

        logger.info(f"Feature disabled: {feature_name}")

        if save_to_disk:
            self._save_enhanced_config()

        return True

    def _save_enhanced_config(self) -> None:
        """Save enhanced configuration to disk"""
        try:
            enhanced_config_path = self.config_dir / "enhanced_features.json"

            # Load current config
            if enhanced_config_path.exists():
                with open(enhanced_config_path, 'r') as f:
                    config = json.load(f)
            else:
                config = {"features": {}}

            # Update features section
            for feature_name, feature_config in self._feature_configs.items():
                config["features"][feature_name] = feature_config.enabled

            # Update metadata
            config["metadata"] = config.get("metadata", {})
            config["metadata"]["last_updated"] = datetime.now().isoformat()

            # Save to disk
            with open(enhanced_config_path, 'w') as f:
                json.dump(config, f, indent=2)

            logger.info("Enhanced configuration saved to disk")

        except Exception as e:
            logger.error(f"Failed to save enhanced configuration: {str(e)}")

    def get_enabled_features(self) -> List[str]:
        """Get list of currently enabled features"""
        return [
            feature_name for feature_name, feature_config in self._feature_configs.items()
            if feature_config.enabled and self._check_dependencies(feature_name)
        ]

    def get_feature_status(self) -> Dict[str, Dict[str, Any]]:
        """Get comprehensive status of all features"""
        status = {}

        for feature_name, feature_config in self._feature_configs.items():
            deps_satisfied = self._check_dependencies(feature_name)

            status[feature_name] = {
                "enabled": feature_config.enabled,
                "dependencies_satisfied": deps_satisfied,
                "dependencies": feature_config.dependencies,
                "last_updated": feature_config.last_updated.isoformat() if feature_config.last_updated else None,
                "effective_status": feature_config.enabled and deps_satisfied
            }

        return status

    def get_configuration_stats(self) -> Dict[str, Any]:
        """Get configuration manager statistics"""
        return {
            "total_features": len(self._feature_configs),
            "enabled_features": len(self.get_enabled_features()),
            "cache_hits": self._state.cache_hits,
            "cache_misses": self._state.cache_misses,
            "last_reload": self._state.last_reload.isoformat() if self._state.last_reload else None,
            "errors": self._state.errors[-10:],  # Last 10 errors
            "features_loaded": self._state.features_loaded
        }

    def validate_configuration(self) -> Dict[str, Any]:
        """Validate current configuration and return validation results"""
        validation_results = {
            "valid": True,
            "warnings": [],
            "errors": [],
            "suggestions": []
        }

        # Check feature dependencies
        for feature_name, feature_config in self._feature_configs.items():
            if feature_config.enabled:
                for dep in feature_config.dependencies:
                    if not self.is_feature_enabled(dep):
                        validation_results["errors"].append(
                            f"Feature {feature_name} requires {dep} to be enabled"
                        )
                        validation_results["valid"] = False

        # Check for potential issues
        if self.is_feature_enabled('llm_integration'):
            llm_config = self.get_llm_config()
            if not llm_config.get('api_keys', {}).get('openai') and not llm_config.get('api_keys', {}).get('gemini'):
                validation_results["warnings"].append(
                    "LLM integration is enabled but no API keys are configured"
                )

        if self.is_feature_enabled('redis_integration'):
            redis_config = self.get_redis_config()
            # Could add Redis connection test here
            validation_results["suggestions"].append(
                "Consider testing Redis connection when enabled"
            )

        return validation_results


# Global instance
_enhanced_config_manager: Optional[EnhancedConfigurationManager] = None

def get_enhanced_config_manager(config_dir: str = "config") -> EnhancedConfigurationManager:
    """Get global enhanced configuration manager instance"""
    global _enhanced_config_manager
    if _enhanced_config_manager is None:
        _enhanced_config_manager = EnhancedConfigurationManager(config_dir)
    return _enhanced_config_manager

def is_feature_enabled(feature_name: str) -> bool:
    """Convenience function to check if a feature is enabled"""
    return get_enhanced_config_manager().is_feature_enabled(feature_name)

def get_feature_config(feature_name: str) -> Dict[str, Any]:
    """Convenience function to get feature configuration"""
    return get_enhanced_config_manager().get_feature_config(feature_name)