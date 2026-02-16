"""
Job URL Parsing and Web Scraping Service
Extracts job details from URLs using BeautifulSoup and Selenium
"""

import asyncio
import hashlib
import re
import time
from typing import Dict, Any, Optional, List, Union
from datetime import datetime, timedelta
from urllib.parse import urlparse, urljoin
import json

from src.core.enhanced_config import get_enhanced_config_manager, is_feature_enabled
from src.core.cache_service import get_cache_service
from src.utils.logger import get_logger

logger = get_logger(__name__, "job_scraper")

class JobScrapingError(Exception):
    """Custom exception for job scraping errors"""
    pass

class RateLimiter:
    """Rate limiter for web scraping"""

    def __init__(self, requests_per_minute: int = 10, delay_between_requests: int = 2):
        self.requests_per_minute = requests_per_minute
        self.delay_between_requests = delay_between_requests
        self.request_times = []
        self.last_request_time = 0

    async def wait_if_needed(self):
        """Wait if rate limit would be exceeded"""
        current_time = time.time()

        # Remove requests older than 1 minute
        minute_ago = current_time - 60
        self.request_times = [t for t in self.request_times if t > minute_ago]

        # Check if we're at the limit
        if len(self.request_times) >= self.requests_per_minute:
            wait_time = 60 - (current_time - self.request_times[0])
            if wait_time > 0:
                logger.info(f"Rate limit reached, waiting {wait_time:.1f}s")
                await asyncio.sleep(wait_time)

        # Ensure minimum delay between requests
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.delay_between_requests:
            wait_time = self.delay_between_requests - time_since_last
            await asyncio.sleep(wait_time)

        # Record this request
        self.request_times.append(time.time())
        self.last_request_time = time.time()

