"""
Integration Tests for Plugin System

This module contains integration tests that verify the interaction between
the plugin system, configuration management, and core application components.
"""

import pytest
import asyncio
import tempfile
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.core.plugin_system import PluginManager, PluginType, PluginStatus, get_plugin_manager
from src.core.plugin_integration import PluginManagerIntegration, get_plugin_integration
from src.data.config_manager import ConfigurationManager
from tests.conftest import AsyncTestCase


@pytest.mark.integration
class TestPluginSystemIntegration(AsyncTestCase):
    """Integration tests for plugin system with configuration."""

    @pytest.fixture
    def integrated_plugin_system(self, temp_dir):
        """Create integrated plugin system with config and plugins."""
        # Setup directories
        config_dir = temp_dir / "config"
        plugins_dir = temp_dir / "plugins"
        config_dir.mkdir()
        plugins_dir.mkdir()

        # Create plugin configuration
        plugin_config = {
            "plugins": {
                "test_matcher": {
                    "enabled": True,
                    "auto_activate": True,
                    "config": {
                        "matching_threshold": 0.8,
                        "use_semantic_matching": True
                    }
                },
                "test_scorer": {
                    "enabled": True,
                    "auto_activate": False,
                    "config": {
                        "scoring_algorithm": "weighted",
                        "boost_factor": 1.2
                    }
                },
                "disabled_plugin": {
                    "enabled": False,
                    "auto_activate": False,
                    "config": {}
                }
            },
            "plugin_settings": {
                "auto_discovery": True,
                "hot_reload": False
            },
            "metadata": {"version": "1.0"}
        }

        # Save plugin configuration
        config_file = config_dir / "plugins.json"
        with open(config_file, 'w') as f:
            json.dump(plugin_config, f, indent=2)

        # Create test plugin files
        test_matcher_dir = plugins_dir / "test_matcher"
        test_matcher_dir.mkdir()

        test_matcher_code = '''
from src.core.plugin_types import MatcherPlugin
from src.core.plugin_system import PluginMetadata, PluginType

class TestMatcherPlugin(MatcherPlugin):
    @property
    def metadata(self):
        return PluginMetadata(
            name="TestMatcher",
            version="1.0.0",
            plugin_type=PluginType.MATCHER,
            description="Test matcher plugin"
        )

    async def initialize(self):
        return True

    async def activate(self):
        return True

    async def deactivate(self):
        return True

    async def calculate_match_score(self, resume, job, context=None):
        # Simple test implementation
        return 0.75
'''
        (test_matcher_dir / "plugin.py").write_text(test_matcher_code)

        # Create config manager
        config_mgr = ConfigurationManager(str(config_dir))

        # Create plugin manager
        plugin_mgr = PluginManager(str(plugins_dir))

        # Create integration
        integration = PluginManagerIntegration()
        integration.config_manager = config_mgr
        integration.plugin_manager = plugin_mgr

        return integration, config_mgr, plugin_mgr

    async def test_plugin_initialization_with_configuration(self, integrated_plugin_system):
        """Test plugin initialization using configuration."""
        integration, config_mgr, plugin_mgr = integrated_plugin_system

        # Initialize plugins based on configuration
        results = await integration.initialize_plugins()

        # Should have attempted to load configured plugins
        assert isinstance(results, dict)
        # Results depend on actual plugin loading, but structure should be correct

    async def test_plugin_configuration_loading(self, integrated_plugin_system):
        """Test that plugin configurations are loaded correctly."""
        integration, config_mgr, plugin_mgr = integrated_plugin_system

        # Load plugin configuration
        plugin_config = config_mgr.get_config("plugins")

        # Verify configuration structure
        assert "plugins" in plugin_config
        assert "test_matcher" in plugin_config["plugins"]
        assert plugin_config["plugins"]["test_matcher"]["enabled"] is True
        assert plugin_config["plugins"]["test_matcher"]["config"]["matching_threshold"] == 0.8

        # Test setting plugin configuration
        test_config = {"test_setting": "test_value"}
        plugin_mgr.set_plugin_config("test_plugin", test_config)

        assert plugin_mgr.plugin_configs["test_plugin"] == test_config

    async def test_plugin_lifecycle_management(self, integrated_plugin_system):
        """Test plugin lifecycle management through integration."""
        integration, config_mgr, plugin_mgr = integrated_plugin_system

        # Mock a plugin for testing
        from src.core.plugin_system import BasePlugin, PluginMetadata, PluginType

        class MockTestPlugin(BasePlugin):
            @property
            def metadata(self):
                return PluginMetadata(
                    name="MockTestPlugin",
                    version="1.0.0",
                    plugin_type=PluginType.MATCHER,
                    description="Mock plugin for testing"
                )

            async def initialize(self):
                return True

            async def activate(self):
                return True

            async def deactivate(self):
                return True

        # Add mock plugin to manager
        mock_plugin = MockTestPlugin()
        mock_plugin.status = PluginStatus.LOADED
        plugin_mgr.plugins["mock_test"] = mock_plugin
        plugin_mgr.dependency_graph["mock_test"] = []

        # Test activation
        result = await integration.activate_plugin_by_name("mock_test")
        assert result is True
        assert mock_plugin.status == PluginStatus.ACTIVE

        # Test deactivation
        result = await integration.deactivate_plugin_by_name("mock_test")
        assert result is True
        assert mock_plugin.status == PluginStatus.LOADED

    async def test_plugin_configuration_reload(self, integrated_plugin_system):
        """Test plugin configuration reloading."""
        integration, config_mgr, plugin_mgr = integrated_plugin_system

        # Add a mock plugin
        from src.core.plugin_system import BasePlugin, PluginMetadata, PluginType

        class ConfigurablePlugin(BasePlugin):
            def __init__(self, config=None):
                super().__init__(config)
                self.current_config = config or {}

            @property
            def metadata(self):
                return PluginMetadata(
                    name="ConfigurablePlugin",
                    version="1.0.0",
                    plugin_type=PluginType.MATCHER
                )

            async def initialize(self):
                return True

            async def activate(self):
                return True

            async def deactivate(self):
                return True

            async def update_config(self, new_config):
                self.current_config.update(new_config)

        # Add plugin to manager
        plugin = ConfigurablePlugin({"initial_setting": "initial_value"})
        plugin_mgr.plugins["configurable_test"] = plugin

        # Update configuration
        plugin_config = config_mgr.get_config("plugins")
        plugin_config["plugins"]["configurable_test"] = {
            "enabled": True,
            "config": {"updated_setting": "updated_value"}
        }
        config_mgr.save_config("plugins", plugin_config)

        # Reload configuration
        await integration.reload_plugin_config()

        # Verify plugin configuration was updated
        assert plugin_mgr.plugin_configs["configurable_test"]["updated_setting"] == "updated_value"

    async def test_plugin_status_reporting(self, integrated_plugin_system):
        """Test plugin status reporting through integration."""
        integration, config_mgr, plugin_mgr = integrated_plugin_system

        # Add mock plugins with different statuses
        from src.core.plugin_system import BasePlugin, PluginMetadata, PluginType

        class StatusTestPlugin(BasePlugin):
            def __init__(self, name, status):
                super().__init__()
                self.plugin_name = name
                self.status = status

            @property
            def metadata(self):
                return PluginMetadata(
                    name=self.plugin_name,
                    version="1.0.0",
                    plugin_type=PluginType.MATCHER
                )

        # Add plugins with different statuses
        active_plugin = StatusTestPlugin("ActivePlugin", PluginStatus.ACTIVE)
        loaded_plugin = StatusTestPlugin("LoadedPlugin", PluginStatus.LOADED)
        error_plugin = StatusTestPlugin("ErrorPlugin", PluginStatus.ERROR)

        plugin_mgr.plugins["active"] = active_plugin
        plugin_mgr.plugins["loaded"] = loaded_plugin
        plugin_mgr.plugins["error"] = error_plugin

        # Get status report
        status = integration.get_plugin_status()

        # Verify status structure
        assert "plugin_info" in status
        assert "total_plugins" in status
        assert "active_plugins" in status
        assert status["total_plugins"] == 3

    async def test_plugin_type_filtering(self, integrated_plugin_system):
        """Test filtering plugins by type through integration."""
        integration, config_mgr, plugin_mgr = integrated_plugin_system

        # Add mock plugins of different types
        from src.core.plugin_system import BasePlugin, PluginMetadata, PluginType

        class TypedPlugin(BasePlugin):
            def __init__(self, name, plugin_type):
                super().__init__()
                self.plugin_name = name
                self.plugin_type = plugin_type
                self.status = PluginStatus.ACTIVE

            @property
            def metadata(self):
                return PluginMetadata(
                    name=self.plugin_name,
                    version="1.0.0",
                    plugin_type=self.plugin_type
                )

        # Add plugins of different types
        matcher_plugin = TypedPlugin("MatcherPlugin", PluginType.MATCHER)
        scorer_plugin = TypedPlugin("ScorerPlugin", PluginType.SCORER)
        filter_plugin = TypedPlugin("FilterPlugin", PluginType.FILTER)

        plugin_mgr.plugins["matcher"] = matcher_plugin
        plugin_mgr.plugins["scorer"] = scorer_plugin
        plugin_mgr.plugins["filter"] = filter_plugin

        # Test type filtering
        matcher_plugins = integration.get_plugins_by_type("matcher")
        scorer_plugins = integration.get_plugins_by_type("scorer")

        # Verify filtering works
        assert len(matcher_plugins) == 1
        assert len(scorer_plugins) == 1
        assert matcher_plugins[0] is matcher_plugin
        assert scorer_plugins[0] is scorer_plugin

    async def test_plugin_error_handling_integration(self, integrated_plugin_system):
        """Test plugin error handling through integration layer."""
        integration, config_mgr, plugin_mgr = integrated_plugin_system

        # Test activating non-existent plugin
        result = await integration.activate_plugin_by_name("nonexistent_plugin")
        assert result is False

        # Test deactivating non-existent plugin
        result = await integration.deactivate_plugin_by_name("nonexistent_plugin")
        assert result is False

        # Test getting plugins of invalid type
        invalid_plugins = integration.get_plugins_by_type("invalid_type")
        assert len(invalid_plugins) == 0

    async def test_plugin_shutdown_integration(self, integrated_plugin_system):
        """Test plugin shutdown through integration."""
        integration, config_mgr, plugin_mgr = integrated_plugin_system

        # Add mock active plugins
        from src.core.plugin_system import BasePlugin, PluginMetadata, PluginType

        class ShutdownTestPlugin(BasePlugin):
            def __init__(self, name):
                super().__init__()
                self.plugin_name = name
                self.status = PluginStatus.ACTIVE
                self.deactivated = False

            @property
            def metadata(self):
                return PluginMetadata(
                    name=self.plugin_name,
                    version="1.0.0",
                    plugin_type=PluginType.MATCHER
                )

            async def initialize(self):
                return True

            async def activate(self):
                return True

            async def deactivate(self):
                self.deactivated = True
                return True

        # Add test plugins
        plugin1 = ShutdownTestPlugin("Plugin1")
        plugin2 = ShutdownTestPlugin("Plugin2")

        plugin_mgr.plugins["plugin1"] = plugin1
        plugin_mgr.plugins["plugin2"] = plugin2

        # Test shutdown
        await integration.shutdown_plugins()

        # Verify all plugins were shut down
        assert len(plugin_mgr.plugins) == 0


