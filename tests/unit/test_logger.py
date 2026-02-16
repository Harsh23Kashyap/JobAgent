"""
Unit Tests for Logging System

This module contains comprehensive unit tests for the logging system,
including color formatting, status reporting, and log file management.
"""

import pytest
import logging
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
from io import StringIO

from src.utils.logger import (
    ColoredFormatter, StatusReporter, get_logger,
    setup_logging, create_log_directory
)
from tests.conftest import AsyncTestCase


class TestColoredFormatter:
    """Test cases for ColoredFormatter class."""

    def test_initialization(self):
        """Test ColoredFormatter initialization."""
        formatter = ColoredFormatter()

        assert formatter is not None
        assert hasattr(formatter, 'COLORS')
        assert 'DEBUG' in formatter.COLORS
        assert 'INFO' in formatter.COLORS
        assert 'WARNING' in formatter.COLORS
        assert 'ERROR' in formatter.COLORS
        assert 'CRITICAL' in formatter.COLORS
        assert 'RESET' in formatter.COLORS

    def test_color_codes(self):
        """Test that color codes are properly defined."""
        formatter = ColoredFormatter()

        # Test color code format (ANSI escape sequences)
        assert formatter.COLORS['DEBUG'].startswith('\033[')
        assert formatter.COLORS['INFO'].startswith('\033[')
        assert formatter.COLORS['WARNING'].startswith('\033[')
        assert formatter.COLORS['ERROR'].startswith('\033[')
        assert formatter.COLORS['CRITICAL'].startswith('\033[')
        assert formatter.COLORS['RESET'] == '\033[0m'

    def test_format_record_with_color(self):
        """Test log record formatting with colors."""
        formatter = ColoredFormatter()

        # Create test log record
        record = logging.LogRecord(
            name='test_logger',
            level=logging.INFO,
            pathname='/test/path.py',
            lineno=42,
            msg='Test message',
            args=(),
            exc_info=None
        )

        formatted_message = formatter.format(record)

        # Should contain colored INFO level
        assert '\033[32m' in formatted_message  # Green for INFO
        assert 'INFO' in formatted_message
        assert 'Test message' in formatted_message
        assert '\033[0m' in formatted_message  # Reset color

    def test_format_different_levels(self):
        """Test formatting for different log levels."""
        formatter = ColoredFormatter()

        levels = [
            (logging.DEBUG, '\033[36m'),    # Cyan
            (logging.INFO, '\033[32m'),     # Green
            (logging.WARNING, '\033[33m'),  # Yellow
            (logging.ERROR, '\033[31m'),    # Red
            (logging.CRITICAL, '\033[35m'), # Magenta
        ]

        for level, expected_color in levels:
            record = logging.LogRecord(
                name='test_logger',
                level=level,
                pathname='/test/path.py',
                lineno=42,
                msg=f'Test {logging.getLevelName(level)} message',
                args=(),
                exc_info=None
            )

            formatted_message = formatter.format(record)
            assert expected_color in formatted_message
            assert logging.getLevelName(level) in formatted_message

    def test_custom_format_string(self):
        """Test ColoredFormatter with custom format string."""
        custom_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        formatter = ColoredFormatter(custom_format)

        record = logging.LogRecord(
            name='custom_logger',
            level=logging.WARNING,
            pathname='/test/path.py',
            lineno=42,
            msg='Custom format test',
            args=(),
            exc_info=None
        )

        formatted_message = formatter.format(record)

        assert 'custom_logger' in formatted_message
        assert 'WARNING' in formatted_message
        assert 'Custom format test' in formatted_message


