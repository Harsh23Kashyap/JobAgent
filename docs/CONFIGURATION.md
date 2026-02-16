# Configuration Guide

This guide provides comprehensive information about configuring the Resume Matcher system, including field definitions, scoring profiles, plugin settings, and system parameters.

## Table of Contents

- [Overview](#overview)
- [Configuration Structure](#configuration-structure)
- [Resume Field Configuration](#resume-field-configuration)
- [Job Field Configuration](#job-field-configuration)
- [Scoring Configuration](#scoring-configuration)
- [Plugin Configuration](#plugin-configuration)
- [System Configuration](#system-configuration)
- [Environment-Specific Configuration](#environment-specific-configuration)
- [Configuration Validation](#configuration-validation)
- [Hot Reloading](#hot-reloading)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)

## Overview

The Resume Matcher system is entirely configuration-driven, allowing you to modify field definitions, scoring algorithms, and system behavior without changing code. All configurations are stored in JSON files within the `config/` directory.

### Key Benefits

- **No Code Changes**: Add/modify fields without touching application code
- **Hot Reloading**: Configuration changes applied without system restart
- **Version Control**: Track configuration changes through git
- **Environment-Specific**: Different configurations for dev/staging/production
- **Validation**: Automatic validation of configuration changes

### Configuration Files

```
config/
├── resume_fields.json          # Resume field definitions
├── job_fields.json            # Job field definitions
├── scoring_weights.json       # Scoring profiles and weights
├── plugins.json              # Plugin configuration
├── system.json               # System-wide settings
├── environments/             # Environment-specific configs
│   ├── development.json
│   ├── staging.json
│   └── production.json
└── validation/              # Validation schemas
    ├── field_types.json
    └── weight_limits.json
```

## Configuration Structure

### Base Configuration Format

All configuration files follow this structure:

```json
{
  "version": "1.0.0",
  "metadata": {
    "created_by": "admin",
    "created_at": "2024-01-15T10:00:00Z",
    "environment": "production",
    "description": "Configuration description"
  },
  "configuration_data": {
    // Specific configuration content
  },
  "validation_rules": {
    // Validation settings
  }
}
```

### Field Definition Schema

```json
{
  "field_name": {
    "type": "string|integer|float|array|boolean|email|url|date",
    "required": true|false,
    "weight": 0-100,
    "min_length": integer,
    "max_length": integer,
    "min_value": number,
    "max_value": number,
    "min_items": integer,
    "max_items": integer,
    "pattern": "regex_pattern",
    "enum": ["value1", "value2"],
    "description": "Field description",
    "validation_rules": {
      "custom_rule_name": "rule_value"
    },
    "display_options": {
      "label": "Display Label",
      "placeholder": "Placeholder text",
      "help_text": "Help information"
    }
  }
}
```

## Resume Field Configuration

### File: `config/resume_fields.json`

This file defines all available resume fields, their types, validation rules, and scoring weights.

```json
{
  "version": "2.1.0",
  "metadata": {
    "created_by": "hr_admin",
    "created_at": "2024-01-15T10:00:00Z",
    "environment": "production",
    "description": "Resume field definitions with comprehensive validation"
  },
  "fields": {
    "basic_info": {
      "resume_id": {
        "type": "string",
        "required": true,
        "min_length": 3,
        "max_length": 50,
        "pattern": "^[a-zA-Z0-9_-]+$",
        "weight": 0,
        "description": "Unique resume identifier"
      },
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
        "description": "Primary email address",
        "validation_rules": {
          "domain_whitelist": ["gmail.com", "yahoo.com", "company.com"],
          "no_disposable_emails": true
        }
      },
      "phone": {
        "type": "string",
        "required": false,
        "pattern": "^\\+?[1-9]\\d{1,14}$",
        "weight": 2,
        "description": "Phone number in international format"
      }
    },
    "skills": {
      "technical_skills": {
        "type": "array",
        "required": true,
        "min_items": 1,
        "max_items": 50,
        "weight": 25,
        "description": "Technical skills and technologies",
        "validation_rules": {
          "skill_categories": ["programming", "frameworks", "databases", "tools"],
          "validate_against_taxonomy": true
        }
      },
      "soft_skills": {
        "type": "array",
        "required": false,
        "max_items": 20,
        "weight": 8,
        "description": "Soft skills and personal qualities"
      },
      "languages": {
        "type": "array",
        "required": false,
        "max_items": 10,
        "weight": 5,
        "description": "Spoken languages with proficiency levels"
      }
    },
    "experience": {
      "years_experience": {
        "type": "integer",
        "required": true,
        "min_value": 0,
        "max_value": 50,
        "weight": 20,
        "description": "Total years of professional experience"
      },
      "experience_text": {
        "type": "string",
        "required": false,
        "max_length": 5000,
        "weight": 15,
        "description": "Detailed work experience description"
      },
      "previous_companies": {
        "type": "array",
        "required": false,
        "max_items": 20,
        "weight": 5,
        "description": "List of previous employers"
      }
    },
    "education": {
      "education_level": {
        "type": "string",
        "required": false,
        "enum": ["high_school", "associate", "bachelor", "master", "phd"],
        "weight": 8,
        "description": "Highest level of education completed"
      },
      "degree": {
        "type": "string",
        "required": false,
        "max_length": 200,
        "weight": 6,
        "description": "Degree title and field of study"
      },
      "university": {
        "type": "string",
        "required": false,
        "max_length": 200,
        "weight": 3,
        "description": "Educational institution name"
      }
    },
    "certifications": {
      "professional_certs": {
        "type": "array",
        "required": false,
        "max_items": 20,
        "weight": 10,
        "description": "Professional certifications and credentials"
      },
      "cert_expiry_dates": {
        "type": "array",
        "required": false,
        "weight": 2,
        "description": "Certification expiry dates"
      }
    },
    "preferences": {
      "location": {
        "type": "string",
        "required": false,
        "max_length": 200,
        "weight": 8,
        "description": "Preferred work location"
      },
      "remote_work": {
        "type": "boolean",
        "required": false,
        "weight": 3,
        "description": "Open to remote work"
      },
      "salary_expectation_min": {
        "type": "integer",
        "required": false,
        "min_value": 0,
        "max_value": 1000000,
        "weight": 7,
        "description": "Minimum salary expectation"
      },
      "salary_expectation_max": {
        "type": "integer",
        "required": false,
        "min_value": 0,
        "max_value": 1000000,
        "weight": 7,
        "description": "Maximum salary expectation"
      },
      "availability": {
        "type": "string",
        "required": false,
        "enum": ["immediate", "2_weeks", "1_month", "2_months", "3_months"],
        "weight": 4,
        "description": "Availability to start new position"
      }
    }
  },
  "validation_rules": {
    "required_sections": ["basic_info", "skills", "experience"],
    "max_total_weight": 150,
    "email_validation": {
      "strict_mode": true,
      "check_mx_record": false
    },
    "skill_validation": {
      "use_skill_taxonomy": true,
      "allow_custom_skills": true,
      "max_skill_length": 50
    }
  },
  "scoring_weights": {
    "section_weights": {
      "basic_info": 10,
      "skills": 40,
      "experience": 30,
      "education": 15,
      "certifications": 10,
      "preferences": 15
    },
    "total_weight": 120
  }
}
```

### Adding New Resume Fields

To add a new field to resumes:

1. **Edit `config/resume_fields.json`**:
```json
{
  "fields": {
    "portfolio": {
      "github_url": {
        "type": "url",
        "required": false,
        "weight": 5,
        "description": "GitHub profile URL",
        "pattern": "^https://github\\.com/[a-zA-Z0-9_-]+$"
      },
      "portfolio_website": {
        "type": "url",
        "required": false,
        "weight": 7,
        "description": "Personal portfolio website"
      }
    }
  }
}
```

2. **The field becomes immediately available** - no code changes needed!

3. **Test the new field**:
```bash
curl -X POST "http://localhost:8000/api/v1/resumes" \
  -H "Content-Type: application/json" \
  -d '{
    "resume_id": "test_001",
    "name": "John Doe",
    "github_url": "https://github.com/johndoe",
    "portfolio_website": "https://johndoe.dev"
  }'
```

## Job Field Configuration

### File: `config/job_fields.json`

This file defines all available job posting fields.

```json
{
  "version": "2.0.0",
  "metadata": {
    "created_by": "hr_admin",
    "created_at": "2024-01-15T10:00:00Z",
    "environment": "production",
    "description": "Job posting field definitions"
  },
  "fields": {
    "basic_info": {
      "job_id": {
        "type": "string",
        "required": true,
        "min_length": 3,
        "max_length": 50,
        "pattern": "^[a-zA-Z0-9_-]+$",
        "weight": 0,
        "description": "Unique job identifier"
      },
      "title": {
        "type": "string",
        "required": true,
        "min_length": 5,
        "max_length": 200,
        "weight": 10,
        "description": "Job title"
      },
      "company": {
        "type": "string",
        "required": true,
        "min_length": 2,
        "max_length": 200,
        "weight": 5,
        "description": "Company name"
      },
      "description": {
        "type": "string",
        "required": false,
        "max_length": 10000,
        "weight": 8,
        "description": "Detailed job description"
      }
    },
    "requirements": {
      "required_skills": {
        "type": "array",
        "required": true,
        "min_items": 1,
        "max_items": 30,
        "weight": 30,
        "description": "Required technical skills"
      },
      "preferred_skills": {
        "type": "array",
        "required": false,
        "max_items": 20,
        "weight": 15,
        "description": "Preferred additional skills"
      },
      "experience_required": {
        "type": "integer",
        "required": true,
        "min_value": 0,
        "max_value": 20,
        "weight": 20,
        "description": "Minimum years of experience required"
      },
      "education_required": {
        "type": "string",
        "required": false,
        "enum": ["high_school", "associate", "bachelor", "master", "phd"],
        "weight": 10,
        "description": "Minimum education level required"
      }
    },
    "compensation": {
      "salary_range_min": {
        "type": "integer",
        "required": false,
        "min_value": 0,
        "max_value": 1000000,
        "weight": 15,
        "description": "Minimum salary"
      },
      "salary_range_max": {
        "type": "integer",
        "required": false,
        "min_value": 0,
        "max_value": 1000000,
        "weight": 15,
        "description": "Maximum salary"
      },
      "benefits": {
        "type": "array",
        "required": false,
        "max_items": 20,
        "weight": 8,
        "description": "Employee benefits offered"
      }
    },
    "logistics": {
      "location": {
        "type": "string",
        "required": false,
        "max_length": 200,
        "weight": 12,
        "description": "Job location"
      },
      "remote_allowed": {
        "type": "boolean",
        "required": false,
        "weight": 10,
        "description": "Remote work allowed"
      },
      "employment_type": {
        "type": "string",
        "required": false,
        "enum": ["full_time", "part_time", "contract", "temporary", "internship"],
        "weight": 5,
        "description": "Type of employment"
      }
    }
  },
  "validation_rules": {
    "required_sections": ["basic_info", "requirements"],
    "salary_validation": {
      "min_must_be_less_than_max": true,
      "reasonable_range_check": true
    }
  }
}
```

## Scoring Configuration

### File: `config/scoring_weights.json`

This file defines scoring profiles and algorithm weights.

```json
{
  "version": "3.0.0",
  "metadata": {
    "created_by": "data_scientist",
    "created_at": "2024-01-15T10:00:00Z",
    "environment": "production",
    "description": "Scoring algorithms and weight profiles"
  },
  "weighting_profiles": {
    "balanced": {
      "description": "Balanced scoring across all factors",
      "skills_matching": 35,
      "experience_matching": 25,
      "location_compatibility": 20,
      "salary_alignment": 20,
      "total": 100
    },
    "skills_focused": {
      "description": "Heavy emphasis on technical skills",
      "skills_matching": 50,
      "experience_matching": 30,
      "location_compatibility": 10,
      "salary_alignment": 10,
      "total": 100
    },
    "experience_focused": {
      "description": "Emphasis on experience and seniority",
      "skills_matching": 25,
      "experience_matching": 45,
      "location_compatibility": 15,
      "salary_alignment": 15,
      "total": 100
    },
    "startup_focused": {
      "description": "Flexible profile for startup environments",
      "skills_matching": 40,
      "experience_matching": 20,
      "location_compatibility": 25,
      "salary_alignment": 15,
      "total": 100
    },
    "enterprise_focused": {
      "description": "Conservative profile for large enterprises",
      "skills_matching": 30,
      "experience_matching": 35,
      "location_compatibility": 15,
      "salary_alignment": 20,
      "total": 100
    }
  },
  "algorithm_weights": {
    "skills_matching": {
      "exact_match_bonus": 1.2,
      "partial_match_penalty": 0.8,
      "missing_critical_skill_penalty": 0.6,
      "extra_skill_bonus": 1.1,
      "skill_category_weights": {
        "programming_languages": 0.4,
        "frameworks": 0.3,
        "databases": 0.2,
        "tools": 0.1
      }
    },
    "experience_matching": {
      "exact_experience_bonus": 1.0,
      "overqualified_penalty": 0.9,
      "underqualified_penalty": 0.7,
      "experience_gap_threshold": 2,
      "senior_experience_bonus": 1.1
    },
    "location_compatibility": {
      "exact_location_bonus": 1.0,
      "same_city_bonus": 0.9,
      "same_state_bonus": 0.7,
      "remote_work_bonus": 0.95,
      "relocation_penalty": 0.6
    },
    "salary_alignment": {
      "perfect_fit_bonus": 1.0,
      "within_range_bonus": 0.9,
      "slightly_over_penalty": 0.8,
      "significantly_over_penalty": 0.6,
      "range_flexibility": 0.1
    }
  },
  "threshold_settings": {
    "minimum_match_score": {
      "default": 0.6,
      "balanced": 0.65,
      "skills_focused": 0.7,
      "experience_focused": 0.6,
      "startup_focused": 0.55,
      "enterprise_focused": 0.7
    },
    "excellent_match_threshold": 0.9,
    "good_match_threshold": 0.75,
    "fair_match_threshold": 0.6
  },
  "matching_algorithms": {
    "skills_algorithm": {
      "type": "weighted_jaccard",
      "parameters": {
        "case_sensitive": false,
        "fuzzy_matching": true,
        "fuzzy_threshold": 0.8,
        "synonym_matching": true
      }
    },
    "experience_algorithm": {
      "type": "gaussian_decay",
      "parameters": {
        "optimal_ratio": 1.2,
        "decay_rate": 0.1
      }
    },
    "location_algorithm": {
      "type": "hierarchical_scoring",
      "parameters": {
        "use_geocoding": false,
        "distance_threshold_km": 50
      }
    },
    "salary_algorithm": {
      "type": "range_overlap",
      "parameters": {
        "negotiation_factor": 0.1,
        "currency_conversion": true
      }
    }
  }
}
```

### Creating Custom Scoring Profiles

To create a custom scoring profile for specific use cases:

```json
{
  "weighting_profiles": {
    "remote_first": {
      "description": "Profile optimized for remote-first companies",
      "skills_matching": 45,
      "experience_matching": 30,
      "location_compatibility": 5,
      "salary_alignment": 20,
      "communication_skills": 10,
      "total": 110
    },
    "junior_developer": {
      "description": "Profile for hiring junior developers",
      "skills_matching": 40,
      "experience_matching": 15,
      "location_compatibility": 20,
      "salary_alignment": 15,
      "education_background": 20,
      "learning_potential": 15,
      "total": 125
    }
  }
}
```

## Plugin Configuration

### File: `config/plugins.json`

This file manages plugin loading, activation, and configuration.

```json
{
  "version": "1.5.0",
  "metadata": {
    "created_by": "system_admin",
    "created_at": "2024-01-15T10:00:00Z",
    "environment": "production",
    "description": "Plugin system configuration"
  },
  "plugin_directories": [
    "src/plugins",
    "custom_plugins",
    "/opt/resume-matcher/external_plugins"
  ],
  "enabled_plugins": [
    "enhanced_skills_matcher",
    "ml_experience_analyzer",
    "location_geocoder",
    "salary_benchmarker"
  ],
  "plugin_load_order": [
    "enhanced_skills_matcher",
    "ml_experience_analyzer",
    "location_geocoder",
    "salary_benchmarker"
  ],
  "plugin_config": {
    "enhanced_skills_matcher": {
      "ml_model_path": "models/skills_embeddings.pkl",
      "similarity_threshold": 0.75,
      "use_synonyms": true,
      "synonym_database": "config/skill_synonyms.json",
      "cache_embeddings": true,
      "batch_processing": true
    },
    "ml_experience_analyzer": {
      "model_type": "gradient_boosting",
      "model_path": "models/experience_classifier.pkl",
      "feature_extractors": [
        "job_titles",
        "company_size",
        "industry_type",
        "role_progression"
      ],
      "confidence_threshold": 0.8
    },
    "location_geocoder": {
      "geocoding_service": "mapbox",
      "api_key_env": "MAPBOX_API_KEY",
      "cache_results": true,
      "distance_metric": "haversine",
      "max_distance_km": 100
    },
    "salary_benchmarker": {
      "data_source": "glassdoor_api",
      "update_frequency": "weekly",
      "location_adjustment": true,
      "experience_adjustment": true,
      "company_size_adjustment": true
    }
  },
  "plugin_dependencies": {
    "ml_experience_analyzer": ["enhanced_skills_matcher"],
    "salary_benchmarker": ["location_geocoder"]
  },
  "plugin_security": {
    "sandbox_mode": true,
    "allowed_imports": [
      "numpy",
      "pandas",
      "scikit-learn",
      "requests"
    ],
    "restricted_operations": [
      "file_system_write",
      "network_access_external",
      "subprocess_execution"
    ]
  },
  "event_configuration": {
    "enabled_events": [
      "resume_created",
      "job_created",
      "match_calculated",
      "plugin_activated",
      "plugin_deactivated"
    ],
    "event_queue_size": 1000,
    "async_processing": true
  }
}
```

## System Configuration

### File: `config/system.json`

This file contains system-wide settings and operational parameters.

```json
{
  "version": "1.0.0",
  "metadata": {
    "created_by": "system_admin",
    "created_at": "2024-01-15T10:00:00Z",
    "environment": "production",
    "description": "System-wide configuration settings"
  },
  "application": {
    "name": "Resume Matcher",
    "version": "2.0.0",
    "debug_mode": false,
    "max_concurrent_requests": 100,
    "request_timeout_seconds": 30
  },
  "logging": {
    "level": "INFO",
    "format": "structured",
    "output_destinations": ["file", "console"],
    "log_directory": "logs",
    "max_file_size_mb": 100,
    "backup_count": 10,
    "component_levels": {
      "matching": "DEBUG",
      "plugins": "INFO",
      "api": "INFO",
      "config": "WARNING"
    }
  },
  "performance": {
    "cache_enabled": true,
    "cache_ttl_seconds": 3600,
    "max_cache_size_mb": 512,
    "async_processing": true,
    "worker_threads": 4,
    "batch_size_limit": 100
  },
  "security": {
    "rate_limiting": {
      "enabled": true,
      "requests_per_minute": 100,
      "burst_limit": 20
    },
    "cors": {
      "enabled": true,
      "allowed_origins": ["*"],
      "allowed_methods": ["GET", "POST", "PUT", "DELETE"],
      "allowed_headers": ["*"]
    },
    "input_validation": {
      "strict_mode": true,
      "max_request_size_mb": 10,
      "sanitize_inputs": true
    }
  },
  "database": {
    "connection_pool_size": 20,
    "connection_timeout_seconds": 30,
    "query_timeout_seconds": 60,
    "retry_attempts": 3,
    "backup_enabled": true,
    "backup_frequency": "daily"
  },
  "monitoring": {
    "health_check_interval_seconds": 30,
    "metrics_collection": true,
    "metrics_retention_days": 30,
    "alert_thresholds": {
      "error_rate_percent": 5,
      "response_time_ms": 1000,
      "memory_usage_percent": 85,
      "cpu_usage_percent": 80
    }
  }
}
```

## Environment-Specific Configuration

### Development Environment

**File: `config/environments/development.json`**

```json
{
  "environment": "development",
  "overrides": {
    "application": {
      "debug_mode": true
    },
    "logging": {
      "level": "DEBUG",
      "output_destinations": ["console"]
    },
    "security": {
      "rate_limiting": {
        "enabled": false
      },
      "input_validation": {
        "strict_mode": false
      }
    },
    "database": {
      "connection_pool_size": 5
    }
  },
  "development_features": {
    "hot_reload": true,
    "mock_external_apis": true,
    "test_data_generation": true,
    "profiling_enabled": true
  }
}
```

### Production Environment

**File: `config/environments/production.json`**

```json
{
  "environment": "production",
  "overrides": {
    "application": {
      "debug_mode": false,
      "max_concurrent_requests": 500
    },
    "logging": {
      "level": "INFO",
      "output_destinations": ["file"],
      "structured_logs": true
    },
    "security": {
      "rate_limiting": {
        "enabled": true,
        "requests_per_minute": 60
      },
      "input_validation": {
        "strict_mode": true
      },
      "cors": {
        "allowed_origins": ["https://yourdomain.com"]
      }
    },
    "performance": {
      "cache_ttl_seconds": 7200,
      "worker_threads": 8
    }
  },
  "production_features": {
    "ssl_required": true,
    "encryption_at_rest": true,
    "audit_logging": true,
    "backup_replication": true
  }
}
```

## Configuration Validation

### Validation Rules

The system automatically validates configurations using these rules:

```python
# Field weight validation
def validate_field_weights(config):
    """Validate field weights are within acceptable ranges."""
    for category, fields in config.get('fields', {}).items():
        for field_name, field_config in fields.items():
            weight = field_config.get('weight', 0)
            if not 0 <= weight <= 100:
                raise ValidationError(f"Invalid weight for {field_name}: {weight}")

# Scoring profile validation
def validate_scoring_profiles(config):
    """Validate scoring profiles sum to 100%."""
    for profile_name, profile in config.get('weighting_profiles', {}).items():
        total = sum(v for k, v in profile.items() if k != 'description')
        if not 95 <= total <= 105:  # Allow 5% tolerance
            raise ValidationError(f"Profile {profile_name} weights sum to {total}")
```

### Custom Validation Rules

You can define custom validation rules in configuration:

```json
{
  "validation_rules": {
    "custom_rules": [
      {
        "name": "email_domain_check",
        "field": "basic_info.email",
        "rule": "must_end_with",
        "value": ["@company.com", "@gmail.com"],
        "error_message": "Email must be from approved domains"
      },
      {
        "name": "experience_salary_correlation",
        "fields": ["experience.years_experience", "preferences.salary_expectation_min"],
        "rule": "correlation_check",
        "parameters": {
          "min_salary_per_year": 50000,
          "max_salary_per_year": 200000
        }
      }
    ]
  }
}
```

## Hot Reloading

The configuration system supports hot reloading - changes are applied without restarting the application.

### How It Works

1. **File Watching**: System monitors configuration files for changes
2. **Validation**: Changes are validated before being applied
3. **Model Regeneration**: Pydantic models are regenerated with new fields
4. **Plugin Notification**: Plugins are notified of relevant changes
5. **Cache Invalidation**: Cached configurations are cleared

### Triggering Reload

Configuration reloads automatically, but you can trigger manual reload:

```python
from src.data.config_manager import ConfigurationManager

config_manager = ConfigurationManager()
config_manager.reload_all_configs()
```

### Monitoring Reloads

Check logs for reload notifications:

```
[2024-01-15 10:30:00] INFO [config] Configuration file changed: resume_fields.json
[2024-01-15 10:30:00] INFO [config] Validating configuration changes...
[2024-01-15 10:30:00] INFO [config] Regenerating models with new fields...
[2024-01-15 10:30:01] INFO [config] Configuration reload completed successfully
```

## Best Practices

### 1. Version Control Configuration

```bash
# Track all configuration changes
git add config/
git commit -m "config: add new certification fields for resumes"

# Use branching for configuration experiments
git checkout -b config/experiment-new-scoring
# Make changes
git checkout main
git merge config/experiment-new-scoring
```

### 2. Gradual Configuration Changes

```json
{
  "fields": {
    "new_section": {
      "experimental_field": {
        "type": "string",
        "required": false,
        "weight": 0,
        "description": "Experimental field - weight set to 0 during testing"
      }
    }
  }
}
```

### 3. Environment-Specific Overrides

```json
{
  "weighting_profiles": {
    "production_balanced": {
      "skills_matching": 35,
      "experience_matching": 25,
      "location_compatibility": 20,
      "salary_alignment": 20
    },
    "development_testing": {
      "skills_matching": 100,
      "experience_matching": 0,
      "location_compatibility": 0,
      "salary_alignment": 0
    }
  }
}
```

### 4. Configuration Documentation

```json
{
  "fields": {
    "technical_assessment": {
      "coding_score": {
        "type": "integer",
        "required": false,
        "min_value": 0,
        "max_value": 100,
        "weight": 15,
        "description": "Score from technical coding assessment (0-100)",
        "display_options": {
          "label": "Coding Assessment Score",
          "help_text": "Enter the score from the candidate's coding assessment"
        },
        "validation_rules": {
          "assessment_date_required": true,
          "assessor_id_required": true
        }
      }
    }
  }
}
```

### 5. Configuration Backup

```bash
# Create backup before major changes
cp -r config/ config_backup_$(date +%Y%m%d_%H%M%S)/

# Or use git tags for configuration releases
git tag -a config-v2.1 -m "Resume fields v2.1 with certification support"
```

## Troubleshooting

### Common Issues

**1. Configuration Validation Errors**

```
Error: Invalid weight for skills.technical_skills: 150
Solution: Ensure all weights are between 0-100
```

**2. Field Type Mismatches**

```
Error: Field 'years_experience' expects integer, got string
Solution: Check data types in field definitions
```

**3. Missing Required Fields**

```
Error: Missing required field: basic_info.name
Solution: Ensure all required fields are present in data
```

**4. Scoring Profile Sum Errors**

```
Error: Scoring profile 'custom' weights sum to 110, expected ~100
Solution: Adjust profile weights to sum to 100
```

### Debug Configuration Issues

```python
# Debug configuration loading
from src.data.config_manager import ConfigurationManager

config_mgr = ConfigurationManager()

# Check loaded configurations
print(f"Loaded configs: {list(config_mgr._configs.keys())}")

# Validate specific configuration
try:
    config = config_mgr.get_config("resume_fields")
    print("Configuration loaded successfully")
except Exception as e:
    print(f"Configuration error: {e}")

# Check field weights
weights = config_mgr.get_all_field_weights("resume_fields")
total_weight = sum(weights.values())
print(f"Total field weight: {total_weight}")
```

### Configuration Recovery

```bash
# Restore from backup
cp -r config_backup_20240115_100000/* config/

# Or restore from git
git checkout HEAD~1 -- config/

# Restart application to reload
sudo systemctl restart resume-matcher
```

This configuration guide provides comprehensive information for managing all aspects of the Resume Matcher system through configuration files. The system's configuration-driven design allows for maximum flexibility without requiring code changes.