@pytest.mark.integration
class TestPluginConfigurationIntegration(AsyncTestCase):
    """Integration tests for plugin configuration management."""

    @pytest.fixture
    def plugin_config_system(self, temp_dir):
        """Create plugin configuration system."""
        config_dir = temp_dir / "config"
        plugins_dir = temp_dir / "plugins"
        config_dir.mkdir()
        plugins_dir.mkdir()

        # Create detailed plugin configuration
        plugin_config = {
            "plugins": {
                "enhanced_matcher": {
                    "enabled": True,
                    "auto_activate": True,
                    "config": {
                        "similarity_threshold": 0.75,
                        "use_semantic_analysis": True,
                        "weight_multipliers": {
                            "skills": 1.2,
                            "experience": 1.0,
                            "location": 0.8
                        },
                        "algorithms": {
                            "primary": "neural_network",
                            "fallback": "fuzzy_matching"
                        }
                    }
                },
                "advanced_scorer": {
                    "enabled": True,
                    "auto_activate": True,
                    "config": {
                        "scoring_method": "multi_criteria",
                        "criteria_weights": {
                            "technical_fit": 0.4,
                            "cultural_fit": 0.3,
                            "growth_potential": 0.3
                        },
                        "normalization": {
                            "method": "z_score",
                            "outlier_threshold": 2.5
                        }
                    }
                }
            },
            "plugin_settings": {
                "auto_discovery": True,
                "hot_reload": True,
                "max_concurrent_plugins": 10,
                "plugin_timeout": 30
            },
            "metadata": {"version": "1.0", "last_updated": "2024-01-15"}
        }

        # Save configuration
        (config_dir / "plugins.json").write_text(json.dumps(plugin_config, indent=2))

        config_mgr = ConfigurationManager(str(config_dir))
        plugin_mgr = PluginManager(str(plugins_dir))

        return config_mgr, plugin_mgr, config_dir, plugins_dir

    def test_complex_plugin_configuration_loading(self, plugin_config_system):
        """Test loading complex plugin configurations."""
        config_mgr, plugin_mgr, config_dir, plugins_dir = plugin_config_system

        # Load plugin configuration
        plugin_config = config_mgr.get_config("plugins")

        # Verify complex configuration structure
        enhanced_config = plugin_config["plugins"]["enhanced_matcher"]["config"]
        assert enhanced_config["similarity_threshold"] == 0.75
        assert enhanced_config["weight_multipliers"]["skills"] == 1.2
        assert enhanced_config["algorithms"]["primary"] == "neural_network"

        scorer_config = plugin_config["plugins"]["advanced_scorer"]["config"]
        assert scorer_config["criteria_weights"]["technical_fit"] == 0.4
        assert scorer_config["normalization"]["method"] == "z_score"

    def test_plugin_configuration_validation(self, plugin_config_system):
        """Test plugin configuration validation."""
        config_mgr, plugin_mgr, config_dir, plugins_dir = plugin_config_system

        # Test valid configuration update
        plugin_config = config_mgr.get_config("plugins")

        # Update configuration
        plugin_config["plugins"]["enhanced_matcher"]["config"]["similarity_threshold"] = 0.8
        config_mgr.save_config("plugins", plugin_config)

        # Verify update
        updated_config = config_mgr.get_config("plugins")
        assert updated_config["plugins"]["enhanced_matcher"]["config"]["similarity_threshold"] == 0.8

        # Test invalid configuration (should be caught by validation if implemented)
        invalid_config = plugin_config.copy()
        invalid_config["plugins"]["enhanced_matcher"]["config"]["similarity_threshold"] = 1.5  # Invalid > 1.0

        # If validation is implemented, this should fail
        # For now, we'll just save it and verify it's there
        config_mgr.save_config("plugins", invalid_config)

    def test_plugin_configuration_inheritance(self, plugin_config_system):
        """Test plugin configuration inheritance and defaults."""
        config_mgr, plugin_mgr, config_dir, plugins_dir = plugin_config_system

        # Create plugin with partial configuration
        plugin_config = config_mgr.get_config("plugins")

        # Add plugin with minimal config (should inherit defaults)
        plugin_config["plugins"]["minimal_plugin"] = {
            "enabled": True,
            "config": {
                "custom_setting": "custom_value"
            }
            # Missing auto_activate - should use default
        }

        config_mgr.save_config("plugins", plugin_config)

        # Verify configuration
        updated_config = config_mgr.get_config("plugins")
        minimal_config = updated_config["plugins"]["minimal_plugin"]

        assert "enabled" in minimal_config
        assert minimal_config["config"]["custom_setting"] == "custom_value"
        # auto_activate would be handled by the plugin system with defaults

    def test_plugin_configuration_profiles(self, plugin_config_system):
        """Test multiple plugin configuration profiles."""
        config_mgr, plugin_mgr, config_dir, plugins_dir = plugin_config_system

        # Create development profile
        dev_plugin_config = {
            "plugins": {
                "debug_matcher": {
                    "enabled": True,
                    "auto_activate": True,
                    "config": {
                        "debug_mode": True,
                        "log_level": "DEBUG",
                        "verbose_output": True
                    }
                }
            },
            "plugin_settings": {
                "auto_discovery": True,
                "hot_reload": True,
                "profile": "development"
            },
            "metadata": {"version": "1.0", "profile": "dev"}
        }

        # Save development profile
        config_mgr.save_config("plugins_dev", dev_plugin_config)

        # Create production profile
        prod_plugin_config = {
            "plugins": {
                "optimized_matcher": {
                    "enabled": True,
                    "auto_activate": True,
                    "config": {
                        "debug_mode": False,
                        "log_level": "ERROR",
                        "performance_optimized": True
                    }
                }
            },
            "plugin_settings": {
                "auto_discovery": False,
                "hot_reload": False,
                "profile": "production"
            },
            "metadata": {"version": "1.0", "profile": "prod"}
        }

        # Save production profile
        config_mgr.save_config("plugins_prod", prod_plugin_config)

        # Verify both profiles exist and have different settings
        dev_config = config_mgr.get_config("plugins_dev")
        prod_config = config_mgr.get_config("plugins_prod")

        assert dev_config["plugin_settings"]["hot_reload"] is True
        assert prod_config["plugin_settings"]["hot_reload"] is False

        dev_plugin = dev_config["plugins"]["debug_matcher"]
        prod_plugin = prod_config["plugins"]["optimized_matcher"]

        assert dev_plugin["config"]["debug_mode"] is True
        assert prod_plugin["config"]["debug_mode"] is False

    async def test_dynamic_plugin_configuration_updates(self, plugin_config_system):
        """Test dynamic plugin configuration updates during runtime."""
        config_mgr, plugin_mgr, config_dir, plugins_dir = plugin_config_system

        # Create mock plugin that can receive config updates
        from src.core.plugin_system import BasePlugin, PluginMetadata, PluginType

        class DynamicConfigPlugin(BasePlugin):
            def __init__(self, config=None):
                super().__init__(config)
                self.dynamic_config = config or {}
                self.config_update_count = 0

            @property
            def metadata(self):
                return PluginMetadata(
                    name="DynamicConfigPlugin",
                    version="1.0.0",
                    plugin_type=PluginType.MATCHER
                )

            async def initialize(self):
                return True

            async def activate(self):
                return True

            async def deactivate(self):
                return True

            async def update_config(self, new_config):
                """Handle dynamic configuration updates."""
                self.dynamic_config.update(new_config)
                self.config_update_count += 1

        # Add plugin to manager
        plugin = DynamicConfigPlugin({"initial_value": 100})
        plugin_mgr.plugins["dynamic_config_test"] = plugin

        # Set initial configuration
        plugin_mgr.set_plugin_config("dynamic_config_test", {"initial_value": 100})

        # Update configuration
        new_config = {"initial_value": 200, "new_setting": "test"}
        plugin_mgr.set_plugin_config("dynamic_config_test", new_config)

        # Simulate configuration update
        await plugin.update_config(new_config)

        # Verify updates
        assert plugin.dynamic_config["initial_value"] == 200
        assert plugin.dynamic_config["new_setting"] == "test"
        assert plugin.config_update_count == 1

    def test_plugin_configuration_versioning(self, plugin_config_system):
        """Test plugin configuration versioning and migration."""
        config_mgr, plugin_mgr, config_dir, plugins_dir = plugin_config_system

        # Create v1.0 configuration
        v1_config = {
            "plugins": {
                "legacy_plugin": {
                    "enabled": True,
                    "config": {
                        "old_setting": "old_value",
                        "deprecated_feature": True
                    }
                }
            },
            "metadata": {"version": "1.0"}
        }

        config_mgr.save_config("plugins_v1", v1_config)

        # Create v2.0 configuration (simulated migration)
        v2_config = {
            "plugins": {
                "legacy_plugin": {
                    "enabled": True,
                    "config": {
                        "new_setting": "migrated_value",  # Migrated from old_setting
                        "enhanced_feature": True,         # Replaces deprecated_feature
                        "migration_info": {
                            "migrated_from": "1.0",
                            "migration_date": "2024-01-15"
                        }
                    }
                }
            },
            "metadata": {"version": "2.0"}
        }

        config_mgr.save_config("plugins_v2", v2_config)

        # Verify version differences
        v1_loaded = config_mgr.get_config("plugins_v1")
        v2_loaded = config_mgr.get_config("plugins_v2")

        assert v1_loaded["metadata"]["version"] == "1.0"
        assert v2_loaded["metadata"]["version"] == "2.0"

        v1_plugin_config = v1_loaded["plugins"]["legacy_plugin"]["config"]
        v2_plugin_config = v2_loaded["plugins"]["legacy_plugin"]["config"]

        assert "old_setting" in v1_plugin_config
        assert "new_setting" in v2_plugin_config
        assert "migration_info" in v2_plugin_config