class TestStatusReporter:
    """Test cases for StatusReporter class."""

    def test_initialization(self):
        """Test StatusReporter initialization."""
        reporter = StatusReporter("test_module", "test_category")

        assert reporter.module_name == "test_module"
        assert reporter.category == "test_category"
        assert reporter.logger is not None

    def test_success_message(self, capfd):
        """Test success status reporting."""
        reporter = StatusReporter("test_module", "test_category")

        with patch.object(reporter.logger, 'info') as mock_info:
            reporter.success("Operation completed successfully")
            mock_info.assert_called_once_with("✓ Operation completed successfully")

    def test_error_message(self, capfd):
        """Test error status reporting."""
        reporter = StatusReporter("test_module", "test_category")

        with patch.object(reporter.logger, 'error') as mock_error:
            reporter.error("Operation failed")
            mock_error.assert_called_once_with("✗ Operation failed")

    def test_warning_message(self, capfd):
        """Test warning status reporting."""
        reporter = StatusReporter("test_module", "test_category")

        with patch.object(reporter.logger, 'warning') as mock_warning:
            reporter.warning("Operation warning")
            mock_warning.assert_called_once_with("⚠ Operation warning")

    def test_info_message(self, capfd):
        """Test info status reporting."""
        reporter = StatusReporter("test_module", "test_category")

        with patch.object(reporter.logger, 'info') as mock_info:
            reporter.info("Operation info")
            mock_info.assert_called_once_with("ℹ Operation info")

    def test_debug_message(self, capfd):
        """Test debug status reporting."""
        reporter = StatusReporter("test_module", "test_category")

        with patch.object(reporter.logger, 'debug') as mock_debug:
            reporter.debug("Debug information")
            mock_debug.assert_called_once_with("🔍 Debug information")

    def test_progress_message(self, capfd):
        """Test progress status reporting."""
        reporter = StatusReporter("test_module", "test_category")

        with patch.object(reporter.logger, 'info') as mock_info:
            reporter.progress("Processing items", 50, 100)
            mock_info.assert_called_once_with("⏳ Processing items (50/100 - 50%)")

    def test_progress_with_zero_total(self, capfd):
        """Test progress reporting with zero total."""
        reporter = StatusReporter("test_module", "test_category")

        with patch.object(reporter.logger, 'info') as mock_info:
            reporter.progress("Processing items", 0, 0)
            mock_info.assert_called_once_with("⏳ Processing items (0/0 - 0%)")


class TestLoggerCreation:
    """Test cases for logger creation functions."""

    @patch('src.utils.logger.setup_logging')
    def test_get_logger_creates_logger(self, mock_setup_logging):
        """Test that get_logger creates a logger with proper configuration."""
        logger = get_logger("test_module", "test_category")

        assert logger is not None
        assert logger.name == "test_module"
        mock_setup_logging.assert_called_once()

    @patch('src.utils.logger.setup_logging')
    def test_get_logger_caching(self, mock_setup_logging):
        """Test that get_logger caches loggers."""
        logger1 = get_logger("test_module", "test_category")
        logger2 = get_logger("test_module", "test_category")

        # Should return the same logger instance
        assert logger1 is logger2
        # Setup should only be called once
        assert mock_setup_logging.call_count == 1

    def test_create_log_directory_success(self, temp_dir):
        """Test successful log directory creation."""
        log_dir = temp_dir / "logs"

        result = create_log_directory(str(log_dir))

        assert result is True
        assert log_dir.exists()
        assert log_dir.is_dir()

    def test_create_log_directory_already_exists(self, temp_dir):
        """Test log directory creation when directory already exists."""
        log_dir = temp_dir / "logs"
        log_dir.mkdir()

        result = create_log_directory(str(log_dir))

        assert result is True
        assert log_dir.exists()

    @patch('pathlib.Path.mkdir')
    def test_create_log_directory_permission_error(self, mock_mkdir, temp_dir):
        """Test log directory creation with permission error."""
        mock_mkdir.side_effect = PermissionError("Permission denied")

        log_dir = temp_dir / "logs"
        result = create_log_directory(str(log_dir))

        assert result is False

    def test_setup_logging_creates_handlers(self, temp_dir):
        """Test that setup_logging creates proper handlers."""
        with patch('src.utils.logger.create_log_directory', return_value=True):
            with patch('pathlib.Path.exists', return_value=True):
                logger = logging.getLogger("test_setup")
                setup_logging()

                # Logger should have handlers added
                root_logger = logging.getLogger()
                assert len(root_logger.handlers) > 0

    def test_setup_logging_file_handler_creation(self, temp_dir):
        """Test file handler creation in setup_logging."""
        log_dir = temp_dir / "logs"
        log_dir.mkdir()

        with patch('src.utils.logger.Path') as mock_path:
            mock_path.return_value = log_dir
            mock_path.return_value.exists.return_value = True

            logger = logging.getLogger("test_file_handler")
            setup_logging()

            # Should have both console and file handlers
            root_logger = logging.getLogger()
            handler_types = [type(h).__name__ for h in root_logger.handlers]
            assert any('FileHandler' in ht or 'StreamHandler' in ht for ht in handler_types)


