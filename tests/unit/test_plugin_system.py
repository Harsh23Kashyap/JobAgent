"""
Unit Tests for Plugin System

This module contains comprehensive unit tests for the plugin system,
including plugin loading, lifecycle management, and event handling.
"""

import pytest
import asyncio
import tempfile
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch, MagicMock

from src.core.plugin_system import (
    PluginManager, BasePlugin, PluginMetadata, PluginType, PluginStatus,
    PluginEvent, get_plugin_manager
)
from src.core.plugin_types import MatcherPlugin
from tests.conftest import AsyncTestCase


# Mock plugin classes for testing
class MockPlugin(BasePlugin):
    """Mock plugin for testing."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="MockPlugin",
            version="1.0.0",
            plugin_type=PluginType.MATCHER,
            description="Mock plugin for testing"
        )

    async def initialize(self) -> bool:
        return True

    async def activate(self) -> bool:
        return True

    async def deactivate(self) -> bool:
        return True


class FailingMockPlugin(BasePlugin):
    """Mock plugin that fails for testing error scenarios."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="FailingMockPlugin",
            version="1.0.0",
            plugin_type=PluginType.FILTER,
            description="Failing mock plugin for testing"
        )

    async def initialize(self) -> bool:
        return False

    async def activate(self) -> bool:
        raise Exception("Activation failed")

    async def deactivate(self) -> bool:
        return True


class TestPluginMetadata:
    """Test cases for PluginMetadata class."""

    def test_initialization(self):
        """Test PluginMetadata initialization."""
        metadata = PluginMetadata(
            name="TestPlugin",
            version="1.0.0",
            plugin_type=PluginType.MATCHER,
            description="Test plugin",
            author="Test Author",
            dependencies=["dep1", "dep2"],
            config_schema={"required": ["field1"]}
        )

        assert metadata.name == "TestPlugin"
        assert metadata.version == "1.0.0"
        assert metadata.plugin_type == PluginType.MATCHER
        assert metadata.description == "Test plugin"
        assert metadata.author == "Test Author"
        assert metadata.dependencies == ["dep1", "dep2"]
        assert metadata.config_schema == {"required": ["field1"]}
        assert metadata.created_at is not None

    def test_default_values(self):
        """Test PluginMetadata default values."""
        metadata = PluginMetadata(
            name="TestPlugin",
            version="1.0.0",
            plugin_type=PluginType.SCORER
        )

        assert metadata.description == ""
        assert metadata.author == ""
        assert metadata.dependencies == []
        assert metadata.config_schema == {}


class TestBasePlugin(AsyncTestCase):
    """Test cases for BasePlugin class."""

    def test_initialization(self):
        """Test BasePlugin initialization."""
        config = {"setting1": "value1", "setting2": 123}
        plugin = MockPlugin(config)

        assert plugin.config == config
        assert plugin.status == PluginStatus.DISCOVERED
        assert plugin.error_message is None

    def test_initialization_no_config(self):
        """Test BasePlugin initialization without config."""
        plugin = MockPlugin()

        assert plugin.config == {}

    async def test_cleanup_default(self):
        """Test default cleanup method."""
        plugin = MockPlugin()
        result = await plugin.cleanup()

        assert result is True

    def test_validate_config_no_schema(self):
        """Test config validation when no schema is defined."""
        plugin = MockPlugin()
        result = plugin.validate_config({"any": "config"})

        assert result is True

    def test_validate_config_with_schema(self):
        """Test config validation with schema."""
        # Create plugin with config schema
        plugin = MockPlugin()
        plugin.metadata.config_schema = {
            "required": ["required_field"],
            "optional": ["optional_field"]
        }

        # Test valid config
        valid_config = {"required_field": "value"}
        assert plugin.validate_config(valid_config) is True

        # Test invalid config (missing required field)
        invalid_config = {"optional_field": "value"}
        assert plugin.validate_config(invalid_config) is False


