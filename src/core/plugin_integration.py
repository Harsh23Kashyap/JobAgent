"""
Plugin Manager Integration

This module integrates the plugin system with the main Resume Matcher application,
providing configuration loading and lifecycle management.
"""

import json
from typing import Dict, Any, Optional
from pathlib import Path

from src.core.plugin_system import get_plugin_manager, PluginEvent
from src.data.config_manager import get_config_manager
from src.utils.logger import get_logger, StatusReporter

logger = get_logger(__name__, "system")
status = StatusReporter(__name__, "system")


class PluginManagerIntegration:
    """
    Integration layer between the plugin system and the main application.

    Handles configuration loading, plugin lifecycle management, and
    integration with the existing configuration system.
    """

    def __init__(self):
        self.plugin_manager = get_plugin_manager()
        self.config_manager = get_config_manager()
        self._setup_event_listeners()

    def _setup_event_listeners(self):
        """Setup event listeners for plugin lifecycle events."""
        self.plugin_manager.register_event_listener(
            PluginEvent.PLUGIN_LOADED,
            self._on_plugin_loaded
        )
        self.plugin_manager.register_event_listener(
            PluginEvent.PLUGIN_ACTIVATED,
            self._on_plugin_activated
        )
        self.plugin_manager.register_event_listener(
            PluginEvent.PLUGIN_ERROR,
            self._on_plugin_error
        )

    async def _on_plugin_loaded(self, event: PluginEvent, data: Dict[str, Any]):
        """Handle plugin loaded event."""
        plugin_name = data.get('plugin_name')
        metadata = data.get('metadata')
        logger.info(f"Plugin loaded: {plugin_name} v{metadata.version}")

    async def _on_plugin_activated(self, event: PluginEvent, data: Dict[str, Any]):
        """Handle plugin activated event."""
        plugin_name = data.get('plugin_name')
        status.success(f"Plugin activated: {plugin_name}")

    async def _on_plugin_error(self, event: PluginEvent, data: Dict[str, Any]):
        """Handle plugin error event."""
        plugin_name = data.get('plugin_name')
        error_message = data.get('error_message', 'Unknown error')
        status.error(f"Plugin error in {plugin_name}: {error_message}")

    async def initialize_plugins(self) -> Dict[str, bool]:
        """
        Initialize plugins based on configuration.

        Returns:
            Dict[str, bool]: Results of plugin initialization
        """
        try:
            # Load plugin configuration
            plugin_config = self.config_manager.get_config("plugins")
            plugin_settings = plugin_config.get("plugin_settings", {})
            plugins_config = plugin_config.get("plugins", {})

            status.info("Initializing plugin system...")

            # Configure plugin manager settings
            self._apply_plugin_settings(plugin_settings)

            # Load plugin configurations
            for plugin_name, config in plugins_config.items():
                if config.get("enabled", False):
                    plugin_config_data = config.get("config", {})
                    self.plugin_manager.set_plugin_config(plugin_name, plugin_config_data)

            # Discover and load plugins
            load_results = await self.plugin_manager.load_all_plugins()

            # Activate plugins that are configured for auto-activation
            activation_results = {}
            for plugin_name, config in plugins_config.items():
                if (config.get("enabled", False) and
                    config.get("auto_activate", False) and
                    load_results.get(plugin_name, False)):

                    activation_results[plugin_name] = await self.plugin_manager.activate_plugin(plugin_name)

            # Combine results
            results = {}
            for plugin_name in set(load_results.keys()) | set(activation_results.keys()):
                loaded = load_results.get(plugin_name, False)
                activated = activation_results.get(plugin_name, False)
                results[plugin_name] = loaded and (activated or not plugins_config.get(plugin_name, {}).get("auto_activate", False))

            successful_plugins = sum(1 for success in results.values() if success)
            total_plugins = len(results)

            if successful_plugins > 0:
                status.success(f"Successfully initialized {successful_plugins}/{total_plugins} plugins")
            else:
                status.warning("No plugins were successfully initialized")

            return results

        except Exception as e:
            status.error(f"Failed to initialize plugins: {str(e)}")
            logger.error(f"Plugin initialization error: {str(e)}")
            return {}

    def _apply_plugin_settings(self, settings: Dict[str, Any]):
        """Apply plugin manager settings."""
        # Settings would be applied to plugin manager if it supported them
        # For now, just log the settings
        logger.debug(f"Plugin settings: {settings}")

    async def shutdown_plugins(self):
        """Shutdown all active plugins."""
        try:
            status.info("Shutting down plugins...")

            # Deactivate all active plugins
            for plugin_name, plugin in self.plugin_manager.plugins.items():
                if plugin.status.value == "active":
                    await self.plugin_manager.deactivate_plugin(plugin_name)

            # Unload all plugins
            plugin_names = list(self.plugin_manager.plugins.keys())
            for plugin_name in plugin_names:
                await self.plugin_manager.unload_plugin(plugin_name)

            status.success("All plugins shut down successfully")

        except Exception as e:
            status.error(f"Error during plugin shutdown: {str(e)}")
            logger.error(f"Plugin shutdown error: {str(e)}")

    def get_plugin_status(self) -> Dict[str, Any]:
        """
        Get status information about all plugins.

        Returns:
            Dict[str, Any]: Plugin status information
        """
        return {
            "plugin_info": self.plugin_manager.get_plugin_info(),
            "total_plugins": len(self.plugin_manager.plugins),
            "active_plugins": len([
                p for p in self.plugin_manager.plugins.values()
                if p.status.value == "active"
            ])
        }

    def get_plugins_by_type(self, plugin_type: str) -> list:
        """
        Get all active plugins of a specific type.

        Args:
            plugin_type: Type of plugins to retrieve

        Returns:
            list: Active plugins of the specified type
        """
        from src.core.plugin_system import PluginType

        try:
            plugin_type_enum = PluginType(plugin_type)
            return self.plugin_manager.get_plugins_by_type(plugin_type_enum)
        except ValueError:
            logger.error(f"Invalid plugin type: {plugin_type}")
            return []

    async def reload_plugin_config(self):
        """Reload plugin configuration from files."""
        try:
            # Reload configuration
            plugin_config = self.config_manager.get_config("plugins")
            plugins_config = plugin_config.get("plugins", {})

            # Update plugin configurations
            for plugin_name, config in plugins_config.items():
                if plugin_name in self.plugin_manager.plugins:
                    plugin_config_data = config.get("config", {})
                    self.plugin_manager.set_plugin_config(plugin_name, plugin_config_data)

                    # If the plugin supports hot-reload, update its config
                    plugin = self.plugin_manager.plugins[plugin_name]
                    if hasattr(plugin, 'update_config'):
                        await plugin.update_config(plugin_config_data)

            status.success("Plugin configuration reloaded")

        except Exception as e:
            status.error(f"Failed to reload plugin config: {str(e)}")

    async def activate_plugin_by_name(self, plugin_name: str) -> bool:
        """
        Activate a specific plugin by name.

        Args:
            plugin_name: Name of the plugin to activate

        Returns:
            bool: True if activated successfully
        """
        try:
            if plugin_name not in self.plugin_manager.plugins:
                status.error(f"Plugin not found: {plugin_name}")
                return False

            result = await self.plugin_manager.activate_plugin(plugin_name)
            if result:
                status.success(f"Activated plugin: {plugin_name}")
            else:
                status.error(f"Failed to activate plugin: {plugin_name}")

            return result

        except Exception as e:
            status.error(f"Error activating plugin {plugin_name}: {str(e)}")
            return False

    async def deactivate_plugin_by_name(self, plugin_name: str) -> bool:
        """
        Deactivate a specific plugin by name.

        Args:
            plugin_name: Name of the plugin to deactivate

        Returns:
            bool: True if deactivated successfully
        """
        try:
            result = await self.plugin_manager.deactivate_plugin(plugin_name)
            if result:
                status.success(f"Deactivated plugin: {plugin_name}")
            else:
                status.error(f"Failed to deactivate plugin: {plugin_name}")

            return result

        except Exception as e:
            status.error(f"Error deactivating plugin {plugin_name}: {str(e)}")
            return False


# Global integration instance
_plugin_integration = None

def get_plugin_integration() -> PluginManagerIntegration:
    """Get the global plugin integration instance."""
    global _plugin_integration
    if _plugin_integration is None:
        _plugin_integration = PluginManagerIntegration()
    return _plugin_integration