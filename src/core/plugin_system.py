"""
Plugin Architecture Framework for Resume Matcher

This module provides a comprehensive plugin system that allows for dynamic
extension of the Resume Matcher functionality without modifying core code.

Features:
- Plugin discovery and loading system
- Event-driven plugin communication
- Plugin lifecycle management
- Configuration-driven plugin activation
- Plugin dependency management
- Hot-reloading capabilities
"""

import os
import sys
import importlib
import inspect
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Type, Callable
from pathlib import Path
from datetime import datetime
import asyncio
from enum import Enum

from src.utils.logger import get_logger, StatusReporter

logger = get_logger(__name__, "system")
status = StatusReporter(__name__, "system")

class PluginType(str, Enum):
    """Types of plugins supported by the system."""
    MATCHER = "matcher"           # Custom matching algorithms
    SCORER = "scorer"            # Custom scoring functions
    FILTER = "filter"            # Custom filtering logic
    TRANSFORMER = "transformer"   # Data transformation plugins
    VALIDATOR = "validator"       # Custom validation plugins
    INTEGRATION = "integration"   # External system integrations
    UI_COMPONENT = "ui_component" # Custom UI components
    WORKFLOW = "workflow"        # Custom workflow handlers

class PluginStatus(str, Enum):
    """Plugin operational states."""
    DISCOVERED = "discovered"
    LOADING = "loading"
    LOADED = "loaded"
    ACTIVE = "active"
    ERROR = "error"
    DISABLED = "disabled"

class PluginEvent(str, Enum):
    """Events in the plugin system."""
    PLUGIN_LOADED = "plugin_loaded"
    PLUGIN_ACTIVATED = "plugin_activated"
    PLUGIN_DEACTIVATED = "plugin_deactivated"
    PLUGIN_ERROR = "plugin_error"
    SYSTEM_STARTUP = "system_startup"
    SYSTEM_SHUTDOWN = "system_shutdown"

class PluginMetadata:
    """Metadata container for plugin information."""

    def __init__(self,
                 name: str,
                 version: str,
                 plugin_type: PluginType,
                 description: str = "",
                 author: str = "",
                 dependencies: Optional[List[str]] = None,
                 config_schema: Optional[Dict[str, Any]] = None):
        self.name = name
        self.version = version
        self.plugin_type = plugin_type
        self.description = description
        self.author = author
        self.dependencies = dependencies or []
        self.config_schema = config_schema or {}
        self.created_at = datetime.now()

class BasePlugin(ABC):
    """
    Abstract base class for all plugins in the Resume Matcher system.

    All plugins must inherit from this class and implement the required methods.
    """

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.status = PluginStatus.DISCOVERED
        self.error_message = None

    @property
    @abstractmethod
    def metadata(self) -> PluginMetadata:
        """Return plugin metadata."""
        pass

    @abstractmethod
    async def initialize(self) -> bool:
        """
        Initialize the plugin. Called when the plugin is loaded.

        Returns:
            bool: True if initialization successful, False otherwise
        """
        pass

    @abstractmethod
    async def activate(self) -> bool:
        """
        Activate the plugin. Called when the plugin should start operating.

        Returns:
            bool: True if activation successful, False otherwise
        """
        pass

    @abstractmethod
    async def deactivate(self) -> bool:
        """
        Deactivate the plugin. Called when the plugin should stop operating.

        Returns:
            bool: True if deactivation successful, False otherwise
        """
        pass

    async def cleanup(self) -> bool:
        """
        Clean up plugin resources. Called before plugin is unloaded.

        Returns:
            bool: True if cleanup successful, False otherwise
        """
        return True

    def validate_config(self, config: Dict[str, Any]) -> bool:
        """
        Validate plugin configuration against schema.

        Args:
            config: Configuration to validate

        Returns:
            bool: True if valid, False otherwise
        """
        # Basic validation - can be overridden by plugins
        schema = self.metadata.config_schema
        if not schema:
            return True

        for required_field in schema.get('required', []):
            if required_field not in config:
                logger.error(f"Missing required config field: {required_field}")
                return False

        return True