class JobURLParser:
    """Parse and extract job information from URLs"""

    def __init__(self):
        self.config = get_enhanced_config_manager().get_job_parsing_config()
        self.cache = get_cache_service()
        self.rate_limiter = RateLimiter(
            requests_per_minute=self.config.get('rate_limiting', {}).get('requests_per_minute', 10),
            delay_between_requests=self.config.get('rate_limiting', {}).get('delay_between_requests', 2)
        )

        # Initialize scraping libraries
        self._init_libraries()

    def _init_libraries(self):
        """Initialize web scraping libraries"""
        try:
            import requests
            import requests.adapters
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry

            self.requests = requests

            # Configure session with retries
            self.session = requests.Session()

            retry_strategy = Retry(
                total=self.config.get('rate_limiting', {}).get('max_retries', 3),
                backoff_factor=self.config.get('rate_limiting', {}).get('backoff_factor', 2),
                status_forcelist=[429, 500, 502, 503, 504]
            )

            adapter = HTTPAdapter(max_retries=retry_strategy)
            self.session.mount("http://", adapter)
            self.session.mount("https://", adapter)

            logger.info("HTTP session initialized with retry strategy")

        except ImportError:
            logger.error("requests library not installed: pip install requests")
            raise JobScrapingError("requests library not available")

        try:
            from bs4 import BeautifulSoup
            self.BeautifulSoup = BeautifulSoup
            logger.info("BeautifulSoup initialized successfully")
        except ImportError:
            logger.error("BeautifulSoup not installed: pip install beautifulsoup4")
            raise JobScrapingError("BeautifulSoup library not available")

        # Optional Selenium support
        self.selenium_available = False
        try:
            from selenium import webdriver
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.chrome.options import Options

            self.webdriver = webdriver
            self.By = By
            self.WebDriverWait = WebDriverWait
            self.EC = expected_conditions
            self.Options = Options

            self.selenium_available = True
            logger.info("Selenium support available")
        except ImportError:
            logger.warning("Selenium not available: pip install selenium")

    async def parse_job_url(self, url: str, use_selenium: bool = False) -> Dict[str, Any]:
        """Parse job information from a URL"""
        if not is_feature_enabled('job_url_parsing'):
            raise JobScrapingError("Job URL parsing feature is disabled")

        # Validate URL
        parsed_url = urlparse(url)
        if not parsed_url.scheme or not parsed_url.netloc:
            raise JobScrapingError("Invalid URL format")

        # Check if site is supported
        if not self._is_supported_site(parsed_url.netloc):
            raise JobScrapingError(f"Site {parsed_url.netloc} is not in supported sites list")

        # Generate cache key
        url_hash = hashlib.md5(url.encode()).hexdigest()
        cache_key = f"job_url_parsing:{url_hash}"

        # Check cache first
        cached_result = self.cache.get_json(cache_key)
        if cached_result:
            logger.info(f"Retrieved cached job parsing result for {url}")
            return cached_result

        start_time = datetime.now()

        try:
            # Apply rate limiting
            await self.rate_limiter.wait_if_needed()

            # Choose scraping method
            if use_selenium and self.selenium_available:
                job_data = await self._scrape_with_selenium(url)
            else:
                job_data = await self._scrape_with_requests(url)

            # Validate and enhance the extracted data
            enhanced_data = self._enhance_job_data(job_data, url)

            processing_time = (datetime.now() - start_time).total_seconds() * 1000

            result = {
                'success': True,
                'url': url,
                'extracted_data': enhanced_data,
                'processing_metadata': {
                    'processed_at': datetime.now().isoformat(),
                    'processing_time_ms': processing_time,
                    'scraping_method': 'selenium' if use_selenium else 'requests',
                    'site': parsed_url.netloc
                }
            }

            # Cache result
            cache_ttl = self.config.get('cache_ttl_hours', 12) * 3600
            self.cache.set_json(cache_key, result, cache_ttl)

            logger.info(f"Successfully parsed job from {parsed_url.netloc} in {processing_time:.1f}ms")
            return result

        except Exception as e:
            logger.error(f"Job URL parsing failed for {url}: {str(e)}")
            return {
                'success': False,
                'url': url,
                'error': str(e),
                'processing_metadata': {
                    'processed_at': datetime.now().isoformat(),
                    'processing_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
                    'site': parsed_url.netloc
                }
            }

    def _is_supported_site(self, netloc: str) -> bool:
        """Check if the site is in the supported sites list"""
        supported_sites = self.config.get('supported_sites', [])

        # Normalize netloc (remove www, etc.)
        netloc = netloc.lower().replace('www.', '')

        for supported_site in supported_sites:
            if supported_site in netloc or netloc.endswith(supported_site):
                return True

        return False

    async def _scrape_with_requests(self, url: str) -> Dict[str, Any]:
        """Scrape job data using requests and BeautifulSoup"""
        try:
            # Set user agent to avoid blocking
            headers = {
                'User-Agent': self.config.get('selenium_config', {}).get('user_agent',
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                )
            }

            # Make request
            response = self.session.get(url, headers=headers, timeout=30)
            response.raise_for_status()

            # Parse HTML
            soup = self.BeautifulSoup(response.content, 'html.parser')

            # Extract job data based on site
            parsed_url = urlparse(url)
            site = parsed_url.netloc.lower().replace('www.', '')

            if 'linkedin.com' in site:
                return self._parse_linkedin(soup, url)
            elif 'indeed.com' in site:
                return self._parse_indeed(soup, url)
            elif 'glassdoor.com' in site:
                return self._parse_glassdoor(soup, url)
            elif 'angellist.com' in site or 'angel.co' in site:
                return self._parse_angellist(soup, url)
            elif 'stackoverflow.com' in site:
                return self._parse_stackoverflow(soup, url)
            else:
                return self._parse_generic(soup, url)

        except Exception as e:
            logger.error(f"Requests scraping failed: {str(e)}")
            raise JobScrapingError(f"HTTP scraping failed: {str(e)}")

    async def _scrape_with_selenium(self, url: str) -> Dict[str, Any]:
        """Scrape job data using Selenium (for JavaScript-heavy sites)"""
        if not self.selenium_available:
            raise JobScrapingError("Selenium not available")

        driver = None
        try:
            # Configure Chrome options
            chrome_options = self.Options()
            selenium_config = self.config.get('selenium_config', {})

            if selenium_config.get('headless', True):
                chrome_options.add_argument('--headless')

            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument(f'--user-agent={selenium_config.get("user_agent", "")}')

            window_size = selenium_config.get('window_size', [1920, 1080])
            chrome_options.add_argument(f'--window-size={window_size[0]},{window_size[1]}')

            # Initialize driver
            driver = self.webdriver.Chrome(options=chrome_options)
            driver.set_page_load_timeout(selenium_config.get('timeout', 30))

            # Load page
            driver.get(url)

            # Wait for content to load
            wait = self.WebDriverWait(driver, 10)
            wait.until(self.EC.presence_of_element_located((self.By.TAG_NAME, "body")))

            # Get page source and parse
            soup = self.BeautifulSoup(driver.page_source, 'html.parser')

            # Extract job data based on site
            parsed_url = urlparse(url)
            site = parsed_url.netloc.lower().replace('www.', '')

            if 'linkedin.com' in site:
                return self._parse_linkedin(soup, url)
            elif 'indeed.com' in site:
                return self._parse_indeed(soup, url)
            elif 'glassdoor.com' in site:
                return self._parse_glassdoor(soup, url)
            elif 'angellist.com' in site or 'angel.co' in site:
                return self._parse_angellist(soup, url)
            elif 'stackoverflow.com' in site:
                return self._parse_stackoverflow(soup, url)
            else:
                return self._parse_generic(soup, url)

        except Exception as e:
            logger.error(f"Selenium scraping failed: {str(e)}")
            raise JobScrapingError(f"Selenium scraping failed: {str(e)}")
        finally:
            if driver:
                try:
                    driver.quit()
                except:
                    pass

    def _parse_linkedin(self, soup, url: str) -> Dict[str, Any]:
        """Parse LinkedIn job postings"""
        job_data = {}

        try:
            # Job title
            title_selectors = [
                'h1.top-card-layout__title',
                '.job-details-jobs-unified-top-card__job-title h1',
                'h1.jobs-unified-top-card__job-title'
            ]
            job_data['title'] = self._extract_text_by_selectors(soup, title_selectors)

            # Company name
            company_selectors = [
                '.job-details-jobs-unified-top-card__company-name a',
                '.jobs-unified-top-card__company-name a',
                'a.topcard__org-name-link'
            ]
            job_data['company'] = self._extract_text_by_selectors(soup, company_selectors)

            # Location
            location_selectors = [
                '.job-details-jobs-unified-top-card__bullet',
                '.jobs-unified-top-card__bullet',
                '.topcard__flavor--bullet'
            ]
            job_data['location'] = self._extract_text_by_selectors(soup, location_selectors)

            # Job description
            description_selectors = [
                '.jobs-box__html-content',
                '.jobs-description-content__text',
                '.job-view-layout .jobs-description'
            ]
            job_data['description'] = self._extract_text_by_selectors(soup, description_selectors)

            # Employment type
            job_data['employment_type'] = self._extract_employment_type(job_data.get('description', ''))

            # Experience level
            job_data['experience_level'] = self._extract_experience_level(job_data.get('description', ''))

        except Exception as e:
            logger.warning(f"LinkedIn parsing error: {str(e)}")

        return job_data

    def _parse_indeed(self, soup, url: str) -> Dict[str, Any]:
        """Parse Indeed job postings"""
        job_data = {}

        try:
            # Job title
            title_selectors = [
                'h1[data-jk]',
                '.jobsearch-JobInfoHeader-title span',
                'h3.jobsearch-JobInfoHeader-title span'
            ]
            job_data['title'] = self._extract_text_by_selectors(soup, title_selectors)

            # Company name
            company_selectors = [
                '.jobsearch-InlineCompanyRating > div > a',
                '.jobsearch-CompanyInfoContainer a',
                'div[data-testid="inlineHeader-companyName"] a'
            ]
            job_data['company'] = self._extract_text_by_selectors(soup, company_selectors)

            # Location
            location_selectors = [
                'div[data-testid="job-location"]',
                '.jobsearch-JobInfoHeader-subtitle > div',
                '.jobsearch-DesktopStickyContainer-subtitle div'
            ]
            job_data['location'] = self._extract_text_by_selectors(soup, location_selectors)

            # Salary
            salary_selectors = [
                '.jobsearch-JobMetadataHeader-item span',
                'div[data-testid="inlineHeader-salary"]',
                '.icl-u-xs-mr--xs .attribute_snippet'
            ]
            job_data['salary'] = self._extract_text_by_selectors(soup, salary_selectors)

            # Job description
            description_selectors = [
                '#jobDescriptionText',
                '.jobsearch-jobDescriptionText',
                'div[data-testid="jobsearch-JobComponent-description"]'
            ]
            job_data['description'] = self._extract_text_by_selectors(soup, description_selectors)

            # Extract additional details from description
            if job_data.get('description'):
                job_data['employment_type'] = self._extract_employment_type(job_data['description'])
                job_data['experience_level'] = self._extract_experience_level(job_data['description'])
                job_data['required_skills'] = self._extract_skills(job_data['description'])

        except Exception as e:
            logger.warning(f"Indeed parsing error: {str(e)}")

        return job_data

    def _parse_glassdoor(self, soup, url: str) -> Dict[str, Any]:
        """Parse Glassdoor job postings"""
        job_data = {}

        try:
            # Job title
            title_selectors = [
                'h2[data-test="job-title"]',
                '.e1tk4kwz1 h2',
                'h1.strong.jobTitle'
            ]
            job_data['title'] = self._extract_text_by_selectors(soup, title_selectors)

            # Company name
            company_selectors = [
                'div[data-test="employer-name"]',
                '.e1tk4kwz1 .employerName',
                '.employerName'
            ]
            job_data['company'] = self._extract_text_by_selectors(soup, company_selectors)

            # Location
            location_selectors = [
                'div[data-test="job-location"]',
                '.e1tk4kwz1 .location',
                '.location'
            ]
            job_data['location'] = self._extract_text_by_selectors(soup, location_selectors)

            # Salary
            salary_selectors = [
                'span[data-test="payLow"]',
                '.e1wijj242 .small',
                'div[data-test="detailSalary"]'
            ]
            job_data['salary'] = self._extract_text_by_selectors(soup, salary_selectors)

            # Job description
            description_selectors = [
                'div[data-test="jobDescriptionContainer"]',
                '#JobDescriptionContainer',
                '.jobDescriptionContent'
            ]
            job_data['description'] = self._extract_text_by_selectors(soup, description_selectors)

        except Exception as e:
            logger.warning(f"Glassdoor parsing error: {str(e)}")

        return job_data

    def _parse_angellist(self, soup, url: str) -> Dict[str, Any]:
        """Parse AngelList/Angel.co job postings"""
        job_data = {}

        try:
            # Job title
            title_selectors = [
                'h1.job-title',
                '.job-post-title h1',
                'h2.listing-title'
            ]
            job_data['title'] = self._extract_text_by_selectors(soup, title_selectors)

            # Company name
            company_selectors = [
                '.startup-link',
                '.company-name a',
                '.startup-name'
            ]
            job_data['company'] = self._extract_text_by_selectors(soup, company_selectors)

            # Location
            location_selectors = [
                '.location-text',
                '.job-location',
                '.startup-location'
            ]
            job_data['location'] = self._extract_text_by_selectors(soup, location_selectors)

            # Job description
            description_selectors = [
                '.job-description',
                '.listing-description',
                '.job-post-content'
            ]
            job_data['description'] = self._extract_text_by_selectors(soup, description_selectors)

        except Exception as e:
            logger.warning(f"AngelList parsing error: {str(e)}")

        return job_data

    def _parse_stackoverflow(self, soup, url: str) -> Dict[str, Any]:
        """Parse Stack Overflow Jobs postings"""
        job_data = {}

        try:
            # Job title
            title_selectors = [
                'h1[data-jobid]',
                '.job-title h1',
                'h1.fs-headline1'
            ]
            job_data['title'] = self._extract_text_by_selectors(soup, title_selectors)

            # Company name
            company_selectors = [
                '.job-company-name',
                '.employer-name',
                '.company-link'
            ]
            job_data['company'] = self._extract_text_by_selectors(soup, company_selectors)

            # Location
            location_selectors = [
                '.job-location',
                '.location-link',
                '.job-details .location'
            ]
            job_data['location'] = self._extract_text_by_selectors(soup, location_selectors)

            # Job description
            description_selectors = [
                '.job-description',
                '#overview-items',
                '.job-content'
            ]
            job_data['description'] = self._extract_text_by_selectors(soup, description_selectors)

        except Exception as e:
            logger.warning(f"Stack Overflow parsing error: {str(e)}")

        return job_data

    def _parse_generic(self, soup, url: str) -> Dict[str, Any]:
        """Generic parser for unsupported sites"""
        job_data = {}

        try:
            # Try common patterns for job title
            title_selectors = [
                'h1', 'h2', '.job-title', '.title', '#title',
                '[class*="title"]', '[class*="job"]', '[class*="position"]'
            ]
            job_data['title'] = self._extract_text_by_selectors(soup, title_selectors)

            # Try common patterns for company
            company_selectors = [
                '.company', '.employer', '[class*="company"]',
                '[class*="employer"]', '.organization', '[class*="org"]'
            ]
            job_data['company'] = self._extract_text_by_selectors(soup, company_selectors)

            # Try common patterns for location
            location_selectors = [
                '.location', '[class*="location"]', '.address',
                '[class*="address"]', '.city', '[class*="city"]'
            ]
            job_data['location'] = self._extract_text_by_selectors(soup, location_selectors)

            # Extract main content for description
            description_selectors = [
                '.description', '.content', '.job-description',
                '[class*="description"]', 'main', '.main-content'
            ]
            job_data['description'] = self._extract_text_by_selectors(soup, description_selectors)

            logger.warning(f"Used generic parser for {url} - results may be limited")

        except Exception as e:
            logger.warning(f"Generic parsing error: {str(e)}")

        return job_data

    def _extract_text_by_selectors(self, soup, selectors: List[str]) -> Optional[str]:
        """Try multiple selectors and return first match"""
        for selector in selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    text = element.get_text(strip=True)
                    if text and len(text) > 2:
                        return text
            except Exception:
                continue
        return None

    def _extract_employment_type(self, text: str) -> Optional[str]:
        """Extract employment type from job description"""
        text_lower = text.lower()

        if 'full-time' in text_lower or 'full time' in text_lower:
            return 'Full-time'
        elif 'part-time' in text_lower or 'part time' in text_lower:
            return 'Part-time'
        elif 'contract' in text_lower or 'contractor' in text_lower:
            return 'Contract'
        elif 'internship' in text_lower or 'intern' in text_lower:
            return 'Internship'
        elif 'freelance' in text_lower:
            return 'Freelance'
        else:
            return 'Full-time'  # Default assumption

    def _extract_experience_level(self, text: str) -> Optional[str]:
        """Extract experience level from job description"""
        text_lower = text.lower()

        # Look for specific experience mentions
        if any(word in text_lower for word in ['senior', 'sr.', 'lead', 'principal', 'staff']):
            return 'Senior'
        elif any(word in text_lower for word in ['junior', 'jr.', 'entry', 'new grad', 'graduate']):
            return 'Entry Level'
        elif 'mid' in text_lower or 'intermediate' in text_lower:
            return 'Mid Level'

        # Look for years of experience
        years_match = re.search(r'(\d+)[\+\-\s]*years?\s+(?:of\s+)?experience', text_lower)
        if years_match:
            years = int(years_match.group(1))
            if years >= 5:
                return 'Senior'
            elif years >= 2:
                return 'Mid Level'
            else:
                return 'Entry Level'

        return 'Mid Level'  # Default

    def _extract_skills(self, text: str) -> List[str]:
        """Extract technical skills from job description"""
        skills = []
        text_lower = text.lower()

        # Common technical skills to look for
        skill_keywords = [
            'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'php', 'ruby', 'go', 'rust',
            'react', 'angular', 'vue', 'nodejs', 'express', 'django', 'flask', 'spring',
            'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch',
            'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins', 'git',
            'machine learning', 'ai', 'tensorflow', 'pytorch', 'pandas', 'numpy'
        ]

        for skill in skill_keywords:
            if skill in text_lower:
                skills.append(skill.title())

        return list(set(skills))  # Remove duplicates

    def _enhance_job_data(self, job_data: Dict[str, Any], url: str) -> Dict[str, Any]:
        """Enhance and validate extracted job data"""
        enhanced = {
            'url': url,
            'title': job_data.get('title', ''),
            'company': job_data.get('company', ''),
            'location': job_data.get('location', ''),
            'employment_type': job_data.get('employment_type', 'Full-time'),
            'experience_level': job_data.get('experience_level', 'Mid Level'),
            'description': job_data.get('description', ''),
            'salary': job_data.get('salary'),
            'required_skills': job_data.get('required_skills', []),
            'extracted_at': datetime.now().isoformat(),
        }

        # Extract additional info from description if available
        if enhanced['description']:
            if not enhanced['required_skills']:
                enhanced['required_skills'] = self._extract_skills(enhanced['description'])

            # Extract years of experience
            years_match = re.search(r'(\d+)[\+\-\s]*years?\s+(?:of\s+)?experience', enhanced['description'].lower())
            if years_match:
                enhanced['min_years_experience'] = int(years_match.group(1))

            # Extract salary info if not already present
            if not enhanced['salary']:
                salary_match = re.search(r'\$([0-9,]+)(?:\s*-\s*\$?([0-9,]+))?', enhanced['description'])
                if salary_match:
                    enhanced['salary'] = salary_match.group(0)

        # Clean and validate fields
        for key, value in enhanced.items():
            if isinstance(value, str):
                enhanced[key] = value.strip()

        return enhanced

    def get_scraping_stats(self) -> Dict[str, Any]:
        """Get job scraping statistics and configuration"""
        return {
            'feature_enabled': is_feature_enabled('job_url_parsing'),
            'config': self.config,
            'selenium_available': self.selenium_available,
            'supported_sites': self.config.get('supported_sites', []),
            'rate_limiting': self.config.get('rate_limiting', {}),
        }

# Global job parser instance
_job_parser: Optional[JobURLParser] = None

def get_job_parser() -> JobURLParser:
    """Get global job parser instance"""
    global _job_parser
    if _job_parser is None:
        _job_parser = JobURLParser()
    return _job_parser

async def parse_job_from_url(url: str, use_selenium: bool = False) -> Dict[str, Any]:
    """Convenience function to parse job from URL"""
    if not is_feature_enabled('job_url_parsing'):
        return {
            'success': False,
            'error': 'Job URL parsing feature is disabled'
        }

    parser = get_job_parser()
    return await parser.parse_job_url(url, use_selenium)