class TestPluginManager(AsyncTestCase):
    """Test cases for PluginManager class."""

    def test_initialization(self, temp_dir):
        """Test PluginManager initialization."""
        plugins_dir = temp_dir / "plugins"
        manager = PluginManager(str(plugins_dir))

        assert manager.plugins_dir == plugins_dir
        assert plugins_dir.exists()
        assert isinstance(manager.plugins, dict)
        assert isinstance(manager.plugin_configs, dict)
        assert isinstance(manager.event_listeners, dict)
        assert isinstance(manager.dependency_graph, dict)

    async def test_discover_plugins_empty_directory(self, temp_dir):
        """Test plugin discovery in empty directory."""
        plugins_dir = temp_dir / "plugins"
        manager = PluginManager(str(plugins_dir))

        discovered = await manager.discover_plugins()

        assert discovered == []

    async def test_discover_plugins_with_plugins(self, temp_dir):
        """Test plugin discovery with actual plugins."""
        plugins_dir = temp_dir / "plugins"
        manager = PluginManager(str(plugins_dir))

        # Create mock plugin directories
        plugin1_dir = plugins_dir / "plugin1"
        plugin1_dir.mkdir(parents=True)
        (plugin1_dir / "plugin.py").write_text("# Mock plugin file")

        plugin2_dir = plugins_dir / "plugin2"
        plugin2_dir.mkdir(parents=True)
        (plugin2_dir / "__init__.py").write_text("# Mock plugin init")

        # Create directory without plugin files (should be ignored)
        (plugins_dir / "not_a_plugin").mkdir()

        discovered = await manager.discover_plugins()

        assert set(discovered) == {"plugin1", "plugin2"}

    async def test_discover_plugins_nonexistent_directory(self, temp_dir):
        """Test plugin discovery with non-existent directory."""
        nonexistent_dir = temp_dir / "nonexistent"
        manager = PluginManager(str(nonexistent_dir))

        discovered = await manager.discover_plugins()

        assert discovered == []

    @patch('importlib.import_module')
    @patch('inspect.getmembers')
    async def test_load_plugin_success(self, mock_getmembers, mock_import, temp_dir):
        """Test successful plugin loading."""
        manager = PluginManager(str(temp_dir))

        # Mock module import
        mock_module = MagicMock()
        mock_import.return_value = mock_module

        # Mock plugin class discovery
        mock_getmembers.return_value = [("MockPlugin", MockPlugin)]

        result = await manager.load_plugin("test_plugin")

        assert result is True
        assert "test_plugin" in manager.plugins
        assert isinstance(manager.plugins["test_plugin"], MockPlugin)
        assert manager.plugins["test_plugin"].status == PluginStatus.LOADED

    @patch('importlib.import_module')
    async def test_load_plugin_import_error(self, mock_import, temp_dir):
        """Test plugin loading with import error."""
        manager = PluginManager(str(temp_dir))

        # Mock import error
        mock_import.side_effect = ImportError("Module not found")

        result = await manager.load_plugin("nonexistent_plugin")

        assert result is False
        assert "nonexistent_plugin" not in manager.plugins

    @patch('importlib.import_module')
    @patch('inspect.getmembers')
    async def test_load_plugin_no_plugin_class(self, mock_getmembers, mock_import, temp_dir):
        """Test plugin loading when no valid plugin class is found."""
        manager = PluginManager(str(temp_dir))

        # Mock module import
        mock_module = MagicMock()
        mock_import.return_value = mock_module

        # Mock no plugin classes found
        mock_getmembers.return_value = [("SomeClass", object)]

        result = await manager.load_plugin("invalid_plugin")

        assert result is False
        assert "invalid_plugin" not in manager.plugins

    @patch('importlib.import_module')
    @patch('inspect.getmembers')
    async def test_load_plugin_initialization_failure(self, mock_getmembers, mock_import, temp_dir):
        """Test plugin loading when initialization fails."""
        manager = PluginManager(str(temp_dir))

        # Mock module import
        mock_module = MagicMock()
        mock_import.return_value = mock_module

        # Mock plugin class discovery
        mock_getmembers.return_value = [("FailingMockPlugin", FailingMockPlugin)]

        result = await manager.load_plugin("failing_plugin")

        assert result is False
        assert "failing_plugin" not in manager.plugins

    async def test_activate_plugin_success(self, temp_dir):
        """Test successful plugin activation."""
        manager = PluginManager(str(temp_dir))

        # Manually add a loaded plugin
        plugin = MockPlugin()
        plugin.status = PluginStatus.LOADED
        manager.plugins["test_plugin"] = plugin
        manager.dependency_graph["test_plugin"] = []

        result = await manager.activate_plugin("test_plugin")

        assert result is True
        assert plugin.status == PluginStatus.ACTIVE

    async def test_activate_plugin_not_loaded(self, temp_dir):
        """Test plugin activation when plugin is not loaded."""
        manager = PluginManager(str(temp_dir))

        result = await manager.activate_plugin("nonexistent_plugin")

        assert result is False

    async def test_activate_plugin_missing_dependency(self, temp_dir):
        """Test plugin activation with missing dependency."""
        manager = PluginManager(str(temp_dir))

        # Add plugin with dependency
        plugin = MockPlugin()
        plugin.status = PluginStatus.LOADED
        manager.plugins["test_plugin"] = plugin
        manager.dependency_graph["test_plugin"] = ["missing_dependency"]

        result = await manager.activate_plugin("test_plugin")

        assert result is False
        assert plugin.status == PluginStatus.LOADED  # Should remain loaded

    async def test_activate_plugin_inactive_dependency(self, temp_dir):
        """Test plugin activation with inactive dependency."""
        manager = PluginManager(str(temp_dir))

        # Add dependency plugin (loaded but not active)
        dep_plugin = MockPlugin()
        dep_plugin.status = PluginStatus.LOADED
        manager.plugins["dependency"] = dep_plugin
        manager.dependency_graph["dependency"] = []

        # Add main plugin with dependency
        plugin = MockPlugin()
        plugin.status = PluginStatus.LOADED
        manager.plugins["test_plugin"] = plugin
        manager.dependency_graph["test_plugin"] = ["dependency"]

        result = await manager.activate_plugin("test_plugin")

        assert result is False

    async def test_activate_plugin_failure(self, temp_dir):
        """Test plugin activation failure."""
        manager = PluginManager(str(temp_dir))

        # Add failing plugin
        plugin = FailingMockPlugin()
        plugin.status = PluginStatus.LOADED
        manager.plugins["failing_plugin"] = plugin
        manager.dependency_graph["failing_plugin"] = []

        result = await manager.activate_plugin("failing_plugin")

        assert result is False
        assert plugin.status == PluginStatus.ERROR

    async def test_deactivate_plugin_success(self, temp_dir):
        """Test successful plugin deactivation."""
        manager = PluginManager(str(temp_dir))

        # Add active plugin
        plugin = MockPlugin()
        plugin.status = PluginStatus.ACTIVE
        manager.plugins["test_plugin"] = plugin

        result = await manager.deactivate_plugin("test_plugin")

        assert result is True
        assert plugin.status == PluginStatus.LOADED

    async def test_deactivate_plugin_not_found(self, temp_dir):
        """Test plugin deactivation when plugin is not found."""
        manager = PluginManager(str(temp_dir))

        result = await manager.deactivate_plugin("nonexistent_plugin")

        assert result is False

    async def test_unload_plugin_success(self, temp_dir):
        """Test successful plugin unloading."""
        manager = PluginManager(str(temp_dir))

        # Add plugin
        plugin = MockPlugin()
        plugin.status = PluginStatus.LOADED
        manager.plugins["test_plugin"] = plugin
        manager.dependency_graph["test_plugin"] = []

        result = await manager.unload_plugin("test_plugin")

        assert result is True
        assert "test_plugin" not in manager.plugins
        assert "test_plugin" not in manager.dependency_graph

    async def test_unload_active_plugin(self, temp_dir):
        """Test unloading active plugin (should deactivate first)."""
        manager = PluginManager(str(temp_dir))

        # Add active plugin
        plugin = MockPlugin()
        plugin.status = PluginStatus.ACTIVE
        manager.plugins["test_plugin"] = plugin
        manager.dependency_graph["test_plugin"] = []

        result = await manager.unload_plugin("test_plugin")

        assert result is True
        assert "test_plugin" not in manager.plugins

    def test_get_plugins_by_type(self, temp_dir):
        """Test retrieving plugins by type."""
        manager = PluginManager(str(temp_dir))

        # Add plugins of different types
        matcher_plugin = MockPlugin()
        matcher_plugin.status = PluginStatus.ACTIVE
        manager.plugins["matcher"] = matcher_plugin

        filter_plugin = FailingMockPlugin()
        filter_plugin.status = PluginStatus.ACTIVE
        manager.plugins["filter"] = filter_plugin

        # Add inactive plugin (should not be returned)
        inactive_plugin = MockPlugin()
        inactive_plugin.status = PluginStatus.LOADED
        manager.plugins["inactive"] = inactive_plugin

        # Test getting matcher plugins
        matcher_plugins = manager.get_plugins_by_type(PluginType.MATCHER)
        assert len(matcher_plugins) == 1
        assert matcher_plugins[0] is matcher_plugin

        # Test getting filter plugins
        filter_plugins = manager.get_plugins_by_type(PluginType.FILTER)
        assert len(filter_plugins) == 1
        assert filter_plugins[0] is filter_plugin

        # Test getting non-existent type
        scorer_plugins = manager.get_plugins_by_type(PluginType.SCORER)
        assert len(scorer_plugins) == 0

    def test_get_plugin_info(self, temp_dir):
        """Test getting plugin information."""
        manager = PluginManager(str(temp_dir))

        # Add plugin
        plugin = MockPlugin()
        plugin.status = PluginStatus.ACTIVE
        manager.plugins["test_plugin"] = plugin

        info = manager.get_plugin_info()

        assert "test_plugin" in info
        plugin_info = info["test_plugin"]
        assert plugin_info["status"] == "active"
        assert plugin_info["type"] == "matcher"
        assert plugin_info["version"] == "1.0.0"
        assert plugin_info["description"] == "Mock plugin for testing"

    async def test_emit_event(self, temp_dir):
        """Test event emission."""
        manager = PluginManager(str(temp_dir))

        # Add event listener
        listener_called = False
        event_data = None

        def event_listener(event, data):
            nonlocal listener_called, event_data
            listener_called = True
            event_data = data

        manager.register_event_listener(PluginEvent.PLUGIN_LOADED, event_listener)

        # Emit event
        test_data = {"plugin_name": "test_plugin"}
        await manager.emit_event(PluginEvent.PLUGIN_LOADED, test_data)

        assert listener_called is True
        assert event_data == test_data

    async def test_emit_event_async_listener(self, temp_dir):
        """Test event emission with async listener."""
        manager = PluginManager(str(temp_dir))

        # Add async event listener
        listener_called = False

        async def async_event_listener(event, data):
            nonlocal listener_called
            listener_called = True

        manager.register_event_listener(PluginEvent.PLUGIN_ACTIVATED, async_event_listener)

        # Emit event
        await manager.emit_event(PluginEvent.PLUGIN_ACTIVATED, {"test": "data"})

        assert listener_called is True

    async def test_emit_event_listener_error(self, temp_dir):
        """Test event emission when listener raises error."""
        manager = PluginManager(str(temp_dir))

        # Add failing event listener
        def failing_listener(event, data):
            raise Exception("Listener failed")

        manager.register_event_listener(PluginEvent.PLUGIN_ERROR, failing_listener)

        # Emit event (should not raise exception)
        await manager.emit_event(PluginEvent.PLUGIN_ERROR, {"test": "data"})

    def test_set_plugin_config(self, temp_dir):
        """Test setting plugin configuration."""
        manager = PluginManager(str(temp_dir))

        config = {"setting1": "value1", "setting2": 123}
        manager.set_plugin_config("test_plugin", config)

        assert manager.plugin_configs["test_plugin"] == config

    def test_topological_sort_simple(self, temp_dir):
        """Test topological sorting of plugins by dependencies."""
        manager = PluginManager(str(temp_dir))

        # Set up dependency graph: A -> B -> C
        manager.dependency_graph = {
            "plugin_a": ["plugin_b"],
            "plugin_b": ["plugin_c"],
            "plugin_c": []
        }

        sorted_plugins = manager._topological_sort()

        # plugin_c should come before plugin_b, which should come before plugin_a
        assert sorted_plugins.index("plugin_c") < sorted_plugins.index("plugin_b")
        assert sorted_plugins.index("plugin_b") < sorted_plugins.index("plugin_a")

    def test_topological_sort_complex(self, temp_dir):
        """Test topological sorting with complex dependencies."""
        manager = PluginManager(str(temp_dir))

        # Set up complex dependency graph
        manager.dependency_graph = {
            "plugin_a": ["plugin_b", "plugin_c"],
            "plugin_b": ["plugin_d"],
            "plugin_c": ["plugin_d"],
            "plugin_d": []
        }

        sorted_plugins = manager._topological_sort()

        # plugin_d should be first
        assert sorted_plugins[0] == "plugin_d"
        # plugin_a should be last
        assert sorted_plugins[-1] == "plugin_a"