class PluginManager:
    """
    Central manager for the plugin system.

    Handles plugin discovery, loading, lifecycle management, and communication.
    """

    def __init__(self, plugins_dir: str = "plugins"):
        self.plugins_dir = Path(plugins_dir)
        self.plugins: Dict[str, BasePlugin] = {}
        self.plugin_configs: Dict[str, Dict[str, Any]] = {}
        self.event_listeners: Dict[PluginEvent, List[Callable]] = {}
        self.dependency_graph: Dict[str, List[str]] = {}

        # Ensure plugins directory exists
        self.plugins_dir.mkdir(exist_ok=True)

        # Add plugins directory to Python path
        if str(self.plugins_dir) not in sys.path:
            sys.path.insert(0, str(self.plugins_dir))

        logger.info(f"PluginManager initialized with directory: {self.plugins_dir}")

    async def discover_plugins(self) -> List[str]:
        """
        Discover available plugins in the plugins directory.

        Returns:
            List[str]: Names of discovered plugins
        """
        discovered = []

        if not self.plugins_dir.exists():
            logger.warning(f"Plugins directory does not exist: {self.plugins_dir}")
            return discovered

        for plugin_path in self.plugins_dir.iterdir():
            if plugin_path.is_dir() and not plugin_path.name.startswith('_'):
                # Check for plugin.py or __init__.py
                plugin_file = plugin_path / "plugin.py"
                init_file = plugin_path / "__init__.py"

                if plugin_file.exists() or init_file.exists():
                    discovered.append(plugin_path.name)
                    logger.debug(f"Discovered plugin: {plugin_path.name}")

        status.info(f"Discovered {len(discovered)} plugins: {', '.join(discovered)}")
        return discovered

    async def load_plugin(self, plugin_name: str) -> bool:
        """
        Load a specific plugin.

        Args:
            plugin_name: Name of the plugin to load

        Returns:
            bool: True if loaded successfully, False otherwise
        """
        try:
            # Import the plugin module
            module_name = f"{plugin_name}.plugin"
            if module_name in sys.modules:
                # Reload if already imported
                importlib.reload(sys.modules[module_name])

            module = importlib.import_module(module_name)

            # Find the plugin class (should inherit from BasePlugin)
            plugin_class = None
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if (issubclass(obj, BasePlugin) and
                    obj != BasePlugin and
                    hasattr(obj, 'metadata')):
                    plugin_class = obj
                    break

            if not plugin_class:
                logger.error(f"No valid plugin class found in {module_name}")
                return False

            # Get plugin configuration
            config = self.plugin_configs.get(plugin_name, {})

            # Create plugin instance
            plugin_instance = plugin_class(config)

            # Validate configuration
            if not plugin_instance.validate_config(config):
                logger.error(f"Invalid configuration for plugin: {plugin_name}")
                return False

            # Initialize the plugin
            if await plugin_instance.initialize():
                plugin_instance.status = PluginStatus.LOADED
                self.plugins[plugin_name] = plugin_instance

                # Build dependency graph
                dependencies = plugin_instance.metadata.dependencies
                self.dependency_graph[plugin_name] = dependencies

                await self.emit_event(PluginEvent.PLUGIN_LOADED, {
                    'plugin_name': plugin_name,
                    'metadata': plugin_instance.metadata
                })

                logger.info(f"Successfully loaded plugin: {plugin_name}")
                return True
            else:
                logger.error(f"Failed to initialize plugin: {plugin_name}")
                return False

        except Exception as e:
            logger.error(f"Error loading plugin {plugin_name}: {str(e)}")
            return False

    async def activate_plugin(self, plugin_name: str) -> bool:
        """
        Activate a loaded plugin.

        Args:
            plugin_name: Name of the plugin to activate

        Returns:
            bool: True if activated successfully, False otherwise
        """
        if plugin_name not in self.plugins:
            logger.error(f"Plugin not loaded: {plugin_name}")
            return False

        plugin = self.plugins[plugin_name]

        # Check dependencies
        for dependency in self.dependency_graph.get(plugin_name, []):
            if dependency not in self.plugins:
                logger.error(f"Missing dependency {dependency} for plugin {plugin_name}")
                return False
            if self.plugins[dependency].status != PluginStatus.ACTIVE:
                logger.error(f"Dependency {dependency} not active for plugin {plugin_name}")
                return False

        try:
            if await plugin.activate():
                plugin.status = PluginStatus.ACTIVE
                await self.emit_event(PluginEvent.PLUGIN_ACTIVATED, {
                    'plugin_name': plugin_name
                })
                logger.info(f"Successfully activated plugin: {plugin_name}")
                return True
            else:
                logger.error(f"Failed to activate plugin: {plugin_name}")
                return False

        except Exception as e:
            logger.error(f"Error activating plugin {plugin_name}: {str(e)}")
            plugin.status = PluginStatus.ERROR
            plugin.error_message = str(e)
            return False

    async def deactivate_plugin(self, plugin_name: str) -> bool:
        """
        Deactivate an active plugin.

        Args:
            plugin_name: Name of the plugin to deactivate

        Returns:
            bool: True if deactivated successfully, False otherwise
        """
        if plugin_name not in self.plugins:
            logger.error(f"Plugin not found: {plugin_name}")
            return False

        plugin = self.plugins[plugin_name]

        try:
            if await plugin.deactivate():
                plugin.status = PluginStatus.LOADED
                await self.emit_event(PluginEvent.PLUGIN_DEACTIVATED, {
                    'plugin_name': plugin_name
                })
                logger.info(f"Successfully deactivated plugin: {plugin_name}")
                return True
            else:
                logger.error(f"Failed to deactivate plugin: {plugin_name}")
                return False

        except Exception as e:
            logger.error(f"Error deactivating plugin {plugin_name}: {str(e)}")
            return False

    async def unload_plugin(self, plugin_name: str) -> bool:
        """
        Unload a plugin completely.

        Args:
            plugin_name: Name of the plugin to unload

        Returns:
            bool: True if unloaded successfully, False otherwise
        """
        if plugin_name not in self.plugins:
            logger.error(f"Plugin not found: {plugin_name}")
            return False

        plugin = self.plugins[plugin_name]

        try:
            # Deactivate first if active
            if plugin.status == PluginStatus.ACTIVE:
                await self.deactivate_plugin(plugin_name)

            # Cleanup resources
            await plugin.cleanup()

            # Remove from manager
            del self.plugins[plugin_name]
            if plugin_name in self.dependency_graph:
                del self.dependency_graph[plugin_name]

            logger.info(f"Successfully unloaded plugin: {plugin_name}")
            return True

        except Exception as e:
            logger.error(f"Error unloading plugin {plugin_name}: {str(e)}")
            return False

    async def load_all_plugins(self) -> Dict[str, bool]:
        """
        Discover and load all available plugins.

        Returns:
            Dict[str, bool]: Results of loading each plugin
        """
        discovered = await self.discover_plugins()
        results = {}

        for plugin_name in discovered:
            results[plugin_name] = await self.load_plugin(plugin_name)

        return results

    async def activate_all_plugins(self) -> Dict[str, bool]:
        """
        Activate all loaded plugins in dependency order.

        Returns:
            Dict[str, bool]: Results of activating each plugin
        """
        results = {}

        # Sort plugins by dependencies (topological sort)
        sorted_plugins = self._topological_sort()

        for plugin_name in sorted_plugins:
            if plugin_name in self.plugins:
                results[plugin_name] = await self.activate_plugin(plugin_name)

        return results

    def _topological_sort(self) -> List[str]:
        """
        Sort plugins by dependencies using topological sort.

        Returns:
            List[str]: Plugins in dependency order
        """
        # Simple topological sort implementation
        visited = set()
        result = []

        def visit(plugin_name: str):
            if plugin_name in visited:
                return
            visited.add(plugin_name)

            for dependency in self.dependency_graph.get(plugin_name, []):
                if dependency in self.dependency_graph:
                    visit(dependency)

            result.append(plugin_name)

        for plugin_name in self.dependency_graph:
            visit(plugin_name)

        return result

    def get_plugins_by_type(self, plugin_type: PluginType) -> List[BasePlugin]:
        """
        Get all active plugins of a specific type.

        Args:
            plugin_type: Type of plugins to retrieve

        Returns:
            List[BasePlugin]: Active plugins of the specified type
        """
        return [
            plugin for plugin in self.plugins.values()
            if (plugin.status == PluginStatus.ACTIVE and
                plugin.metadata.plugin_type == plugin_type)
        ]

    def get_plugin_info(self) -> Dict[str, Dict[str, Any]]:
        """
        Get information about all plugins.

        Returns:
            Dict[str, Dict[str, Any]]: Plugin information
        """
        info = {}

        for name, plugin in self.plugins.items():
            metadata = plugin.metadata
            info[name] = {
                'status': plugin.status.value,
                'type': metadata.plugin_type.value,
                'version': metadata.version,
                'description': metadata.description,
                'author': metadata.author,
                'dependencies': metadata.dependencies,
                'error_message': plugin.error_message,
                'created_at': metadata.created_at.isoformat()
            }

        return info

    async def emit_event(self, event: PluginEvent, data: Dict[str, Any]):
        """
        Emit an event to all registered listeners.

        Args:
            event: Event type to emit
            data: Event data
        """
        listeners = self.event_listeners.get(event, [])

        for listener in listeners:
            try:
                if asyncio.iscoroutinefunction(listener):
                    await listener(event, data)
                else:
                    listener(event, data)
            except Exception as e:
                logger.error(f"Error in event listener for {event}: {str(e)}")

    def register_event_listener(self, event: PluginEvent, listener: Callable):
        """
        Register an event listener.

        Args:
            event: Event type to listen for
            listener: Callback function
        """
        if event not in self.event_listeners:
            self.event_listeners[event] = []
        self.event_listeners[event].append(listener)

    def set_plugin_config(self, plugin_name: str, config: Dict[str, Any]):
        """
        Set configuration for a plugin.

        Args:
            plugin_name: Name of the plugin
            config: Configuration dictionary
        """
        self.plugin_configs[plugin_name] = config

# Global plugin manager instance
_plugin_manager = None

def get_plugin_manager() -> PluginManager:
    """Get the global plugin manager instance."""
    global _plugin_manager
    if _plugin_manager is None:
        _plugin_manager = PluginManager()
    return _plugin_manager