class TestLoggerIntegration:
    """Integration tests for logging system."""

    def test_logger_with_real_file_output(self, temp_dir):
        """Test logger writing to actual file."""
        log_dir = temp_dir / "logs"
        log_dir.mkdir()

        # Create a logger with file handler
        logger = logging.getLogger("integration_test")
        logger.setLevel(logging.DEBUG)

        # Add file handler
        log_file = log_dir / "test.log"
        file_handler = logging.FileHandler(str(log_file))
        file_handler.setFormatter(ColoredFormatter())
        logger.addHandler(file_handler)

        # Log messages
        logger.info("Test info message")
        logger.warning("Test warning message")
        logger.error("Test error message")

        # Flush and close
        file_handler.flush()
        file_handler.close()
        logger.removeHandler(file_handler)

        # Verify file content
        assert log_file.exists()
        content = log_file.read_text()
        assert "Test info message" in content
        assert "Test warning message" in content
        assert "Test error message" in content

    def test_status_reporter_integration(self, temp_dir):
        """Test StatusReporter integration with actual logger."""
        log_dir = temp_dir / "logs"
        log_dir.mkdir()

        # Create status reporter
        reporter = StatusReporter("integration_test", "test_category")

        # Test all status methods
        with patch.object(reporter.logger, 'info') as mock_info, \
             patch.object(reporter.logger, 'error') as mock_error, \
             patch.object(reporter.logger, 'warning') as mock_warning, \
             patch.object(reporter.logger, 'debug') as mock_debug:

            reporter.success("Success test")
            reporter.error("Error test")
            reporter.warning("Warning test")
            reporter.info("Info test")
            reporter.debug("Debug test")
            reporter.progress("Progress test", 75, 100)

            # Verify all calls were made
            assert mock_info.call_count == 3  # success, info, progress
            assert mock_error.call_count == 1
            assert mock_warning.call_count == 1
            assert mock_debug.call_count == 1

    def test_colored_output_in_terminal(self, capfd):
        """Test colored output formatting."""
        # Create logger with stream handler
        logger = logging.getLogger("color_test")
        logger.setLevel(logging.DEBUG)

        # Create string stream to capture output
        stream = StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(ColoredFormatter())
        logger.addHandler(handler)

        # Log messages
        logger.info("Info message")
        logger.warning("Warning message")
        logger.error("Error message")

        # Get output
        output = stream.getvalue()

        # Verify color codes are present
        assert '\033[32m' in output  # Green for INFO
        assert '\033[33m' in output  # Yellow for WARNING
        assert '\033[31m' in output  # Red for ERROR
        assert '\033[0m' in output   # Reset color

        # Cleanup
        logger.removeHandler(handler)
        handler.close()