class TestGlobalPluginManager:
    """Test cases for global plugin manager instance."""

    def test_get_plugin_manager_singleton(self):
        """Test that get_plugin_manager returns singleton instance."""
        mgr1 = get_plugin_manager()
        mgr2 = get_plugin_manager()

        assert mgr1 is mgr2
        assert isinstance(mgr1, PluginManager)

    @patch('src.core.plugin_system._plugin_manager', None)
    def test_get_plugin_manager_creates_new_instance(self):
        """Test that get_plugin_manager creates new instance when none exists."""
        mgr = get_plugin_manager()

        assert isinstance(mgr, PluginManager)


class TestPluginTypes:
    """Test cases for plugin type enums and constants."""

    def test_plugin_type_values(self):
        """Test PluginType enum values."""
        assert PluginType.MATCHER == "matcher"
        assert PluginType.SCORER == "scorer"
        assert PluginType.FILTER == "filter"
        assert PluginType.TRANSFORMER == "transformer"
        assert PluginType.VALIDATOR == "validator"
        assert PluginType.INTEGRATION == "integration"
        assert PluginType.UI_COMPONENT == "ui_component"
        assert PluginType.WORKFLOW == "workflow"

    def test_plugin_status_values(self):
        """Test PluginStatus enum values."""
        assert PluginStatus.DISCOVERED == "discovered"
        assert PluginStatus.LOADING == "loading"
        assert PluginStatus.LOADED == "loaded"
        assert PluginStatus.ACTIVE == "active"
        assert PluginStatus.ERROR == "error"
        assert PluginStatus.DISABLED == "disabled"

    def test_plugin_event_values(self):
        """Test PluginEvent enum values."""
        assert PluginEvent.PLUGIN_LOADED == "plugin_loaded"
        assert PluginEvent.PLUGIN_ACTIVATED == "plugin_activated"
        assert PluginEvent.PLUGIN_DEACTIVATED == "plugin_deactivated"
        assert PluginEvent.PLUGIN_ERROR == "plugin_error"
        assert PluginEvent.SYSTEM_STARTUP == "system_startup"
        assert PluginEvent.SYSTEM_SHUTDOWN == "system_shutdown"


