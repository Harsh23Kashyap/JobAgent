# Development Guide

This guide covers development practices, architecture, and contribution guidelines for the Resume Matcher system.

## Table of Contents

- [Development Environment Setup](#development-environment-setup)
- [Architecture Overview](#architecture-overview)
- [Code Organization](#code-organization)
- [Development Workflow](#development-workflow)
- [Testing Strategy](#testing-strategy)
- [Plugin Development](#plugin-development)
- [Configuration System](#configuration-system)
- [API Development](#api-development)
- [Performance Optimization](#performance-optimization)
- [Debugging and Troubleshooting](#debugging-and-troubleshooting)
- [Contribution Guidelines](#contribution-guidelines)

## Development Environment Setup

### Prerequisites

- Python 3.8+ (recommended: 3.11)
- Git 2.20+
- Code editor (VS Code, PyCharm, or similar)
- Terminal with bash/zsh support

### Initial Setup

```bash
# Clone repository
git clone <repository-url>
cd Matcher

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
make install
# or manually:
pip install -r requirements.txt
pip install -r requirements-test.txt

# Setup development tools
make dev-setup
# This installs pre-commit hooks and development tools
```

### Development Tools

**VS Code Extensions:**
- Python
- Pylance
- Python Docstring Generator
- GitLens
- REST Client
- YAML

**PyCharm Configuration:**
- Enable pytest as test runner
- Configure code style: Black (line length 100)
- Enable mypy type checking
- Setup run configurations for API server

### Environment Variables

Create `.env` file in project root:
```bash
# Development configuration
ENVIRONMENT=development
LOG_LEVEL=DEBUG
CONFIG_DIR=config
PYTHONPATH=.

# Optional: Database connection
DATABASE_URL=sqlite:///./test.db

# Optional: Redis connection
REDIS_URL=redis://localhost:6379

# Optional: Plugin development
PLUGIN_DEV_MODE=true
```

## Architecture Overview

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                        API Layer                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │   FastAPI   │  │   Routes    │  │   Middleware        │  │
│  │   Server    │  │   /api/v1/  │  │   (CORS, Logging)   │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                               │
┌─────────────────────────────────────────────────────────────┐
│                      Core Layer                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │   Matching  │  │   Plugin    │  │   Configuration     │  │
│  │   Engine    │  │   Manager   │  │   Manager           │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                               │
┌─────────────────────────────────────────────────────────────┐
│                      Data Layer                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │   Models    │  │   Schemas   │  │   Configuration     │  │
│  │  (Dynamic)  │  │ (Pydantic)  │  │   (JSON Files)      │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                               │
┌─────────────────────────────────────────────────────────────┐
│                    Plugin Layer                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │   Matchers  │  │  Analyzers  │  │     Filters         │  │
│  │  (Skills,   │  │ (Experience,│  │  (Location, Salary) │  │
│  │ Education)  │  │ Education)  │  │                     │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### Design Patterns

**1. Configuration-Driven Architecture:**
- All field definitions in JSON configuration files
- Dynamic Pydantic model generation
- Hot-reloading of configurations without restart

**2. Plugin Architecture:**
- Event-driven plugin communication
- Dependency injection for plugin services
- Lifecycle management (load, activate, deactivate)

**3. Singleton Pattern:**
- ConfigurationManager
- PluginManager
- StatusReporter (logging)

**4. Factory Pattern:**
- ModelFactory for dynamic model creation
- Plugin factories for different plugin types

## Code Organization

### Directory Structure

```
src/
├── api/                          # API layer
│   ├── __init__.py
│   ├── api.py                    # FastAPI application
│   ├── routes/                   # API route definitions
│   │   ├── __init__.py
│   │   ├── resumes.py           # Resume endpoints
│   │   ├── jobs.py              # Job endpoints
│   │   ├── matching.py          # Matching endpoints
│   │   └── plugins.py           # Plugin management endpoints
│   └── middleware/               # Custom middleware
│       ├── __init__.py
│       ├── cors.py              # CORS handling
│       └── logging.py           # Request logging
│
├── core/                        # Core business logic
│   ├── __init__.py
│   ├── plugin_system.py         # Plugin management
│   └── exceptions.py            # Custom exceptions
│
├── data/                        # Data layer
│   ├── __init__.py
│   ├── config_manager.py        # Configuration management
│   └── models/                  # Data models
│       ├── __init__.py
│       ├── schemas.py           # Pydantic schemas
│       └── base.py              # Base model classes
│
├── matching/                    # Matching algorithms
│   ├── __init__.py
│   ├── matcher.py              # Main matching engine
│   ├── algorithms/             # Matching algorithms
│   │   ├── __init__.py
│   │   ├── skills.py           # Skills matching
│   │   ├── experience.py       # Experience matching
│   │   └── location.py         # Location matching
│   └── scorers/                # Scoring functions
│       ├── __init__.py
│       └── weighted.py         # Weighted scoring
│
├── plugins/                    # Plugin implementations
│   ├── __init__.py
│   ├── base.py                 # Base plugin classes
│   ├── matchers/               # Matching plugins
│   │   ├── __init__.py
│   │   └── skills_matcher.py   # Skills matching plugin
│   ├── analyzers/              # Analysis plugins
│   │   ├── __init__.py
│   │   └── experience_analyzer.py
│   └── filters/                # Filter plugins
│       ├── __init__.py
│       └── salary_filter.py
│
└── utils/                      # Utility functions
    ├── __init__.py
    ├── logger.py               # Logging utilities
    ├── validators.py           # Validation functions
    └── helpers.py              # General helpers
```

### Naming Conventions

**Files and Directories:**
- Use snake_case for all file and directory names
- Use descriptive names that indicate purpose
- Group related functionality in subdirectories

**Classes:**
- Use PascalCase: `ConfigurationManager`, `PluginManager`
- Suffix interfaces with 'Interface': `MatcherInterface`
- Suffix base classes with 'Base': `BasePlugin`

**Functions and Variables:**
- Use snake_case: `calculate_match_score`, `resume_data`
- Use descriptive names that indicate purpose
- Boolean variables start with 'is_' or 'has_': `is_active`, `has_skills`

**Constants:**
- Use UPPER_SNAKE_CASE: `DEFAULT_CONFIG_DIR`, `MAX_RETRIES`

## Development Workflow

### 1. Feature Development

```bash
# Create feature branch
git checkout -b feature/new-matching-algorithm

# Make changes
# ... code development ...

# Run tests
make test

# Check code quality
make lint format type-check

# Commit changes
git add .
git commit -m "feat: add new matching algorithm for certifications"

# Push and create PR
git push origin feature/new-matching-algorithm
```

### 2. Testing Workflow

```bash
# Run specific test categories
make test-unit           # Unit tests only
make test-integration    # Integration tests only
make test-functional     # Functional tests only

# Run with coverage
make test-coverage

# Run specific test file
python -m pytest tests/unit/test_config_manager.py -v

# Run specific test function
python -m pytest tests/unit/test_config_manager.py::test_get_config -v

# Run tests with debugging
python -m pytest tests/unit/test_config_manager.py::test_get_config -v -s --pdb
```

### 3. Code Quality Workflow

```bash
# Format code
make format

# Lint code
make lint

# Type checking
make type-check

# Security scan
make security-scan

# All quality checks
make ci-test
```

### 4. Configuration Development

```bash
# Validate configuration changes
python -c "
from src.data.config_manager import ConfigurationManager
cm = ConfigurationManager()
print('Configuration validation passed')
"

# Test configuration hot-reload
# 1. Start development server: make dev
# 2. Modify config/resume_fields.json
# 3. Check logs for reload confirmation
# 4. Test API with new fields
```

## Testing Strategy

### Test Categories

**1. Unit Tests (tests/unit/):**
- Test individual functions and classes in isolation
- Mock external dependencies
- Fast execution (< 1 second per test)
- Target: 95%+ coverage

**2. Integration Tests (tests/integration/):**
- Test component interactions
- Use real configuration files
- Test database/external service integrations
- Medium execution time (1-10 seconds per test)

**3. Functional Tests (tests/functional/):**
- Test complete business workflows
- End-to-end scenarios
- User journey testing
- Longer execution time (10+ seconds per test)

### Writing Tests

**Unit Test Example:**
```python
import pytest
from unittest.mock import Mock, patch
from src.data.config_manager import ConfigurationManager

class TestConfigurationManager:
    @pytest.fixture
    def temp_config_dir(self, tmp_path):
        """Create temporary configuration directory."""
        config_dir = tmp_path / "config"
        config_dir.mkdir()

        # Create test config file
        test_config = {
            "fields": {"name": {"type": "string", "weight": 5}}
        }
        config_file = config_dir / "test_config.json"
        config_file.write_text(json.dumps(test_config))

        return str(config_dir)

    def test_get_config_returns_valid_config(self, temp_config_dir):
        """Test that get_config returns valid configuration."""
        config_manager = ConfigurationManager(temp_config_dir)

        config = config_manager.get_config("test_config")

        assert config is not None
        assert "fields" in config
        assert config["fields"]["name"]["weight"] == 5

    def test_get_config_raises_error_for_missing_file(self, temp_config_dir):
        """Test that get_config raises error for missing configuration."""
        config_manager = ConfigurationManager(temp_config_dir)

        with pytest.raises(FileNotFoundError):
            config_manager.get_config("nonexistent_config")
```

**Integration Test Example:**
```python
import pytest
from fastapi.testclient import TestClient
from src.api.api import app

class TestResumeJobIntegration:
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    def test_resume_creation_and_matching_workflow(self, client):
        """Test complete workflow: create resume, job, and match."""
        # Create resume
        resume_data = {
            "resume_id": "test_001",
            "name": "John Doe",
            "skills": ["Python", "FastAPI"]
        }
        resume_response = client.post("/api/v1/resumes", json=resume_data)
        assert resume_response.status_code == 201

        # Create job
        job_data = {
            "job_id": "job_001",
            "title": "Python Developer",
            "required_skills": ["Python", "FastAPI"]
        }
        job_response = client.post("/api/v1/jobs", json=job_data)
        assert job_response.status_code == 201

        # Calculate match
        match_request = {
            "resume_id": "test_001",
            "job_id": "job_001",
            "scoring_profile": "balanced"
        }
        match_response = client.post("/api/v1/match", json=match_request)
        assert match_response.status_code == 200

        match_data = match_response.json()
        assert match_data["match_score"] > 0.8  # High match expected
```

### Test Data Management

**Test Data Factory:**
```python
# tests/conftest.py
class TestDataFactory:
    @staticmethod
    def create_test_resume(**kwargs):
        """Create test resume with default values."""
        defaults = {
            "resume_id": "test_resume_001",
            "name": "Test User",
            "email": "test@example.com",
            "skills": ["Python", "FastAPI"],
            "years_experience": 3
        }
        defaults.update(kwargs)
        return defaults

    @staticmethod
    def create_test_job(**kwargs):
        """Create test job with default values."""
        defaults = {
            "job_id": "test_job_001",
            "title": "Software Developer",
            "required_skills": ["Python"],
            "experience_required": 2
        }
        defaults.update(kwargs)
        return defaults
```

## Plugin Development

### Plugin Types

**1. Matcher Plugins:**
- Implement specific matching algorithms
- Example: Skills matching, experience matching, location matching

**2. Analyzer Plugins:**
- Analyze and extract information from resumes/jobs
- Example: Experience analyzer, education analyzer, skills extractor

**3. Filter Plugins:**
- Filter candidates or jobs based on criteria
- Example: Salary filter, location filter, availability filter

### Creating a Plugin

**1. Basic Plugin Structure:**
```python
from src.core.plugin_system import BasePlugin
from typing import Dict, Any

class CustomSkillsMatcher(BasePlugin):
    """Custom skills matching algorithm with ML support."""

    def get_info(self) -> Dict[str, Any]:
        """Return plugin information."""
        return {
            "name": "custom_skills_matcher",
            "version": "1.0.0",
            "type": "matcher",
            "description": "ML-based skills matching with confidence scores",
            "dependencies": ["scikit-learn", "numpy"],
            "config_schema": {
                "model_path": {"type": "string", "required": True},
                "threshold": {"type": "number", "default": 0.7}
            }
        }

    async def initialize(self) -> bool:
        """Initialize plugin resources."""
        try:
            model_path = self.get_config("model_path")
            self.model = self._load_model(model_path)
            self.threshold = self.get_config("threshold", 0.7)
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize plugin: {e}")
            return False

    async def cleanup(self) -> bool:
        """Cleanup plugin resources."""
        if hasattr(self, 'model'):
            del self.model
        return True

    async def match_skills(self, resume_skills, job_skills):
        """Match skills using ML model."""
        try:
            # Prepare input features
            features = self._prepare_features(resume_skills, job_skills)

            # Get prediction
            confidence = self.model.predict_proba([features])[0][1]

            # Calculate match score
            if confidence >= self.threshold:
                match_score = min(confidence * 1.2, 1.0)  # Boost high confidence
            else:
                match_score = confidence * 0.8  # Penalize low confidence

            return {
                "match_score": match_score,
                "confidence": confidence,
                "matched_skills": self._get_matched_skills(resume_skills, job_skills),
                "missing_skills": self._get_missing_skills(resume_skills, job_skills)
            }
        except Exception as e:
            self.logger.error(f"Skills matching failed: {e}")
            return {"match_score": 0.0, "error": str(e)}

    def _prepare_features(self, resume_skills, job_skills):
        """Prepare features for ML model."""
        # Implementation depends on your ML model
        pass

    def _load_model(self, model_path):
        """Load ML model from file."""
        import joblib
        return joblib.load(model_path)
```

**2. Plugin Configuration:**
```json
{
  "plugin_directories": ["src/plugins", "custom_plugins"],
  "enabled_plugins": ["custom_skills_matcher"],
  "plugin_config": {
    "custom_skills_matcher": {
      "model_path": "models/skills_model.pkl",
      "threshold": 0.75,
      "cache_predictions": true
    }
  },
  "plugin_dependencies": {
    "custom_skills_matcher": ["enhanced_preprocessor"]
  }
}
```

**3. Plugin Events:**
```python
class CustomSkillsMatcher(BasePlugin):
    def __init__(self):
        super().__init__()

        # Subscribe to events
        self.subscribe("resume_created", self.on_resume_created)
        self.subscribe("job_created", self.on_job_created)

    async def on_resume_created(self, event_data):
        """Handle resume creation event."""
        resume_id = event_data["resume_id"]
        skills = event_data["skills"]

        # Preprocess and cache skills for faster matching
        processed_skills = await self.preprocess_skills(skills)
        await self.cache_skills(resume_id, processed_skills)

    async def on_job_created(self, event_data):
        """Handle job creation event."""
        job_id = event_data["job_id"]
        required_skills = event_data["required_skills"]

        # Preprocess job requirements
        processed_requirements = await self.preprocess_skills(required_skills)
        await self.cache_job_requirements(job_id, processed_requirements)
```

### Plugin Testing

```python
import pytest
from src.core.plugin_system import PluginManager

class TestCustomSkillsMatcher:
    @pytest.fixture
    async def plugin_manager(self):
        """Create plugin manager with test configuration."""
        manager = PluginManager(config_dir="tests/config")
        await manager.initialize()
        return manager

    @pytest.fixture
    async def skills_matcher(self, plugin_manager):
        """Load and return skills matcher plugin."""
        await plugin_manager.load_plugin("custom_skills_matcher")
        return plugin_manager.get_plugin("custom_skills_matcher")

    async def test_skills_matching_accuracy(self, skills_matcher):
        """Test skills matching accuracy."""
        resume_skills = ["Python", "Django", "PostgreSQL"]
        job_skills = ["Python", "Django", "REST API"]

        result = await skills_matcher.match_skills(resume_skills, job_skills)

        assert result["match_score"] > 0.7
        assert "Python" in result["matched_skills"]
        assert "Django" in result["matched_skills"]
        assert "REST API" in result["missing_skills"]

    async def test_plugin_initialization(self, skills_matcher):
        """Test plugin initializes correctly."""
        assert skills_matcher.is_active()
        assert hasattr(skills_matcher, 'model')
        assert skills_matcher.threshold == 0.75
```

## Configuration System

### Configuration Structure

**Field Configuration (config/resume_fields.json):**
```json
{
  "fields": {
    "basic_info": {
      "name": {
        "type": "string",
        "required": true,
        "min_length": 2,
        "max_length": 100,
        "weight": 5,
        "description": "Full name of the candidate"
      },
      "email": {
        "type": "email",
        "required": true,
        "weight": 3,
        "description": "Email address"
      }
    },
    "skills": {
      "technical_skills": {
        "type": "array",
        "required": true,
        "min_items": 1,
        "max_items": 50,
        "weight": 25,
        "description": "Technical skills and technologies"
      }
    }
  },
  "validation_rules": {
    "email_domain_whitelist": ["gmail.com", "company.com"],
    "required_sections": ["basic_info", "skills"],
    "max_total_weight": 100
  },
  "scoring_weights": {
    "total_weight": 100,
    "section_weights": {
      "basic_info": 20,
      "skills": 40,
      "experience": 40
    }
  },
  "metadata": {
    "version": "1.2.0",
    "created_by": "admin",
    "created_at": "2024-01-15T10:00:00Z",
    "environment": "production"
  }
}
```

### Dynamic Configuration Updates

**Hot Reloading:**
```python
from src.data.config_manager import ConfigurationManager

# Configuration manager automatically watches for file changes
config_manager = ConfigurationManager()

# Add new field dynamically
config = config_manager.get_config("resume_fields")
config["fields"]["certifications"] = {
    "professional_certs": {
        "type": "array",
        "required": false,
        "weight": 15
    }
}
config_manager.save_config("resume_fields", config)

# Configuration is automatically reloaded
# Models are regenerated with new fields
# API endpoints support new fields immediately
```

**Configuration Validation:**
```python
class ConfigurationValidator:
    @staticmethod
    def validate_resume_fields(config: Dict) -> List[str]:
        """Validate resume fields configuration."""
        errors = []

        # Check required keys
        required_keys = ["fields", "validation_rules", "scoring_weights", "metadata"]
        for key in required_keys:
            if key not in config:
                errors.append(f"Missing required key: {key}")

        # Validate field weights
        total_weight = 0
        for category, fields in config.get("fields", {}).items():
            for field_name, field_config in fields.items():
                weight = field_config.get("weight", 0)
                if not 0 <= weight <= 100:
                    errors.append(f"Invalid weight for {category}.{field_name}: {weight}")
                total_weight += weight

        if total_weight > 100:
            errors.append(f"Total field weights exceed 100: {total_weight}")

        return errors
```

## API Development

### Route Organization

```python
# src/api/routes/resumes.py
from fastapi import APIRouter, Depends, HTTPException
from src.data.models.schemas import ResumeCreate, ResumeResponse
from src.data.config_manager import get_config_manager

router = APIRouter(prefix="/api/v1/resumes", tags=["resumes"])

@router.post("/", response_model=ResumeResponse, status_code=201)
async def create_resume(
    resume_data: ResumeCreate,
    config_manager = Depends(get_config_manager)
):
    """Create a new resume."""
    try:
        # Validate against current schema
        model_factory = get_model_factory()
        resume_model = model_factory.get_resume_model()

        # Create resume instance
        resume = model_factory.create_resume(**resume_data.dict())

        return ResumeResponse(
            resume_id=resume.resume_id,
            status="created",
            message="Resume created successfully"
        )
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")
```

### Error Handling

```python
# src/api/middleware/error_handler.py
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from src.core.exceptions import ConfigurationError, PluginError

async def custom_exception_handler(request: Request, exc: Exception):
    """Handle custom exceptions."""
    if isinstance(exc, ConfigurationError):
        return JSONResponse(
            status_code=500,
            content={
                "error": "configuration_error",
                "message": str(exc),
                "detail": "Please check configuration files"
            }
        )

    if isinstance(exc, PluginError):
        return JSONResponse(
            status_code=503,
            content={
                "error": "plugin_error",
                "message": str(exc),
                "detail": "Plugin system unavailable"
            }
        )

    # Generic error handler
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "An unexpected error occurred"
        }
    )
```

### API Documentation

```python
# Enhanced API documentation with examples
@router.post("/", response_model=ResumeResponse, status_code=201)
async def create_resume(
    resume_data: ResumeCreate,
    config_manager = Depends(get_config_manager)
):
    """
    Create a new resume.

    **Parameters:**
    - **resume_id**: Unique identifier for the resume
    - **name**: Full name of the candidate (required)
    - **email**: Email address (required, must be valid email)
    - **skills**: Array of technical skills (at least 1 required)
    - **years_experience**: Years of professional experience

    **Returns:**
    - **resume_id**: ID of the created resume
    - **status**: Creation status
    - **message**: Success message

    **Example Request:**
    ```json
    {
        "resume_id": "resume_001",
        "name": "John Doe",
        "email": "john.doe@email.com",
        "skills": ["Python", "FastAPI", "PostgreSQL"],
        "years_experience": 5
    }
    ```

    **Example Response:**
    ```json
    {
        "resume_id": "resume_001",
        "status": "created",
        "message": "Resume created successfully"
    }
    ```
    """
```

## Performance Optimization

### Configuration Caching

```python
from functools import lru_cache
import threading

class ConfigurationManager:
    def __init__(self):
        self._cache = {}
        self._cache_lock = threading.RLock()
        self._file_watchers = {}

    @lru_cache(maxsize=128)
    def get_config(self, config_name: str) -> Dict:
        """Get configuration with caching."""
        with self._cache_lock:
            cache_key = f"{config_name}:{self._get_file_mtime(config_name)}"

            if cache_key not in self._cache:
                self._cache[cache_key] = self._load_config(config_name)

            return self._cache[cache_key]
```

### Database Connection Pooling

```python
# src/data/database.py
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

class DatabaseManager:
    def __init__(self, database_url: str):
        self.engine = create_engine(
            database_url,
            poolclass=QueuePool,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            pool_recycle=3600
        )

    def get_connection(self):
        """Get database connection from pool."""
        return self.engine.connect()
```

### Asynchronous Processing

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

class MatchingEngine:
    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=4)

    async def calculate_match_batch(self, resume_job_pairs):
        """Calculate matches for multiple pairs concurrently."""
        tasks = [
            asyncio.create_task(self._calculate_match_async(resume, job))
            for resume, job in resume_job_pairs
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)
        return results

    async def _calculate_match_async(self, resume, job):
        """Calculate match score asynchronously."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self._calculate_match_sync,
            resume, job
        )
```

## Debugging and Troubleshooting

### Logging Configuration

```python
# Enhanced logging with structured data
import structlog

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

# Usage in code
logger = structlog.get_logger()

logger.info("Resume matching completed",
           resume_id="123",
           job_id="456",
           match_score=0.85,
           duration_ms=150)
```

### Debug Utilities

```python
# src/utils/debug.py
import json
import traceback
from typing import Any

def debug_config_state(config_manager):
    """Debug configuration manager state."""
    state = {
        "loaded_configs": list(config_manager._configs.keys()),
        "cache_size": len(config_manager._cache),
        "watchers": list(config_manager._file_watchers.keys()),
        "last_reload": config_manager._last_reload
    }
    print(json.dumps(state, indent=2))

def debug_plugin_state(plugin_manager):
    """Debug plugin manager state."""
    state = {
        "loaded_plugins": {
            name: {
                "active": plugin.is_active(),
                "version": plugin.get_info().get("version"),
                "type": plugin.get_info().get("type")
            }
            for name, plugin in plugin_manager._plugins.items()
        },
        "event_subscribers": {
            event: len(subscribers)
            for event, subscribers in plugin_manager._event_subscribers.items()
        }
    }
    print(json.dumps(state, indent=2))

def trace_function_calls(func):
    """Decorator to trace function calls."""
    def wrapper(*args, **kwargs):
        print(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        try:
            result = func(*args, **kwargs)
            print(f"{func.__name__} returned: {result}")
            return result
        except Exception as e:
            print(f"{func.__name__} raised: {e}")
            traceback.print_exc()
            raise
    return wrapper
```

### Performance Profiling

```python
# src/utils/profiling.py
import cProfile
import pstats
import time
from functools import wraps

def profile_function(func):
    """Decorator to profile function performance."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        profiler = cProfile.Profile()
        profiler.enable()

        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()

        profiler.disable()

        # Save profiling data
        stats = pstats.Stats(profiler)
        stats.sort_stats('cumulative')
        stats.dump_stats(f"profile_{func.__name__}_{int(time.time())}.prof")

        print(f"{func.__name__} took {end_time - start_time:.4f} seconds")
        return result
    return wrapper

# Usage
@profile_function
def calculate_complex_match(resume, job):
    # Complex matching logic
    pass
```

## Contribution Guidelines

### Code Style

**Black Configuration (.pyproject.toml):**
```toml
[tool.black]
line-length = 100
target-version = ['py38', 'py39', 'py310', 'py311']
include = '\.pyi?$'
extend-exclude = '''
/(
  # directories
  \.eggs
  | \.git
  | \.hg
  | \.mypy_cache
  | \.tox
  | \.venv
  | build
  | dist
)/
'''
```

**Import Organization (isort):**
```python
# Standard library imports
import json
import os
from typing import Dict, List, Optional

# Third-party imports
import pytest
from fastapi import FastAPI
from pydantic import BaseModel

# Local application imports
from src.data.config_manager import ConfigurationManager
from src.core.plugin_system import PluginManager
```

### Documentation Standards

**Docstring Format:**
```python
def calculate_match_score(resume: Dict, job: Dict, weights: Dict) -> float:
    """
    Calculate match score between resume and job posting.

    Args:
        resume: Resume data dictionary containing skills, experience, etc.
        job: Job posting data dictionary with requirements.
        weights: Scoring weights configuration.

    Returns:
        Match score between 0.0 and 1.0.

    Raises:
        ValueError: If required fields are missing.
        ConfigurationError: If weights configuration is invalid.

    Example:
        >>> resume = {"skills": ["Python", "FastAPI"]}
        >>> job = {"required_skills": ["Python"]}
        >>> weights = {"skills_weight": 0.8}
        >>> calculate_match_score(resume, job, weights)
        0.85
    """
```

### Pull Request Process

1. **Create Issue First:** Describe the problem or feature request
2. **Fork Repository:** Create your own fork for development
3. **Create Feature Branch:** Use descriptive branch names
4. **Write Tests:** Maintain 95%+ test coverage
5. **Update Documentation:** Document new features and changes
6. **Run Quality Checks:** Ensure all checks pass
7. **Submit Pull Request:** Use provided PR template
8. **Address Feedback:** Respond to review comments promptly

### Git Commit Messages

**Format:**
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Examples:**
```
feat(matching): add ML-based skills matching algorithm

Implement new skills matching algorithm using scikit-learn.
Includes confidence scoring and skill gap analysis.

Closes #123
```

```
fix(config): handle missing configuration files gracefully

Add proper error handling when configuration files are missing.
Return default configuration with warning message.

Fixes #456
```

This development guide provides comprehensive information for contributing to and extending the Resume Matcher system. Follow these guidelines to maintain code quality and consistency across the project.