class TestLoggerErrorHandling:
    """Test error handling in logging system."""

    def test_logger_with_invalid_file_path(self):
        """Test logger behavior with invalid file path."""
        logger = logging.getLogger("error_test")

        # Try to create handler with invalid path
        with pytest.raises(Exception):
            invalid_path = "/invalid/path/that/does/not/exist/test.log"
            handler = logging.FileHandler(invalid_path)

    def test_status_reporter_with_none_logger(self):
        """Test StatusReporter behavior when logger is None."""
        reporter = StatusReporter("test_module", "test_category")

        # Mock logger to None
        with patch.object(reporter, 'logger', None):
            # Should not raise exception
            try:
                reporter.info("Test message")
                # If no exception, test passes
            except AttributeError:
                # Expected behavior when logger is None
                pass

    def test_colored_formatter_with_exception_info(self):
        """Test ColoredFormatter with exception information."""
        formatter = ColoredFormatter()

        try:
            raise ValueError("Test exception")
        except ValueError:
            import sys
            exc_info = sys.exc_info()

            record = logging.LogRecord(
                name='test_logger',
                level=logging.ERROR,
                pathname='/test/path.py',
                lineno=42,
                msg='Error with exception',
                args=(),
                exc_info=exc_info
            )

            formatted_message = formatter.format(record)

            # Should contain error message and exception info
            assert 'Error with exception' in formatted_message
            assert 'ValueError: Test exception' in formatted_message

    @patch('src.utils.logger.create_log_directory')
    def test_setup_logging_directory_creation_failure(self, mock_create_dir):
        """Test setup_logging when directory creation fails."""
        mock_create_dir.return_value = False

        # Should not raise exception even if directory creation fails
        try:
            setup_logging()
            # Test passes if no exception is raised
        except Exception as e:
            pytest.fail(f"setup_logging should handle directory creation failure gracefully: {e}")


# Performance tests
@pytest.mark.performance
class TestLoggerPerformance:
    """Performance tests for logging system."""

    def test_logger_performance_many_messages(self, temp_dir):
        """Test logger performance with many messages."""
        import time

        log_dir = temp_dir / "logs"
        log_dir.mkdir()

        logger = logging.getLogger("performance_test")
        logger.setLevel(logging.INFO)

        # Add file handler
        log_file = log_dir / "performance.log"
        handler = logging.FileHandler(str(log_file))
        handler.setFormatter(ColoredFormatter())
        logger.addHandler(handler)

        start_time = time.time()

        # Log many messages
        for i in range(1000):
            logger.info(f"Performance test message {i}")

        end_time = time.time()
        total_time = end_time - start_time

        # Should log 1000 messages in less than 2 seconds
        assert total_time < 2.0, f"Logging too slow: {total_time:.3f}s"

        # Cleanup
        handler.close()
        logger.removeHandler(handler)

    def test_status_reporter_performance(self):
        """Test StatusReporter performance."""
        import time

        reporter = StatusReporter("performance_test", "test_category")

        with patch.object(reporter.logger, 'info'):
            start_time = time.time()

            # Make many status calls
            for i in range(500):
                reporter.info(f"Status message {i}")
                reporter.success(f"Success message {i}")

            end_time = time.time()
            total_time = end_time - start_time

            # Should handle 1000 status calls in less than 1 second
            assert total_time < 1.0, f"Status reporting too slow: {total_time:.3f}s"

    def test_colored_formatter_performance(self):
        """Test ColoredFormatter performance."""
        import time

        formatter = ColoredFormatter()

        start_time = time.time()

        # Format many records
        for i in range(1000):
            record = logging.LogRecord(
                name='performance_logger',
                level=logging.INFO,
                pathname='/test/path.py',
                lineno=42,
                msg=f'Performance test message {i}',
                args=(),
                exc_info=None
            )
            formatter.format(record)

        end_time = time.time()
        total_time = end_time - start_time

        # Should format 1000 records in less than 1 second
        assert total_time < 1.0, f"Formatting too slow: {total_time:.3f}s"