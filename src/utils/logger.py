"""
Professional Logging System for Resume Matcher
Provides clean, color-coded terminal output with timestamps and folder organization
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
import os

class ColoredFormatter(logging.Formatter):
    """Custom formatter with color coding for different log levels"""

    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m'       # Reset color
    }

    def format(self, record):
        # Add color to levelname
        color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        reset = self.COLORS['RESET']

        # Create colored levelname
        record.colored_levelname = f"{color}{record.levelname}{reset}"

        # Format timestamp
        record.timestamp = datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S')

        # Add module path for better debugging
        record.module_path = f"{record.module}.{record.funcName}"

        return super().format(record)

class ResumeMatcherLogger:
    """Centralized logging system for Resume Matcher application"""

    def __init__(self, base_log_dir: str = "logs"):
        self.base_log_dir = Path(base_log_dir)
        self.base_log_dir.mkdir(exist_ok=True)
        self.loggers = {}

        # Create folder structure
        self._create_log_folders()

    def _create_log_folders(self):
        """Create organized log folder structure"""
        folders = [
            "core",      # Core business logic
            "agents",    # Agent operations
            "api",       # API requests/responses
            "matching",  # Matching algorithms
            "fairness",  # Bias detection
            "tests",     # Test execution
            "system"     # System-wide logs
        ]

        for folder in folders:
            (self.base_log_dir / folder).mkdir(exist_ok=True)

    def get_logger(self, name: str, log_folder: str = "system",
                   console_level: str = "INFO", file_level: str = "DEBUG") -> logging.Logger:
        """
        Get or create a logger with both console and file handlers

        Args:
            name: Logger name (usually __name__)
            log_folder: Subfolder for log files (core, agents, api, etc.)
            console_level: Console logging level
            file_level: File logging level
        """

        if name in self.loggers:
            return self.loggers[name]

        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)

        # Prevent duplicate handlers
        if logger.handlers:
            logger.handlers.clear()

        # Console handler with colors
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, console_level.upper()))

        console_format = (
            "{colored_levelname} [{timestamp}] "
            "{module_path} | {message}"
        )
        console_formatter = ColoredFormatter(
            console_format,
            style='{'
        )
        console_handler.setFormatter(console_formatter)

        # File handler (detailed, no colors)
        log_file = self.base_log_dir / log_folder / f"{name.replace('.', '_')}.log"
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(getattr(logging, file_level.upper()))

        file_format = (
            "[{asctime}] {levelname:8} {name} {funcName}:{lineno} | {message}"
        )
        file_formatter = logging.Formatter(
            file_format,
            style='{'
        )
        file_handler.setFormatter(file_formatter)

        # Add handlers
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

        self.loggers[name] = logger
        return logger

# Global logger instance
_logger_instance = None

def get_logger(name: str, log_folder: str = "system") -> logging.Logger:
    """
    Get a logger instance for the specified name and folder

    Usage:
        from src.utils.logger import get_logger
        logger = get_logger(__name__, "agents")
        logger.info("Agent operation completed successfully")
    """
    global _logger_instance

    if _logger_instance is None:
        _logger_instance = ResumeMatcherLogger()

    return _logger_instance.get_logger(name, log_folder)

def log_function_call(func):
    """Decorator to log function entry and exit"""
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__, "system")
        logger.debug(f"Entering {func.__name__} with args={args[:2]}...")  # Limit args for security

        try:
            result = func(*args, **kwargs)
            logger.debug(f"Exiting {func.__name__} successfully")
            return result
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {str(e)}")
            raise

    return wrapper

def log_performance(func):
    """Decorator to log function performance"""
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__, "system")
        start_time = datetime.now()

        try:
            result = func(*args, **kwargs)
            duration = (datetime.now() - start_time).total_seconds()
            logger.info(f"{func.__name__} completed in {duration:.3f}s")
            return result
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            logger.error(f"{func.__name__} failed after {duration:.3f}s: {str(e)}")
            raise

    return wrapper

# Status reporting functions (replacing emoji-based status)
class StatusReporter:
    """Clean status reporting without emojis"""

    def __init__(self, logger_name: str, log_folder: str = "system"):
        self.logger = get_logger(logger_name, log_folder)

    def success(self, message: str):
        """Report successful operation"""
        self.logger.info(f"SUCCESS: {message}")

    def warning(self, message: str):
        """Report warning condition"""
        self.logger.warning(f"WARNING: {message}")

    def error(self, message: str):
        """Report error condition"""
        self.logger.error(f"ERROR: {message}")

    def progress(self, message: str, current: int = None, total: int = None):
        """Report progress information"""
        if current is not None and total is not None:
            percentage = (current / total) * 100
            self.logger.info(f"PROGRESS: {message} ({current}/{total} - {percentage:.1f}%)")
        else:
            self.logger.info(f"PROGRESS: {message}")

    def system_info(self, message: str):
        """Report system information"""
        self.logger.info(f"SYSTEM: {message}")

    def test_result(self, test_name: str, passed: bool, details: str = ""):
        """Report test results"""
        status = "PASSED" if passed else "FAILED"
        message = f"TEST {status}: {test_name}"
        if details:
            message += f" | {details}"

        if passed:
            self.logger.info(message)
        else:
            self.logger.error(message)

# Utility functions for common logging patterns
def log_api_request(endpoint: str, method: str, status_code: int = None):
    """Log API request information"""
    logger = get_logger("api", "api")
    message = f"{method} {endpoint}"
    if status_code:
        message += f" -> {status_code}"
    logger.info(message)

def log_matching_operation(resume_id: str, job_count: int, match_count: int, duration: float):
    """Log matching operation results"""
    logger = get_logger("matching", "matching")
    logger.info(f"Matched resume {resume_id} against {job_count} jobs, found {match_count} matches in {duration:.3f}s")

def log_agent_message(agent_id: str, message_type: str, recipient_id: str):
    """Log agent communication"""
    logger = get_logger("agent_communication", "agents")
    logger.info(f"Agent {agent_id} sent {message_type} message to {recipient_id}")

def log_fairness_analysis(analysis_type: str, score: float, severity: str):
    """Log fairness analysis results"""
    logger = get_logger("fairness", "fairness")
    logger.info(f"Fairness analysis [{analysis_type}]: score={score:.2f}, severity={severity}")

# Configuration for different environments
def configure_logging_for_environment(environment: str = "development"):
    """Configure logging based on environment"""
    global _logger_instance

    if environment == "production":
        # Production: Less verbose console, detailed file logs
        _logger_instance = ResumeMatcherLogger()
    elif environment == "development":
        # Development: Verbose console and file logs
        _logger_instance = ResumeMatcherLogger()
    elif environment == "testing":
        # Testing: Minimal console, detailed file for debugging
        _logger_instance = ResumeMatcherLogger()

    return _logger_instance

if __name__ == "__main__":
    # Demo of the logging system
    logger = get_logger(__name__, "system")
    status = StatusReporter(__name__, "system")

    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")

    status.success("System initialization completed")
    status.progress("Loading data", 75, 100)
    status.test_result("test_user_authentication", True, "All assertions passed")
    status.test_result("test_invalid_data", False, "Expected validation error")

    # Demo performance logging
    @log_performance
    def example_function():
        import time
        time.sleep(0.1)
        return "completed"

    result = example_function()
    print(f"Function returned: {result}")