# Performance tests
@pytest.mark.performance
class TestPluginManagerPerformance(AsyncTestCase):
    """Performance tests for PluginManager."""

    async def test_plugin_loading_performance(self, temp_dir):
        """Test plugin loading performance with multiple plugins."""
        import time

        manager = PluginManager(str(temp_dir))

        # Create multiple mock plugins
        plugins_to_load = []
        for i in range(10):
            plugin_name = f"plugin_{i}"
            plugin = MockPlugin()
            plugin.status = PluginStatus.LOADED
            manager.plugins[plugin_name] = plugin
            manager.dependency_graph[plugin_name] = []
            plugins_to_load.append(plugin_name)

        start_time = time.time()

        # Activate all plugins
        for plugin_name in plugins_to_load:
            await manager.activate_plugin(plugin_name)

        end_time = time.time()
        total_time = end_time - start_time

        # Should activate 10 plugins in less than 1 second
        assert total_time < 1.0, f"Plugin activation too slow: {total_time:.3f}s"

    async def test_event_emission_performance(self, temp_dir):
        """Test event emission performance with multiple listeners."""
        import time

        manager = PluginManager(str(temp_dir))

        # Add multiple listeners
        for i in range(20):
            def listener(event, data, i=i):
                pass  # Simple listener

            manager.register_event_listener(PluginEvent.PLUGIN_LOADED, listener)

        start_time = time.time()

        # Emit events multiple times
        for _ in range(100):
            await manager.emit_event(PluginEvent.PLUGIN_LOADED, {"test": "data"})

        end_time = time.time()
        total_time = end_time - start_time

        # Should emit 100 events to 20 listeners in less than 1 second
        assert total_time < 1.0, f"Event emission too slow: {total_time:.3f}s"