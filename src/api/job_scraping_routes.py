"""
Job URL Parsing API endpoints for web scraping and job extraction
"""

from fastapi import APIRouter, HTTPException, Depends, Form, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, validator
from typing import Dict, Any, Optional, List
import asyncio
from datetime import datetime

from src.core.job_scraper import get_job_parser, parse_job_from_url, JobScrapingError
from src.core.enhanced_config import is_feature_enabled
from src.data.models import JobModel
from src.data.data_manager import DataManager
from src.utils.logger import get_logger

logger = get_logger(__name__, "job_scraping_api")

router = APIRouter(prefix="/api/v1/jobs", tags=["Job URL Parsing"])

class JobURLParseRequest(BaseModel):
    """Request model for parsing job URLs"""
    url: str = Field(..., description="URL of the job posting to parse")
    use_selenium: bool = Field(default=False, description="Whether to use Selenium for JavaScript-heavy sites")
    save_to_database: bool = Field(default=False, description="Whether to automatically save parsed job to database")
    custom_job_id: Optional[str] = Field(None, description="Custom job ID to use when saving")

    @validator('url')
    def validate_url(cls, v):
        if not v.startswith(('http://', 'https://')):
            raise ValueError('URL must start with http:// or https://')
        return v

class BatchURLParseRequest(BaseModel):
    """Request model for batch URL parsing"""
    urls: List[str] = Field(..., max_items=10, description="List of job URLs to parse (max 10)")
    use_selenium: bool = Field(default=False, description="Whether to use Selenium for all URLs")
    parallel_processing: bool = Field(default=True, description="Whether to process URLs in parallel")
    save_to_database: bool = Field(default=False, description="Whether to save all parsed jobs to database")

class JobParseResponse(BaseModel):
    """Response model for job URL parsing"""
    success: bool
    url: str
    job_id: Optional[str] = None
    extracted_data: Dict[str, Any]
    processing_metadata: Dict[str, Any]
    validation_warnings: List[str] = Field(default_factory=list)
    error: Optional[str] = None

class JobScrapingStats(BaseModel):
    """Statistics about job scraping capabilities"""
    feature_enabled: bool
    selenium_available: bool
    supported_sites: List[str]
    rate_limiting: Dict[str, Any]
    cache_enabled: bool

@router.get("/scraping/stats", response_model=JobScrapingStats)
async def get_scraping_stats():
    """Get job scraping capabilities and configuration"""
    try:
        parser = get_job_parser()
        stats = parser.get_scraping_stats()

        return JobScrapingStats(
            feature_enabled=stats['feature_enabled'],
            selenium_available=stats['selenium_available'],
            supported_sites=stats['supported_sites'],
            rate_limiting=stats['rate_limiting'],
            cache_enabled=stats['config'].get('cache_enabled', True)
        )
    except Exception as e:
        logger.error(f"Failed to get scraping stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get scraping statistics: {str(e)}")

@router.get("/scraping/interface", response_class=HTMLResponse)
async def get_scraping_interface():
    """
    Serve web interface for job URL parsing
    """
    return HTMLResponse(content=JOB_SCRAPING_HTML_TEMPLATE)

