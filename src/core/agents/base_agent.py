"""
Base Agent Framework for Resume-Job Matching System

This module provides the foundational BaseAgent class and supporting
infrastructure for implementing intelligent agents that participate
in job matching negotiations.

Features:
- Abstract base class for all agent types
- Message handling and communication protocols
- Memory management and context tracking
- State persistence and recovery
- Performance monitoring and logging
"""

import logging
import asyncio
import json
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Set, Callable
from datetime import datetime, timedelta
from enum import Enum
import uuid

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from src.data.models.legacy_schemas import (
    AgentType, NegotiationMessage, MessageType, AgentState,
    NegotiationSession, NegotiationStatus
)
from src.utils.logger import get_logger

logger = get_logger(__name__, "agents")

class AgentStatus(str, Enum):
    """Agent operational status."""
    INITIALIZING = "initializing"
    ACTIVE = "active"
    BUSY = "busy"
    OFFLINE = "offline"
    ERROR = "error"
    TERMINATED = "terminated"

class MessagePriority(str, Enum):
    """Message priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"

class BaseAgent(ABC):
    """
    Abstract base class for all intelligent agents in the matching system.

    This class provides the core infrastructure for agent communication,
    state management, and negotiation participation while leaving the
    specific negotiation logic to be implemented by subclasses.
    """

    def __init__(self,
                 agent_id: str,
                 agent_type: AgentType,
                 config: Optional[Dict[str, Any]] = None):
        """
        Initialize the base agent.

        Args:
            agent_id: Unique identifier for this agent
            agent_type: Type of agent (job_seeker, employer, mediator)
            config: Optional configuration dictionary
        """
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.config = config or {}

        # Agent state
        self.status = AgentStatus.INITIALIZING
        self.created_at = datetime.now()
        self.last_activity = datetime.now()

        # Memory and context
        self.memory: Dict[str, Any] = {}
        self.long_term_memory: Dict[str, Any] = {}
        self.conversation_history: List[NegotiationMessage] = []

        # Active negotiations
        self.active_negotiations: Set[str] = set()
        self.negotiation_contexts: Dict[str, Dict[str, Any]] = {}

        # Message handling
        self.message_queue: List[NegotiationMessage] = []
        self.message_handlers: Dict[MessageType, Callable] = {}
        self.pending_responses: Dict[str, NegotiationMessage] = {}

        # Performance tracking
        self.performance_metrics = {
            "total_messages_processed": 0,
            "total_negotiations": 0,
            "successful_negotiations": 0,
            "average_response_time": 0.0,
            "total_processing_time": 0.0
        }

        # Configuration
        self.max_concurrent_negotiations = self.config.get("max_concurrent_negotiations", 5)
        self.response_timeout = self.config.get("response_timeout", 120)  # seconds
        self.max_memory_items = self.config.get("max_memory_items", 1000)

        # Initialize message handlers
        self._initialize_message_handlers()

        # Set status to active
        self.status = AgentStatus.ACTIVE

        logger.info(f"Initialized {self.agent_type} agent: {self.agent_id}")

    def _initialize_message_handlers(self) -> None:
        """Initialize message handlers for different message types."""
        self.message_handlers = {
            MessageType.PROPOSAL: self._handle_proposal,
            MessageType.COUNTER_PROPOSAL: self._handle_counter_proposal,
            MessageType.ACCEPTANCE: self._handle_acceptance,
            MessageType.REJECTION: self._handle_rejection,
            MessageType.CLARIFICATION: self._handle_clarification,
            MessageType.INTERVENTION: self._handle_intervention
        }

    async def start(self) -> None:
        """Start the agent's main processing loop."""
        logger.info(f"Starting agent {self.agent_id}")
        self.status = AgentStatus.ACTIVE

        # Start background tasks
        asyncio.create_task(self._process_message_queue())
        asyncio.create_task(self._cleanup_expired_contexts())
        asyncio.create_task(self._update_performance_metrics())

    async def stop(self) -> None:
        """Stop the agent and clean up resources."""
        logger.info(f"Stopping agent {self.agent_id}")
        self.status = AgentStatus.OFFLINE

        # Clean up active negotiations
        for negotiation_id in list(self.active_negotiations):
            await self._cleanup_negotiation(negotiation_id)

        # Clear queues and contexts
        self.message_queue.clear()
        self.negotiation_contexts.clear()

    async def send_message(self,
                          recipient_id: str,
                          message_type: MessageType,
                          content: Dict[str, Any],
                          negotiation_id: str,
                          priority: MessagePriority = MessagePriority.NORMAL) -> bool:
        """
        Send a message to another agent.

        Args:
            recipient_id: ID of the receiving agent
            message_type: Type of message being sent
            content: Message content dictionary
            negotiation_id: ID of the negotiation this message belongs to
            priority: Message priority level

        Returns:
            True if message was sent successfully, False otherwise
        """
        try:
            message = NegotiationMessage(
                message_id=str(uuid.uuid4()),
                negotiation_id=negotiation_id,
                sender_id=self.agent_id,
                recipient_id=recipient_id,
                sender_type=self.agent_type,
                recipient_type=self._infer_recipient_type(recipient_id),
                message_type=message_type,
                content=content,
                round_number=self._get_current_round(negotiation_id)
            )

            # Log outgoing message
            logger.debug(f"Agent {self.agent_id} sending {message_type} to {recipient_id}")

            # Add to conversation history
            self.conversation_history.append(message)

            # Update memory with message content
            self._update_memory(f"sent_{message_type}_{negotiation_id}", {
                "timestamp": message.timestamp,
                "recipient": recipient_id,
                "content": content
            })

            # Here we would normally send via message broker (Redis)
            # For now, we'll simulate successful sending
            await self._simulate_message_delivery(message)

            # Update performance metrics
            self.performance_metrics["total_messages_processed"] += 1
            self.last_activity = datetime.now()

            return True

        except Exception as e:
            logger.error(f"Failed to send message from {self.agent_id} to {recipient_id}: {str(e)}")
            return False

    async def receive_message(self, message: NegotiationMessage) -> None:
        """
        Receive and queue a message for processing.

        Args:
            message: The incoming message to process
        """
        try:
            logger.debug(f"Agent {self.agent_id} received {message.message_type} from {message.sender_id}")

            # Add to message queue for processing
            self.message_queue.append(message)

            # Update last activity
            self.last_activity = datetime.now()

            # Add to conversation history
            self.conversation_history.append(message)

            # Update memory
            self._update_memory(f"received_{message.message_type}_{message.negotiation_id}", {
                "timestamp": message.timestamp,
                "sender": message.sender_id,
                "content": message.content
            })

        except Exception as e:
            logger.error(f"Error receiving message in agent {self.agent_id}: {str(e)}")

    async def _process_message_queue(self) -> None:
        """Process messages in the queue continuously."""
        while self.status in [AgentStatus.ACTIVE, AgentStatus.BUSY]:
            if self.message_queue:
                message = self.message_queue.pop(0)
                await self._process_single_message(message)

            # Small delay to prevent busy waiting
            await asyncio.sleep(0.1)

    async def _process_single_message(self, message: NegotiationMessage) -> None:
        """Process a single incoming message."""
        start_time = time.time()

        try:
            # Set status to busy while processing
            old_status = self.status
            self.status = AgentStatus.BUSY

            # Get handler for this message type
            handler = self.message_handlers.get(message.message_type)

            if handler:
                # Process the message
                response = await handler(message)

                # If handler returned a response, send it
                if response:
                    await self.send_message(
                        recipient_id=message.sender_id,
                        message_type=response.message_type,
                        content=response.content,
                        negotiation_id=message.negotiation_id
                    )

            else:
                logger.warning(f"No handler for message type {message.message_type} in agent {self.agent_id}")

            # Update performance metrics
            processing_time = time.time() - start_time
            self.performance_metrics["total_processing_time"] += processing_time

            # Calculate average response time
            total_messages = self.performance_metrics["total_messages_processed"]
            if total_messages > 0:
                self.performance_metrics["average_response_time"] = (
                    self.performance_metrics["total_processing_time"] / total_messages
                )

        except Exception as e:
            logger.error(f"Error processing message in agent {self.agent_id}: {str(e)}")
            self.status = AgentStatus.ERROR

        finally:
            # Restore previous status
            if self.status != AgentStatus.ERROR:
                self.status = old_status

    # Abstract methods to be implemented by subclasses
    @abstractmethod
    async def _handle_proposal(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle incoming proposal messages."""
        pass

    @abstractmethod
    async def _handle_counter_proposal(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle incoming counter-proposal messages."""
        pass

    @abstractmethod
    async def _handle_acceptance(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle incoming acceptance messages."""
        pass

    @abstractmethod
    async def _handle_rejection(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle incoming rejection messages."""
        pass

    @abstractmethod
    async def _handle_clarification(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle incoming clarification requests."""
        pass

    async def _handle_intervention(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
        """Handle mediator interventions (default implementation)."""
        logger.info(f"Agent {self.agent_id} received intervention: {message.content}")

        # Default response to acknowledge intervention
        return NegotiationMessage(
            message_id=str(uuid.uuid4()),
            negotiation_id=message.negotiation_id,
            sender_id=self.agent_id,
            recipient_id=message.sender_id,
            sender_type=self.agent_type,
            recipient_type=AgentType.MEDIATOR,
            message_type=MessageType.CLARIFICATION,
            content={"acknowledgment": "Intervention received and understood"},
            round_number=self._get_current_round(message.negotiation_id)
        )

    # Negotiation management methods
    async def join_negotiation(self, negotiation_id: str, context: Dict[str, Any]) -> bool:
        """
        Join a negotiation session.

        Args:
            negotiation_id: ID of the negotiation to join
            context: Initial context for the negotiation

        Returns:
            True if successfully joined, False otherwise
        """
        try:
            if len(self.active_negotiations) >= self.max_concurrent_negotiations:
                logger.warning(f"Agent {self.agent_id} at max capacity ({self.max_concurrent_negotiations})")
                return False

            self.active_negotiations.add(negotiation_id)
            self.negotiation_contexts[negotiation_id] = {
                **context,
                "joined_at": datetime.now(),
                "current_round": 1,
                "status": NegotiationStatus.PENDING
            }

            logger.info(f"Agent {self.agent_id} joined negotiation {negotiation_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to join negotiation {negotiation_id}: {str(e)}")
            return False

    async def leave_negotiation(self, negotiation_id: str, reason: str = "completed") -> bool:
        """
        Leave a negotiation session.

        Args:
            negotiation_id: ID of the negotiation to leave
            reason: Reason for leaving

        Returns:
            True if successfully left, False otherwise
        """
        try:
            if negotiation_id in self.active_negotiations:
                self.active_negotiations.remove(negotiation_id)

                # Archive context to long-term memory
                if negotiation_id in self.negotiation_contexts:
                    context = self.negotiation_contexts[negotiation_id]
                    context["left_at"] = datetime.now()
                    context["leave_reason"] = reason

                    self.long_term_memory[f"negotiation_{negotiation_id}"] = context
                    del self.negotiation_contexts[negotiation_id]

                logger.info(f"Agent {self.agent_id} left negotiation {negotiation_id} ({reason})")
                return True

            return False

        except Exception as e:
            logger.error(f"Failed to leave negotiation {negotiation_id}: {str(e)}")
            return False

    # Memory management methods
    def _update_memory(self, key: str, value: Any) -> None:
        """Update agent's short-term memory."""
        self.memory[key] = {
            "value": value,
            "timestamp": datetime.now()
        }

        # Clean up old memory items if limit exceeded
        if len(self.memory) > self.max_memory_items:
            self._cleanup_old_memory()

    def _cleanup_old_memory(self) -> None:
        """Remove oldest memory items to stay within limits."""
        # Sort by timestamp and keep only the newest items
        sorted_items = sorted(
            self.memory.items(),
            key=lambda x: x[1].get("timestamp", datetime.min),
            reverse=True
        )

        # Keep only the most recent items
        keep_count = int(self.max_memory_items * 0.8)  # Keep 80% to avoid frequent cleanups
        self.memory = dict(sorted_items[:keep_count])

        logger.debug(f"Cleaned up memory for agent {self.agent_id}, kept {keep_count} items")

    def get_memory(self, key: str, default: Any = None) -> Any:
        """Retrieve a value from agent's memory."""
        memory_item = self.memory.get(key)
        return memory_item["value"] if memory_item else default

    def get_negotiation_context(self, negotiation_id: str) -> Dict[str, Any]:
        """Get context for a specific negotiation."""
        return self.negotiation_contexts.get(negotiation_id, {})

    def update_negotiation_context(self, negotiation_id: str, updates: Dict[str, Any]) -> None:
        """Update context for a specific negotiation."""
        if negotiation_id in self.negotiation_contexts:
            self.negotiation_contexts[negotiation_id].update(updates)

    # Utility methods
    def _infer_recipient_type(self, recipient_id: str) -> AgentType:
        """Infer recipient agent type from ID."""
        if recipient_id.startswith("jsa_"):
            return AgentType.JOB_SEEKER
        elif recipient_id.startswith("ea_"):
            return AgentType.EMPLOYER
        elif recipient_id.startswith("mediator_"):
            return AgentType.MEDIATOR
        else:
            # Default fallback
            return AgentType.MEDIATOR

    def _get_current_round(self, negotiation_id: str) -> int:
        """Get current round number for a negotiation."""
        context = self.negotiation_contexts.get(negotiation_id, {})
        return context.get("current_round", 1)

    async def _simulate_message_delivery(self, message: NegotiationMessage) -> None:
        """Simulate message delivery (placeholder for Redis implementation)."""
        # In a real implementation, this would publish to Redis
        # For now, we just simulate a small delay
        await asyncio.sleep(0.01)

    async def _cleanup_expired_contexts(self) -> None:
        """Periodically clean up expired negotiation contexts."""
        while self.status in [AgentStatus.ACTIVE, AgentStatus.BUSY]:
            try:
                current_time = datetime.now()
                expired_negotiations = []

                for negotiation_id, context in self.negotiation_contexts.items():
                    joined_at = context.get("joined_at", current_time)
                    if current_time - joined_at > timedelta(hours=24):  # 24-hour expiry
                        expired_negotiations.append(negotiation_id)

                # Clean up expired negotiations
                for negotiation_id in expired_negotiations:
                    await self.leave_negotiation(negotiation_id, "expired")

            except Exception as e:
                logger.error(f"Error during context cleanup: {str(e)}")

            # Run cleanup every hour
            await asyncio.sleep(3600)

    async def _update_performance_metrics(self) -> None:
        """Periodically update performance metrics."""
        while self.status in [AgentStatus.ACTIVE, AgentStatus.BUSY]:
            try:
                # Calculate success rate
                total_negotiations = self.performance_metrics["total_negotiations"]
                successful = self.performance_metrics["successful_negotiations"]

                self.performance_metrics["success_rate"] = (
                    successful / total_negotiations if total_negotiations > 0 else 0.0
                )

                # Calculate load (active negotiations / max concurrent)
                current_load = len(self.active_negotiations) / self.max_concurrent_negotiations
                self.performance_metrics["current_load"] = current_load

            except Exception as e:
                logger.error(f"Error updating performance metrics: {str(e)}")

            # Update every 5 minutes
            await asyncio.sleep(300)

    async def _cleanup_negotiation(self, negotiation_id: str) -> None:
        """Clean up resources for a specific negotiation."""
        try:
            await self.leave_negotiation(negotiation_id, "cleanup")

            # Remove related messages from queue
            self.message_queue = [
                msg for msg in self.message_queue
                if msg.negotiation_id != negotiation_id
            ]

            # Clean up memory related to this negotiation
            keys_to_remove = [
                key for key in self.memory.keys()
                if negotiation_id in key
            ]

            for key in keys_to_remove:
                del self.memory[key]

        except Exception as e:
            logger.error(f"Error cleaning up negotiation {negotiation_id}: {str(e)}")

    # Agent state and status methods
    def get_agent_state(self) -> AgentState:
        """Get current agent state."""
        return AgentState(
            agent_id=self.agent_id,
            agent_type=self.agent_type,
            personality_config=self.config,
            active_negotiations=list(self.active_negotiations),
            memory=self.memory,
            total_negotiations=self.performance_metrics["total_negotiations"],
            successful_negotiations=self.performance_metrics["successful_negotiations"],
            average_negotiation_time=self.performance_metrics.get("average_response_time", 0.0),
            status=self.status.value,
            last_activity=self.last_activity,
            current_load=len(self.active_negotiations) / self.max_concurrent_negotiations,
            max_concurrent_negotiations=self.max_concurrent_negotiations
        )

    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance metrics summary."""
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type.value,
            "status": self.status.value,
            "uptime_hours": (datetime.now() - self.created_at).total_seconds() / 3600,
            "active_negotiations": len(self.active_negotiations),
            "max_concurrent": self.max_concurrent_negotiations,
            "load_percentage": (len(self.active_negotiations) / self.max_concurrent_negotiations) * 100,
            **self.performance_metrics
        }

    def is_available_for_negotiation(self) -> bool:
        """Check if agent is available to join new negotiations."""
        return (
            self.status == AgentStatus.ACTIVE and
            len(self.active_negotiations) < self.max_concurrent_negotiations
        )

    def __repr__(self) -> str:
        return f"BaseAgent(id={self.agent_id}, type={self.agent_type}, status={self.status})"


# Test and demonstration code
if __name__ == "__main__":
    import logging
    import asyncio

    # Configure logging for testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Mock agent implementation for testing
    class TestAgent(BaseAgent):
        """Simple test implementation of BaseAgent."""

        async def _handle_proposal(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
            logger.info(f"TestAgent {self.agent_id} handling proposal")
            return None

        async def _handle_counter_proposal(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
            logger.info(f"TestAgent {self.agent_id} handling counter-proposal")
            return None

        async def _handle_acceptance(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
            logger.info(f"TestAgent {self.agent_id} handling acceptance")
            return None

        async def _handle_rejection(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
            logger.info(f"TestAgent {self.agent_id} handling rejection")
            return None

        async def _handle_clarification(self, message: NegotiationMessage) -> Optional[NegotiationMessage]:
            logger.info(f"TestAgent {self.agent_id} handling clarification")
            return None

    async def test_base_agent():
        """Test the BaseAgent implementation."""
        print("🔧 Testing BaseAgent implementation...")

        # Create test agents
        agent1 = TestAgent("test_agent_001", AgentType.JOB_SEEKER)
        agent2 = TestAgent("test_agent_002", AgentType.EMPLOYER)

        # Start agents
        await agent1.start()
        await agent2.start()

        print(f"✅ Created agents: {agent1.agent_id}, {agent2.agent_id}")

        # Test negotiation joining
        negotiation_id = "test_negotiation_001"
        context = {"test_context": "example"}

        success1 = await agent1.join_negotiation(negotiation_id, context)
        success2 = await agent2.join_negotiation(negotiation_id, context)

        print(f"✅ Agents joined negotiation: {success1 and success2}")

        # Test message sending
        message_success = await agent1.send_message(
            recipient_id=agent2.agent_id,
            message_type=MessageType.PROPOSAL,
            content={"test_proposal": "example offer"},
            negotiation_id=negotiation_id
        )

        print(f"✅ Message sent: {message_success}")

        # Test agent state
        state1 = agent1.get_agent_state()
        print(f"✅ Agent 1 state: {len(state1.active_negotiations)} active negotiations")

        # Test performance summary
        performance = agent1.get_performance_summary()
        print(f"✅ Agent 1 performance: {performance['total_messages_processed']} messages processed")

        # Test memory operations
        agent1._update_memory("test_key", "test_value")
        retrieved_value = agent1.get_memory("test_key")
        print(f"✅ Memory test: stored and retrieved '{retrieved_value}'")

        # Test availability
        available = agent1.is_available_for_negotiation()
        print(f"✅ Agent availability: {available}")

        # Clean up
        await agent1.leave_negotiation(negotiation_id, "test_completed")
        await agent2.leave_negotiation(negotiation_id, "test_completed")

        await agent1.stop()
        await agent2.stop()

        print("✅ All BaseAgent tests completed successfully!")

    # Run the test
    try:
        asyncio.run(test_base_agent())
    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()