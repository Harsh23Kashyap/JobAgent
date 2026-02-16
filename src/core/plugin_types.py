"""
Specialized Plugin Types for Resume Matcher

This module provides specialized base classes for different types of plugins
commonly used in the Resume Matcher system.
"""

from abc import abstractmethod
from typing import Dict, Any, List, Optional, Tuple
from src.core.plugin_system import BasePlugin, PluginType, PluginMetadata
from src.data.models.legacy_schemas import EnhancedResume, EnhancedJob


class MatcherPlugin(BasePlugin):
    """Base class for custom matching algorithm plugins."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name=self.__class__.__name__,
            version="1.0.0",
            plugin_type=PluginType.MATCHER,
            description="Custom matching algorithm plugin"
        )

    @abstractmethod
    async def calculate_match_score(self,
                                   resume: EnhancedResume,
                                   job: EnhancedJob,
                                   context: Dict[str, Any] = None) -> float:
        """
        Calculate match score between a resume and job.

        Args:
            resume: The candidate's resume
            job: The job posting
            context: Additional context information

        Returns:
            float: Match score between 0.0 and 1.0
        """
        pass

    @abstractmethod
    async def explain_match(self,
                           resume: EnhancedResume,
                           job: EnhancedJob,
                           score: float,
                           context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Provide explanation for the match score.

        Args:
            resume: The candidate's resume
            job: The job posting
            score: The calculated match score
            context: Additional context information

        Returns:
            Dict[str, Any]: Explanation details
        """
        pass


class ScorerPlugin(BasePlugin):
    """Base class for custom scoring function plugins."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name=self.__class__.__name__,
            version="1.0.0",
            plugin_type=PluginType.SCORER,
            description="Custom scoring function plugin"
        )

    @abstractmethod
    async def score_attribute(self,
                             attribute_name: str,
                             resume_value: Any,
                             job_requirement: Any,
                             weight: float = 1.0) -> Tuple[float, Dict[str, Any]]:
        """
        Score a specific attribute match between resume and job.

        Args:
            attribute_name: Name of the attribute being scored
            resume_value: Value from the resume
            job_requirement: Required value from the job
            weight: Weight of this attribute in overall scoring

        Returns:
            Tuple[float, Dict[str, Any]]: (score, explanation)
        """
        pass


class FilterPlugin(BasePlugin):
    """Base class for custom filtering plugins."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name=self.__class__.__name__,
            version="1.0.0",
            plugin_type=PluginType.FILTER,
            description="Custom filtering plugin"
        )

    @abstractmethod
    async def should_include(self,
                           item: Any,
                           criteria: Dict[str, Any],
                           context: Dict[str, Any] = None) -> Tuple[bool, str]:
        """
        Determine if an item should be included based on filter criteria.

        Args:
            item: Item to filter (could be resume, job, etc.)
            criteria: Filter criteria
            context: Additional context

        Returns:
            Tuple[bool, str]: (should_include, reason)
        """
        pass


class TransformerPlugin(BasePlugin):
    """Base class for data transformation plugins."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name=self.__class__.__name__,
            version="1.0.0",
            plugin_type=PluginType.TRANSFORMER,
            description="Data transformation plugin"
        )

    @abstractmethod
    async def transform(self,
                       data: Any,
                       transformation_params: Dict[str, Any] = None) -> Any:
        """
        Transform input data according to plugin logic.

        Args:
            data: Input data to transform
            transformation_params: Parameters for the transformation

        Returns:
            Any: Transformed data
        """
        pass


class ValidatorPlugin(BasePlugin):
    """Base class for custom validation plugins."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name=self.__class__.__name__,
            version="1.0.0",
            plugin_type=PluginType.VALIDATOR,
            description="Custom validation plugin"
        )

    @abstractmethod
    async def validate(self,
                      data: Any,
                      validation_rules: Dict[str, Any] = None) -> Tuple[bool, List[str]]:
        """
        Validate data according to plugin logic.

        Args:
            data: Data to validate
            validation_rules: Validation rules to apply

        Returns:
            Tuple[bool, List[str]]: (is_valid, error_messages)
        """
        pass


class IntegrationPlugin(BasePlugin):
    """Base class for external system integration plugins."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name=self.__class__.__name__,
            version="1.0.0",
            plugin_type=PluginType.INTEGRATION,
            description="External system integration plugin"
        )

    @abstractmethod
    async def connect(self) -> bool:
        """
        Establish connection to external system.

        Returns:
            bool: True if connection successful
        """
        pass

    @abstractmethod
    async def disconnect(self) -> bool:
        """
        Close connection to external system.

        Returns:
            bool: True if disconnection successful
        """
        pass

    @abstractmethod
    async def sync_data(self, data_type: str, data: Any) -> bool:
        """
        Synchronize data with external system.

        Args:
            data_type: Type of data being synchronized
            data: Data to synchronize

        Returns:
            bool: True if synchronization successful
        """
        pass


class WorkflowPlugin(BasePlugin):
    """Base class for custom workflow plugins."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name=self.__class__.__name__,
            version="1.0.0",
            plugin_type=PluginType.WORKFLOW,
            description="Custom workflow plugin"
        )

    @abstractmethod
    async def execute_workflow(self,
                              workflow_name: str,
                              input_data: Dict[str, Any],
                              context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute a custom workflow.

        Args:
            workflow_name: Name of the workflow to execute
            input_data: Input data for the workflow
            context: Additional context information

        Returns:
            Dict[str, Any]: Workflow execution results
        """
        pass

    @abstractmethod
    async def get_available_workflows(self) -> List[Dict[str, Any]]:
        """
        Get list of available workflows provided by this plugin.

        Returns:
            List[Dict[str, Any]]: List of workflow definitions
        """
        pass