@router.post("/parse-url", response_model=JobParseResponse)
async def parse_job_url(request: JobURLParseRequest):
    """
    Parse job information from a URL

    - **url**: URL of the job posting to scrape
    - **use_selenium**: Whether to use Selenium for JavaScript rendering
    - **save_to_database**: Whether to automatically save to database
    - **custom_job_id**: Custom ID to use when saving (auto-generated if not provided)
    """
    if not is_feature_enabled('job_url_parsing'):
        raise HTTPException(
            status_code=503,
            detail="Job URL parsing feature is currently disabled"
        )

    try:
        # Parse the job URL
        result = await parse_job_from_url(request.url, request.use_selenium)

        if not result['success']:
            return JobParseResponse(
                success=False,
                url=request.url,
                extracted_data={},
                processing_metadata=result.get('processing_metadata', {}),
                error=result.get('error', 'Unknown parsing error')
            )

        extracted_data = result['extracted_data']
        validation_warnings = []

        # Validate extracted data
        if not extracted_data.get('title'):
            validation_warnings.append("Job title not found or extracted")
        if not extracted_data.get('company'):
            validation_warnings.append("Company name not found or extracted")
        if not extracted_data.get('description'):
            validation_warnings.append("Job description not found or extracted")
        if not extracted_data.get('required_skills'):
            validation_warnings.append("No technical skills were automatically detected")

        job_id = None

        # Save to database if requested
        if request.save_to_database:
            try:
                job_id = await _save_parsed_job(extracted_data, request.custom_job_id)
                logger.info(f"Saved parsed job to database: {job_id}")
            except Exception as e:
                logger.warning(f"Failed to save parsed job: {str(e)}")
                validation_warnings.append(f"Failed to save to database: {str(e)}")

        return JobParseResponse(
            success=True,
            url=request.url,
            job_id=job_id,
            extracted_data=extracted_data,
            processing_metadata=result['processing_metadata'],
            validation_warnings=validation_warnings
        )

    except JobScrapingError as e:
        logger.error(f"Job scraping error for {request.url}: {str(e)}")
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error parsing job URL: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Parsing failed: {str(e)}")

@router.post("/parse-urls/batch", response_model=List[JobParseResponse])
async def parse_job_urls_batch(request: BatchURLParseRequest):
    """
    Parse multiple job URLs in batch

    - **urls**: List of job URLs to parse (maximum 10)
    - **use_selenium**: Whether to use Selenium for all URLs
    - **parallel_processing**: Whether to process URLs in parallel
    - **save_to_database**: Whether to save all parsed jobs to database
    """
    if not is_feature_enabled('job_url_parsing'):
        raise HTTPException(
            status_code=503,
            detail="Job URL parsing feature is currently disabled"
        )

    if len(request.urls) > 10:
        raise HTTPException(
            status_code=400,
            detail="Maximum 10 URLs allowed in batch processing"
        )

    try:
        results = []

        if request.parallel_processing:
            # Parallel processing
            tasks = []
            for url in request.urls:
                parse_request = JobURLParseRequest(
                    url=url,
                    use_selenium=request.use_selenium,
                    save_to_database=request.save_to_database
                )
                tasks.append(parse_job_url(parse_request))

            # Execute all tasks
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)

            for i, result in enumerate(batch_results):
                if isinstance(result, Exception):
                    logger.error(f"Batch processing failed for URL {request.urls[i]}: {str(result)}")
                    results.append(JobParseResponse(
                        success=False,
                        url=request.urls[i],
                        extracted_data={},
                        processing_metadata={},
                        error=str(result)
                    ))
                else:
                    results.append(result)

        else:
            # Sequential processing
            for url in request.urls:
                try:
                    parse_request = JobURLParseRequest(
                        url=url,
                        use_selenium=request.use_selenium,
                        save_to_database=request.save_to_database
                    )
                    result = await parse_job_url(parse_request)
                    results.append(result)
                except Exception as e:
                    logger.error(f"Sequential processing failed for URL {url}: {str(e)}")
                    results.append(JobParseResponse(
                        success=False,
                        url=url,
                        extracted_data={},
                        processing_metadata={},
                        error=str(e)
                    ))

        return results

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Batch URL parsing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Batch processing failed: {str(e)}")

