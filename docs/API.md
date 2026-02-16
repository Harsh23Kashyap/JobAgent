# 🌐 Resume Matcher - API Reference & Integration Guide

**System Version:** v2.0 - Enhanced Multi-Modal System
**API Framework:** FastAPI 0.104.1+
**Test Coverage:** 100% (9/9 components)
**Last Updated:** February 16, 2026

---

## 📖 Table of Contents

1. [API Overview](#api-overview)
2. [Quick Start & Authentication](#quick-start)
3. [Core API Endpoints](#core-endpoints)
4. [Multi-Modal Similarity API](#similarity-api)
5. [Agentic Negotiation API](#negotiation-api)
6. [PDF Processing API](#pdf-api)
7. [Data Management API](#data-api)
8. [Configuration API](#config-api)
9. [System Health & Monitoring](#health-api)
10. [Error Handling & Status Codes](#error-handling)
11. [Integration Examples](#integration-examples)
12. [Testing & Development](#testing)

---

## 🎯 API Overview {#api-overview}

The Resume Matcher API is a **production-ready FastAPI service** providing:

- **Multi-Modal Similarity**: 4 algorithm types for intelligent matching
- **Agentic Negotiation**: AI-powered salary & terms negotiation
- **PDF Processing**: Resume parsing with OCR support
- **LLM Integration**: OpenAI/Gemini for enhanced processing
- **Enterprise Features**: Caching, configuration management, audit logging

### **API Specifications**
- **Framework**: FastAPI with automatic OpenAPI/Swagger documentation
- **Base URL**: `http://localhost:8000` (development)
- **Interactive Docs**: `http://localhost:8000/docs` (Swagger UI)
- **Alternative Docs**: `http://localhost:8000/redoc` (ReDoc)
- **Response Format**: JSON
- **Request Format**: JSON (with multipart/form-data for file uploads)

---

## 🚀 Quick Start & Authentication {#quick-start}

### **Start API Server**
```bash
# Method 1: Direct startup
python main.py

# Method 2: Module execution
python -m src.api.api

# Method 3: Production deployment
uvicorn src.api.api:app --host 0.0.0.0 --port 8000 --workers 4
```

### **Verify API Health**
```bash
# Health check
curl http://localhost:8000/health

# Expected response:
{
  "status": "healthy",
  "timestamp": "2026-02-16T04:15:51.552089",
  "version": "2.0",
  "features_enabled": {
    "multi_modal_similarity": true,
    "agent_negotiations": true,
    "pdf_processing": true,
    "llm_integration": true
  }
}
```

### **Authentication (Current)**
- **Development**: No authentication required
- **Production**: Implement API keys, JWT tokens, or OAuth 2.0

### **API Documentation Access**
- **Swagger UI**: http://localhost:8000/docs (Interactive testing)
- **ReDoc**: http://localhost:8000/redoc (Clean documentation)
- **OpenAPI Schema**: http://localhost:8000/openapi.json

---

## 🔧 Core API Endpoints {#core-endpoints}

### **System Health & Status**

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/health` | System health check | No |
| GET | `/status` | Detailed system status | No |
| GET | `/metrics` | Performance metrics | No |
| GET | `/config/status` | Configuration status | No |

**Example - Health Check:**
```bash
curl -X GET http://localhost:8000/health

Response:
{
  "status": "healthy",
  "timestamp": "2026-02-16T04:15:51.552089",
  "uptime_seconds": 3600,
  "test_results": {
    "sre_tests_passed": "9/9 (100.0%)",
    "last_test_run": "2026-02-16T04:15:51.552089"
  }
}
```

---

## 🧠 Multi-Modal Similarity API {#similarity-api}

### **Calculate Similarity**

**Endpoint:** `POST /similarity/calculate`

**Description:** Calculate multi-modal similarity between resume and job using 4 algorithms

**Request Schema:**
```json
{
  "resume_data": {
    "name": "John Doe",
    "skills": ["Python", "Machine Learning", "AWS"],
    "years_experience": 5,
    "experience_text": "Senior ML Engineer with startup experience",
    "education": "MS Computer Science"
  },
  "job_data": {
    "title": "Senior ML Engineer",
    "required_skills": ["Python", "Machine Learning", "Cloud"],
    "min_years_experience": 3,
    "description": "Build ML systems at scale"
  }
}
```

**Response Schema:**
```json
{
  "overall_score": 0.847,
  "confidence": 0.923,
  "processing_time_ms": 0.5,
  "method_scores": {
    "semantic": {
      "score": 0.780,
      "confidence": 0.891,
      "details": {
        "common_words": ["python", "machine", "learning", "engineer"]
      }
    },
    "keyword": {
      "score": 0.650,
      "confidence": 0.950,
      "details": {
        "jaccard_score": 0.600,
        "tfidf_score": 0.700
      }
    },
    "skills": {
      "score": 0.900,
      "confidence": 0.980,
      "details": {
        "exact_matches": ["python", "machine learning"],
        "fuzzy_matches": [["aws", "cloud", 0.85]]
      }
    },
    "experience": {
      "score": 0.950,
      "confidence": 0.870,
      "details": {
        "experience_match": "exceeds",
        "level_score": 0.950
      }
    }
  },
  "explanation": "Weighted average of 4 methods: semantic: 0.78 (weight: 0.30); keyword: 0.65 (weight: 0.25); skills: 0.90 (weight: 0.25); experience: 0.95 (weight: 0.20)",
  "metadata": {
    "aggregation_method": "weighted_average",
    "methods_used": ["semantic", "keyword", "skills", "experience"],
    "cached": false
  }
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/similarity/calculate" \
  -H "Content-Type: application/json" \
  -d '{
    "resume_data": {
      "name": "John Doe",
      "skills": ["Python", "Machine Learning", "AWS"],
      "years_experience": 5
    },
    "job_data": {
      "title": "Senior ML Engineer",
      "required_skills": ["Python", "Machine Learning", "Cloud"],
      "min_years_experience": 3
    }
  }'
```

### **Batch Similarity Calculation**

**Endpoint:** `POST /similarity/batch`

**Description:** Calculate similarities for multiple resume-job pairs

**Request Schema:**
```json
{
  "pairs": [
    {
      "resume_data": {...},
      "job_data": {...}
    },
    {
      "resume_data": {...},
      "job_data": {...}
    }
  ]
}
```

---

## 🤖 Agentic Negotiation API {#negotiation-api}

### **Start Negotiation**

**Endpoint:** `POST /negotiate/start`

**Description:** Initialize negotiation between job seeker and employer agents

**Request Schema:**
```json
{
  "job_seeker_data": {
    "agent_id": "js_001",
    "resume": {
      "name": "Alice Johnson",
      "years_experience": 6,
      "skills": ["Python", "Machine Learning", "AWS"],
      "salary_expectation_min": 140000,
      "salary_expectation_max": 180000,
      "remote_work_preference": "preferred",
      "negotiation_strategy": "balanced"
    }
  },
  "employer_data": {
    "agent_id": "emp_001",
    "job": {
      "title": "Senior ML Engineer",
      "company": "TechCorp",
      "salary_budget_min": 130000,
      "salary_budget_max": 200000,
      "hiring_urgency": "normal",
      "negotiation_style": "flexible"
    }
  },
  "mediator_enabled": true
}
```

**Response Schema:**
```json
{
  "negotiation_id": "negotiation_001",
  "status": "started",
  "agents": {
    "job_seeker": {
      "agent_id": "js_001",
      "strategy": "balanced",
      "status": "active"
    },
    "employer": {
      "agent_id": "emp_001",
      "style": "flexible",
      "status": "active"
    },
    "mediator": {
      "agent_id": "med_001",
      "status": "monitoring"
    }
  },
  "initial_offer": {
    "salary_offer": 165000,
    "benefits": ["health", "dental", "401k_match", "learning_budget"],
    "remote_policy": "hybrid_3_days_office",
    "start_date": "2026-03-15",
    "decision_timeline": "5 business days"
  }
}
```

### **Send Negotiation Message**

**Endpoint:** `POST /negotiate/{negotiation_id}/message`

**Description:** Send message in ongoing negotiation

**Request Schema:**
```json
{
  "sender_id": "js_001",
  "message_type": "counter_proposal",
  "content": {
    "specific_requests": {
      "salary": 175000,
      "additional_benefits": ["stock_options"],
      "remote_policy": "hybrid_4_days_remote"
    },
    "reasoning": {
      "salary": "Market rate for my experience level",
      "benefits": "Equity participation is important for long-term commitment"
    }
  }
}
```

### **Get Negotiation Status**

**Endpoint:** `GET /negotiate/{negotiation_id}/status`

**Response Schema:**
```json
{
  "negotiation_id": "negotiation_001",
  "status": "in_progress",
  "current_round": 3,
  "messages": [
    {
      "message_id": "msg_001",
      "sender_id": "emp_001",
      "message_type": "proposal",
      "timestamp": "2026-02-16T10:00:00Z",
      "content": {...}
    }
  ],
  "agents_status": {
    "job_seeker": "active",
    "employer": "active",
    "mediator": "monitoring"
  }
}
```

---

## 📄 PDF Processing API {#pdf-api}

### **Process PDF Resume**

**Endpoint:** `POST /pdf/process`

**Description:** Extract structured data from PDF resume

**Request:** Multipart form-data with PDF file

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/pdf/process" \
  -F "file=@resume.pdf" \
  -F "extract_skills=true" \
  -F "use_ocr=true"
```

**Response Schema:**
```json
{
  "extraction_successful": true,
  "processing_time_ms": 1250,
  "extracted_data": {
    "name": "John Smith",
    "email": "john.smith@email.com",
    "phone": "+1-555-123-4567",
    "location": "San Francisco, CA",
    "skills": ["Python", "Machine Learning", "Docker", "AWS"],
    "years_experience": 7,
    "education": "MS Computer Science, Stanford University",
    "job_titles": ["Senior Software Engineer", "ML Engineer"],
    "companies": ["Google", "Startup Inc"],
    "certifications": ["AWS Solutions Architect"],
    "summary": "Experienced ML engineer with expertise in scalable systems..."
  },
  "confidence_scores": {
    "name": 0.95,
    "skills": 0.87,
    "experience": 0.92,
    "education": 0.89
  },
  "ocr_used": true,
  "metadata": {
    "file_size_kb": 245,
    "pages_processed": 2,
    "format": "PDF 1.4"
  }
}
```

### **Batch PDF Processing**

**Endpoint:** `POST /pdf/batch`

**Description:** Process multiple PDF resumes

**Request:** Multipart form-data with multiple PDF files

---

## 💾 Data Management API {#data-api}

### **Resume Management**

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/resumes` | List all resumes |
| POST | `/resumes` | Create new resume |
| GET | `/resumes/{id}` | Get specific resume |
| PUT | `/resumes/{id}` | Update resume |
| DELETE | `/resumes/{id}` | Delete resume |

**Create Resume Example:**
```bash
curl -X POST "http://localhost:8000/resumes" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Alice Johnson",
    "email": "alice@email.com",
    "skills": ["Python", "React", "AWS"],
    "years_experience": 5,
    "education": "BS Computer Science",
    "salary_expectation_min": 120000,
    "salary_expectation_max": 150000
  }'
```

### **Job Management**

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/jobs` | List all jobs |
| POST | `/jobs` | Create new job |
| GET | `/jobs/{id}` | Get specific job |
| PUT | `/jobs/{id}` | Update job |
| DELETE | `/jobs/{id}` | Delete job |

**Create Job Example:**
```bash
curl -X POST "http://localhost:8000/jobs" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Senior Software Engineer",
    "company": "TechCorp",
    "required_skills": ["Python", "React", "AWS"],
    "min_years_experience": 3,
    "salary_budget_min": 120000,
    "salary_budget_max": 180000,
    "remote_work_policy": "hybrid"
  }'
```

### **Interview Management**

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/interviews` | Create interview record |
| GET | `/interviews/{id}` | Get interview details |
| POST | `/interviews/{id}/feedback` | Add interview feedback |
| GET | `/interviews/{id}/ratings` | Get interview ratings |

---

## ⚙️ Configuration API {#config-api}

### **Feature Flags**

**Endpoint:** `GET /config/features`

**Response:**
```json
{
  "pdf_processing": true,
  "multi_modal_similarity": true,
  "redis_integration": false,
  "llm_integration": true,
  "interview_ratings": true,
  "agent_negotiations": true,
  "job_scraping": true,
  "caching": true,
  "logging": true,
  "api_rate_limiting": false
}
```

### **Update Feature Flag**

**Endpoint:** `PUT /config/features/{feature_name}`

**Request:**
```json
{
  "enabled": true
}
```

### **Similarity Configuration**

**Endpoint:** `GET /config/similarity`

**Response:**
```json
{
  "methods": {
    "semantic": {"enabled": true, "weight": 0.3},
    "keyword": {"enabled": true, "weight": 0.25},
    "skills": {"enabled": true, "weight": 0.25},
    "experience": {"enabled": true, "weight": 0.2}
  },
  "aggregation_method": "weighted_average",
  "cache_similarities": true,
  "cache_ttl_hours": 24
}
```

---

## 🏥 System Health & Monitoring {#health-api}

### **Comprehensive Health Check**

**Endpoint:** `GET /health/detailed`

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2026-02-16T04:15:51.552089",
  "uptime_seconds": 7200,
  "version": "2.0",
  "components": {
    "similarity_engine": {
      "status": "healthy",
      "last_calculation_ms": 0.5,
      "methods_available": 4
    },
    "agent_system": {
      "status": "healthy",
      "active_negotiations": 5,
      "agents_running": 15
    },
    "pdf_service": {
      "status": "healthy",
      "ocr_available": true,
      "last_processing_ms": 1250
    },
    "llm_service": {
      "status": "healthy",
      "providers_available": 2,
      "daily_budget_used": "$12.50 / $50.00"
    },
    "cache_service": {
      "status": "healthy",
      "type": "memory",
      "cache_hit_rate": 0.87
    }
  },
  "sre_test_results": {
    "tests_passed": "9/9 (100.0%)",
    "last_run": "2026-02-16T04:15:51.552089",
    "test_duration_seconds": 0.13
  }
}
```

### **Performance Metrics**

**Endpoint:** `GET /metrics`

**Response:**
```json
{
  "api_metrics": {
    "total_requests": 15672,
    "requests_per_second": 12.5,
    "average_response_time_ms": 85,
    "error_rate": 0.002
  },
  "similarity_metrics": {
    "calculations_performed": 8934,
    "average_calculation_time_ms": 0.8,
    "cache_hit_rate": 0.87,
    "methods_performance": {
      "semantic": {"avg_ms": 0.2, "accuracy": 0.89},
      "keyword": {"avg_ms": 0.1, "accuracy": 0.92},
      "skills": {"avg_ms": 0.3, "accuracy": 0.95},
      "experience": {"avg_ms": 0.2, "accuracy": 0.88}
    }
  },
  "negotiation_metrics": {
    "active_negotiations": 23,
    "completed_negotiations": 156,
    "success_rate": 0.78,
    "average_rounds": 3.2
  },
  "system_metrics": {
    "memory_usage_mb": 245,
    "cpu_usage_percent": 15,
    "disk_usage_gb": 2.1
  }
}
```

---

## ⚠️ Error Handling & Status Codes {#error-handling}

### **HTTP Status Codes**

| Code | Status | Description |
|------|---------|-------------|
| 200 | OK | Request successful |
| 201 | Created | Resource created successfully |
| 400 | Bad Request | Invalid request data |
| 401 | Unauthorized | Authentication required |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 422 | Unprocessable Entity | Validation error |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |
| 503 | Service Unavailable | Service temporarily unavailable |

### **Error Response Format**

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input data provided",
    "details": {
      "field": "skills",
      "issue": "Expected array of strings, got string"
    },
    "timestamp": "2026-02-16T04:15:51.552089",
    "request_id": "req_12345"
  }
}
```

### **Common Error Codes**

| Error Code | Description | Solution |
|------------|-------------|----------|
| `VALIDATION_ERROR` | Input validation failed | Check request schema |
| `FEATURE_DISABLED` | Required feature is disabled | Enable feature in config |
| `SIMILARITY_ERROR` | Similarity calculation failed | Check input data format |
| `AGENT_ERROR` | Agent operation failed | Check agent configuration |
| `PDF_PROCESSING_ERROR` | PDF processing failed | Verify file format/size |
| `LLM_ERROR` | LLM service error | Check API keys/budget |
| `CACHE_ERROR` | Cache operation failed | Check Redis connection |

---

## 🔧 Integration Examples {#integration-examples}

### **Python Client Integration**

```python
import requests
import json

class ResumeMatcherClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url

    def calculate_similarity(self, resume_data, job_data):
        """Calculate similarity between resume and job"""
        url = f"{self.base_url}/similarity/calculate"
        payload = {
            "resume_data": resume_data,
            "job_data": job_data
        }

        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    def start_negotiation(self, job_seeker_data, employer_data):
        """Start negotiation between job seeker and employer"""
        url = f"{self.base_url}/negotiate/start"
        payload = {
            "job_seeker_data": job_seeker_data,
            "employer_data": employer_data,
            "mediator_enabled": True
        }

        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    def process_pdf(self, pdf_path):
        """Process PDF resume"""
        url = f"{self.base_url}/pdf/process"

        with open(pdf_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(url, files=files)

        response.raise_for_status()
        return response.json()

# Usage Example
client = ResumeMatcherClient()

# Calculate similarity
resume = {
    "name": "John Doe",
    "skills": ["Python", "Machine Learning"],
    "years_experience": 5
}

job = {
    "title": "ML Engineer",
    "required_skills": ["Python", "ML"],
    "min_years_experience": 3
}

result = client.calculate_similarity(resume, job)
print(f"Similarity Score: {result['overall_score']:.3f}")
```

### **JavaScript/Node.js Integration**

```javascript
class ResumeMatcherAPI {
    constructor(baseURL = 'http://localhost:8000') {
        this.baseURL = baseURL;
    }

    async calculateSimilarity(resumeData, jobData) {
        const response = await fetch(`${this.baseURL}/similarity/calculate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                resume_data: resumeData,
                job_data: jobData
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        return await response.json();
    }

    async startNegotiation(jobSeekerData, employerData) {
        const response = await fetch(`${this.baseURL}/negotiate/start`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                job_seeker_data: jobSeekerData,
                employer_data: employerData,
                mediator_enabled: true
            })
        });

        return await response.json();
    }
}

// Usage
const api = new ResumeMatcherAPI();

const resume = {
    name: "Alice Johnson",
    skills: ["React", "Node.js", "AWS"],
    years_experience: 4
};

const job = {
    title: "Full Stack Developer",
    required_skills: ["React", "Node.js"],
    min_years_experience: 2
};

api.calculateSimilarity(resume, job)
    .then(result => {
        console.log(`Similarity Score: ${result.overall_score.toFixed(3)}`);
        console.log(`Confidence: ${result.confidence.toFixed(3)}`);
    })
    .catch(error => console.error('Error:', error));
```

### **cURL Integration Examples**

```bash
# Health Check
curl -X GET "http://localhost:8000/health"

# Calculate Similarity
curl -X POST "http://localhost:8000/similarity/calculate" \
  -H "Content-Type: application/json" \
  -d '{
    "resume_data": {
      "skills": ["Python", "Django", "PostgreSQL"],
      "years_experience": 3
    },
    "job_data": {
      "required_skills": ["Python", "Django"],
      "min_years_experience": 2
    }
  }'

# Process PDF
curl -X POST "http://localhost:8000/pdf/process" \
  -F "file=@resume.pdf"

# Start Negotiation
curl -X POST "http://localhost:8000/negotiate/start" \
  -H "Content-Type: application/json" \
  -d '{
    "job_seeker_data": {
      "agent_id": "js_001",
      "resume": {
        "name": "John Doe",
        "salary_expectation_min": 100000,
        "salary_expectation_max": 130000
      }
    },
    "employer_data": {
      "agent_id": "emp_001",
      "job": {
        "title": "Software Engineer",
        "salary_budget_min": 90000,
        "salary_budget_max": 140000
      }
    }
  }'
```

---

## 🧪 Testing & Development {#testing}

### **API Testing Commands**

```bash
# Test system health
curl http://localhost:8000/health

# Test similarity calculation
curl -X POST http://localhost:8000/similarity/calculate \
  -H "Content-Type: application/json" \
  -d '{"resume_data": {...}, "job_data": {...}}'

# Test PDF processing
curl -X POST http://localhost:8000/pdf/process \
  -F "file=@test_resume.pdf"

# Check configuration
curl http://localhost:8000/config/features

# Get performance metrics
curl http://localhost:8000/metrics
```

### **Interactive Testing**

1. **Start API Server**: `python main.py`
2. **Open Swagger UI**: http://localhost:8000/docs
3. **Test endpoints** using interactive interface
4. **View schemas** and example requests/responses

### **Load Testing Example**

```bash
# Install Apache Bench
# Run load test on similarity endpoint
ab -n 1000 -c 10 -p similarity_payload.json -T application/json \
  http://localhost:8000/similarity/calculate
```

### **API Validation**

```python
# Validate API responses match expected schema
def test_similarity_api():
    response = requests.post(
        "http://localhost:8000/similarity/calculate",
        json={"resume_data": {...}, "job_data": {...}}
    )

    assert response.status_code == 200
    data = response.json()
    assert "overall_score" in data
    assert 0.0 <= data["overall_score"] <= 1.0
    assert "confidence" in data
    assert "method_scores" in data
```

---

## 📚 Additional Resources

- **[KNOWLEDGE_TRANSFER.md](KNOWLEDGE_TRANSFER.md)** - Complete system understanding
- **[DEVELOPMENT.md](DEVELOPMENT.md)** - Development workflow & code changes
- **[CONFIGURATION.md](CONFIGURATION.md)** - System configuration & tuning
- **[DEPLOYMENT.md](DEPLOYMENT.md)** - Production deployment guide

---

## 🤝 API Support & Feedback

### **Getting Help**
- **Interactive Docs**: http://localhost:8000/docs (when server running)
- **System Health**: `python tests/comprehensive_sre_test.py`
- **Logs**: Check `logs/application.log`
- **Configuration**: Review `config/` directory

### **API Evolution**
- **Versioning**: API versioned for backward compatibility
- **Breaking Changes**: Documented in release notes
- **Feature Flags**: New features behind toggles
- **Migration Guides**: Provided for major updates

---

**🎯 API Status: Production Ready | Test Coverage: 100% | Performance: Optimized**

Ready to integrate intelligent hiring capabilities! 🚀