@router.put("/{job_id}/update-from-url")
async def update_job_from_url(
    job_id: str,
    url: str = Form(..., description="URL to scrape updated job information from"),
    use_selenium: bool = Form(False, description="Whether to use Selenium")
):
    """
    Update an existing job with fresh data scraped from URL

    - **job_id**: ID of the existing job to update
    - **url**: URL to scrape fresh job information from
    - **use_selenium**: Whether to use Selenium for scraping
    """
    if not is_feature_enabled('job_url_parsing'):
        raise HTTPException(
            status_code=503,
            detail="Job URL parsing feature is currently disabled"
        )

    try:
        data_manager = DataManager()

        # Check if job exists
        existing_job = data_manager.get_job(job_id)
        if not existing_job:
            raise HTTPException(status_code=404, detail="Job not found")

        # Parse fresh data from URL
        result = await parse_job_from_url(url, use_selenium)

        if not result['success']:
            raise HTTPException(
                status_code=422,
                detail=f"Failed to parse job from URL: {result.get('error', 'Unknown error')}"
            )

        # Update job with fresh data
        extracted_data = result['extracted_data']

        # Prepare update data (merge with existing data)
        existing_data = existing_job.dict() if hasattr(existing_job, 'dict') else existing_job.__dict__
        updated_data = {**existing_data}

        # Update fields with fresh data
        field_mapping = {
            'title': 'title',
            'company': 'company',
            'location': 'location',
            'employment_type': 'employment_type',
            'experience_level': 'experience_level',
            'description': 'description',
            'required_skills': 'required_skills'
        }

        for api_field, job_field in field_mapping.items():
            if extracted_data.get(api_field):
                updated_data[job_field] = extracted_data[api_field]

        # Add metadata about the update
        updated_data['last_scraped_at'] = datetime.now().isoformat()
        updated_data['scraped_from_url'] = url

        # Create updated job model
        updated_job = JobModel(**updated_data)

        # Save updated job
        success = data_manager.update_job(updated_job)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update job in database")

        return {
            'success': True,
            'job_id': job_id,
            'updated_fields': [field for field in field_mapping.keys() if extracted_data.get(field)],
            'last_scraped_at': updated_data['last_scraped_at'],
            'scraped_from_url': url,
            'processing_metadata': result['processing_metadata']
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update job from URL: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Update failed: {str(e)}")

@router.get("/validate-url")
async def validate_job_url(url: str = Query(..., description="URL to validate")):
    """
    Validate if a URL is from a supported job site

    - **url**: URL to validate
    """
    try:
        parser = get_job_parser()
        stats = parser.get_scraping_stats()

        from urllib.parse import urlparse

        parsed_url = urlparse(url)
        if not parsed_url.scheme or not parsed_url.netloc:
            return {
                'valid': False,
                'reason': 'Invalid URL format',
                'supported': False
            }

        # Check if site is supported
        netloc = parsed_url.netloc.lower().replace('www.', '')
        supported_sites = stats['supported_sites']

        is_supported = any(site in netloc or netloc.endswith(site) for site in supported_sites)

        return {
            'valid': True,
            'url': url,
            'site': netloc,
            'supported': is_supported,
            'supported_sites': supported_sites,
            'feature_enabled': stats['feature_enabled'],
            'recommendation': 'Use Selenium' if 'linkedin' in netloc else 'Use standard scraping'
        }

    except Exception as e:
        logger.error(f"URL validation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")

async def _save_parsed_job(extracted_data: Dict[str, Any], custom_job_id: Optional[str] = None) -> str:
    """Save parsed job data to the database"""
    try:
        import uuid

        # Generate job ID
        job_id = custom_job_id or f"scraped_{uuid.uuid4().hex[:12]}"

        # Map extracted data to job model fields
        job_data = {
            'job_id': job_id,
            'title': extracted_data.get('title', 'Unknown Position'),
            'company': extracted_data.get('company', 'Unknown Company'),
            'location': extracted_data.get('location', 'Unknown Location'),
            'employment_type': extracted_data.get('employment_type', 'Full-time'),
            'experience_level': extracted_data.get('experience_level', 'Mid Level'),
            'description': extracted_data.get('description', ''),
            'required_skills': extracted_data.get('required_skills', []),
            'scraped_from_url': extracted_data.get('url'),
            'last_scraped_at': extracted_data.get('extracted_at')
        }

        # Add optional fields if available
        if extracted_data.get('min_years_experience'):
            job_data['min_years_experience'] = extracted_data['min_years_experience']

        if extracted_data.get('salary'):
            # Simple salary parsing
            salary_text = extracted_data['salary']
            import re
            salary_numbers = re.findall(r'(\d+,?\d*)', salary_text.replace(',', ''))
            if salary_numbers:
                try:
                    job_data['salary_min'] = int(salary_numbers[0].replace(',', ''))
                    if len(salary_numbers) > 1:
                        job_data['salary_max'] = int(salary_numbers[1].replace(',', ''))
                except ValueError:
                    pass

        # Create and save job model
        job_model = JobModel(**job_data)
        data_manager = DataManager()

        success = data_manager.create_job(job_model)
        if not success:
            raise Exception("Failed to save job to database")

        logger.info(f"Saved scraped job to database: {job_id}")
        return job_id

    except Exception as e:
        logger.error(f"Failed to save scraped job: {str(e)}")
        raise

# HTML template for job scraping interface
JOB_SCRAPING_HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Job URL Parser</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 900px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 15px 35px rgba(0, 0, 0, 0.1);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }

        .header h1 { font-size: 2rem; margin-bottom: 10px; }
        .header p { opacity: 0.9; font-size: 1.1rem; }

        .form-section { padding: 40px; }

        .url-input-group {
            margin-bottom: 30px;
        }

        .url-input {
            width: 100%;
            padding: 15px;
            border: 2px solid #e5e7eb;
            border-radius: 8px;
            font-size: 16px;
            margin-bottom: 15px;
        }

        .url-input:focus {
            border-color: #4f46e5;
            outline: none;
        }

        .options-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }

        .checkbox-group {
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .checkbox-group input[type="checkbox"] {
            width: 18px;
            height: 18px;
        }

        .parse-btn {
            background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
            color: white;
            padding: 15px 30px;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            cursor: pointer;
            width: 100%;
            margin-bottom: 20px;
        }

        .parse-btn:hover { transform: translateY(-2px); }
        .parse-btn:disabled { opacity: 0.6; cursor: not-allowed; }

        .results-section { display: none; padding: 0 40px 40px; }
        .error-message { background: #fee2e2; color: #991b1b; padding: 15px; border-radius: 8px; margin: 20px 0; }
        .success-message { background: #d1fae5; color: #065f46; padding: 15px; border-radius: 8px; margin: 20px 0; }

        .job-preview {
            background: #f9fafb;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
        }

        .job-title { font-size: 1.5rem; font-weight: bold; color: #374151; margin-bottom: 10px; }
        .job-company { font-size: 1.1rem; color: #6b7280; margin-bottom: 8px; }
        .job-location { color: #9ca3af; margin-bottom: 15px; }
        .job-skills { margin-top: 15px; }

        .skill-tag {
            display: inline-block;
            background: #dbeafe;
            color: #1e40af;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 12px;
            margin: 2px;
        }

        .description-preview {
            background: white;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 15px;
            max-height: 200px;
            overflow-y: auto;
            font-size: 14px;
            line-height: 1.5;
        }

        .metadata { font-size: 12px; color: #6b7280; margin-top: 15px; }

        @media (max-width: 768px) {
            .options-grid { grid-template-columns: 1fr; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔗 Job URL Parser</h1>
            <p>Extract job information from job posting URLs</p>
        </div>

        <div class="form-section">
            <div class="url-input-group">
                <input type="url" class="url-input" id="jobUrl" placeholder="Enter job posting URL (e.g., https://linkedin.com/jobs/view/123456789)" required>
            </div>

            <div class="options-grid">
                <div class="checkbox-group">
                    <input type="checkbox" id="useSelenium">
                    <label for="useSelenium">Use Selenium (for JS-heavy sites)</label>
                </div>
                <div class="checkbox-group">
                    <input type="checkbox" id="saveToDb">
                    <label for="saveToDb">Save to database</label>
                </div>
            </div>

            <button class="parse-btn" id="parseBtn" onclick="parseJobUrl()">🔍 Parse Job URL</button>

            <div id="errorMessage"></div>
            <div id="successMessage"></div>
        </div>

        <div class="results-section" id="resultsSection">
            <h2>📄 Extracted Job Information</h2>
            <div id="jobPreview"></div>
        </div>
    </div>

    <script>
        async function parseJobUrl() {
            const url = document.getElementById('jobUrl').value.trim();
            const useSelenium = document.getElementById('useSelenium').checked;
            const saveToDb = document.getElementById('saveToDb').checked;
            const parseBtn = document.getElementById('parseBtn');

            if (!url) {
                showError('Please enter a job URL');
                return;
            }

            // Basic URL validation
            try {
                new URL(url);
            } catch (e) {
                showError('Please enter a valid URL');
                return;
            }

            parseBtn.disabled = true;
            parseBtn.textContent = '🔄 Parsing...';
            clearMessages();

            try {
                const response = await fetch('/api/v1/jobs/parse-url', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        url: url,
                        use_selenium: useSelenium,
                        save_to_database: saveToDb
                    })
                });

                const result = await response.json();

                if (!response.ok) {
                    throw new Error(result.detail || 'Parsing failed');
                }

                if (result.success) {
                    displayJobResults(result);
                    let message = 'Job information extracted successfully!';
                    if (result.job_id) {
                        message += ` Saved with ID: ${result.job_id}`;
                    }
                    showSuccess(message);
                } else {
                    throw new Error(result.error || 'Parsing failed');
                }

            } catch (error) {
                showError(`Error: ${error.message}`);
            } finally {
                parseBtn.disabled = false;
                parseBtn.textContent = '🔍 Parse Job URL';
            }
        }

        function displayJobResults(result) {
            const data = result.extracted_data;
            const preview = document.getElementById('jobPreview');

            const skills = data.required_skills || [];
            const skillTags = skills.map(skill => `<span class="skill-tag">${skill}</span>`).join('');

            preview.innerHTML = `
                <div class="job-preview">
                    <div class="job-title">${data.title || 'No title found'}</div>
                    <div class="job-company">🏢 ${data.company || 'Company not specified'}</div>
                    <div class="job-location">📍 ${data.location || 'Location not specified'} | ${data.employment_type || 'Full-time'}</div>

                    ${skills.length > 0 ? `
                        <div class="job-skills">
                            <strong>Required Skills:</strong><br>
                            ${skillTags}
                        </div>
                    ` : ''}

                    ${data.description ? `
                        <div style="margin-top: 15px;">
                            <strong>Job Description:</strong>
                            <div class="description-preview">${data.description.substring(0, 500)}${data.description.length > 500 ? '...' : ''}</div>
                        </div>
                    ` : ''}

                    <div class="metadata">
                        Scraped from: ${data.url || result.url}<br>
                        Processing time: ${result.processing_metadata.processing_time_ms?.toFixed(1) || 'N/A'}ms<br>
                        Method: ${result.processing_metadata.scraping_method || 'Unknown'}
                        ${result.validation_warnings?.length > 0 ? '<br>⚠️ ' + result.validation_warnings.join(', ') : ''}
                    </div>
                </div>
            `;

            document.getElementById('resultsSection').style.display = 'block';
        }

        function showError(message) {
            document.getElementById('errorMessage').innerHTML = `<div class="error-message">${message}</div>`;
            document.getElementById('successMessage').innerHTML = '';
        }

        function showSuccess(message) {
            document.getElementById('successMessage').innerHTML = `<div class="success-message">${message}</div>`;
            document.getElementById('errorMessage').innerHTML = '';
        }

        function clearMessages() {
            document.getElementById('errorMessage').innerHTML = '';
            document.getElementById('successMessage').innerHTML = '';
        }

        // Allow Enter key to trigger parsing
        document.getElementById('jobUrl').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                parseJobUrl();
            }
        });
    </script>
</body>
</html>
'''