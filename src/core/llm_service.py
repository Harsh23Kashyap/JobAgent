"""
LLM Integration Service for Resume Matcher

This module provides integration with Large Language Models (OpenAI GPT, Google Gemini)
for enhanced justifications, suggestions, and intelligent content generation.

Features:
- Multi-provider support (OpenAI GPT-4, Google Gemini Pro)
- Cost controls with daily/hourly limits
- Response caching for efficiency
- Fallback provider support
- Rate limiting and retry logic
"""

import asyncio
import hashlib
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
import os

from src.core.enhanced_config import get_enhanced_config_manager, is_feature_enabled
from src.core.cache_service import get_cache_service
from src.utils.logger import get_logger

logger = get_logger(__name__, "llm")

class LLMProvider(str, Enum):
    OPENAI = "openai"
    GEMINI = "gemini"

class LLMUseCase(str, Enum):
    MATCH_JUSTIFICATION = "match_justification"
    RESUME_IMPROVEMENT = "resume_improvement"
    SKILLS_GAP_ANALYSIS = "skills_gap_analysis"
    CAREER_SUGGESTIONS = "career_suggestions"
    JOB_DESCRIPTION_ENHANCEMENT = "job_description_enhancement"

@dataclass
class LLMResponse:
    """LLM Response with metadata"""
    content: str
    provider: LLMProvider
    model: str
    tokens_used: int
    cost_estimate: float
    processing_time_ms: float
    cached: bool = False
    cache_key: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class LLMUsage:
    """Track LLM usage for cost controls"""
    tokens_today: int = 0
    requests_today: int = 0
    requests_this_hour: int = 0
    total_cost_today: float = 0.0
    last_reset_date: str = field(default_factory=lambda: datetime.now().date().isoformat())
    hourly_requests: Dict[int, int] = field(default_factory=dict)

class LLMCostController:
    """Manage LLM usage and enforce cost limits"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.cache = get_cache_service()
        self.usage = self._load_usage()

    def _load_usage(self) -> LLMUsage:
        """Load usage data from cache"""
        try:
            cached_usage = self.cache.get_json("llm_usage_tracker")
            if cached_usage:
                usage = LLMUsage(**cached_usage)
                # Reset daily counters if new day
                today = datetime.now().date().isoformat()
                if usage.last_reset_date != today:
                    usage.tokens_today = 0
                    usage.requests_today = 0
                    usage.total_cost_today = 0.0
                    usage.last_reset_date = today
                    usage.hourly_requests = {}
                return usage
        except Exception as e:
            logger.warning(f"Failed to load LLM usage data: {str(e)}")

        return LLMUsage()

    def _save_usage(self):
        """Save usage data to cache"""
        try:
            usage_dict = {
                'tokens_today': self.usage.tokens_today,
                'requests_today': self.usage.requests_today,
                'requests_this_hour': self.usage.requests_this_hour,
                'total_cost_today': self.usage.total_cost_today,
                'last_reset_date': self.usage.last_reset_date,
                'hourly_requests': self.usage.hourly_requests
            }
            self.cache.set_json("llm_usage_tracker", usage_dict, ttl=86400)  # 24 hours
        except Exception as e:
            logger.error(f"Failed to save LLM usage data: {str(e)}")

    def can_make_request(self, estimated_tokens: int) -> Tuple[bool, str]:
        """Check if request is within cost limits"""
        cost_controls = self.config.get('cost_controls', {})

        # Check daily token limit
        max_tokens_per_day = cost_controls.get('max_tokens_per_day', 10000)
        if self.usage.tokens_today + estimated_tokens > max_tokens_per_day:
            return False, f"Daily token limit ({max_tokens_per_day}) would be exceeded"

        # Check request token limit
        max_tokens_per_request = cost_controls.get('max_tokens_per_request', 1000)
        if estimated_tokens > max_tokens_per_request:
            return False, f"Request exceeds per-request token limit ({max_tokens_per_request})"

        # Check hourly request limit
        current_hour = datetime.now().hour
        hour_requests = self.usage.hourly_requests.get(current_hour, 0)
        max_requests_per_hour = cost_controls.get('max_requests_per_hour', 100)

        if hour_requests >= max_requests_per_hour:
            return False, f"Hourly request limit ({max_requests_per_hour}) exceeded"

        return True, "OK"

    def record_usage(self, tokens_used: int, cost: float):
        """Record LLM usage"""
        self.usage.tokens_today += tokens_used
        self.usage.requests_today += 1
        self.usage.total_cost_today += cost

        current_hour = datetime.now().hour
        self.usage.hourly_requests[current_hour] = self.usage.hourly_requests.get(current_hour, 0) + 1

        self._save_usage()

        logger.info(f"LLM usage recorded: {tokens_used} tokens, ${cost:.4f} cost")

class LLMService:
    """Main LLM service with multi-provider support and cost controls"""

    def __init__(self):
        self.config = get_enhanced_config_manager().get_llm_config()
        self.cache = get_cache_service()
        self.cost_controller = LLMCostController(self.config)

        # Initialize providers
        self._init_providers()

    def _init_providers(self):
        """Initialize LLM provider clients"""
        self.providers = {}

        try:
            # Initialize OpenAI
            openai_key = os.getenv('OPENAI_API_KEY')
            if openai_key:
                import openai
                self.providers[LLMProvider.OPENAI] = openai
                logger.info("OpenAI provider initialized")
            else:
                logger.warning("OpenAI API key not found in environment")
        except ImportError:
            logger.warning("OpenAI library not available (pip install openai)")

        try:
            # Initialize Google Gemini
            gemini_key = os.getenv('GEMINI_API_KEY')
            if gemini_key:
                import google.generativeai as genai
                genai.configure(api_key=gemini_key)
                self.providers[LLMProvider.GEMINI] = genai
                logger.info("Google Gemini provider initialized")
            else:
                logger.warning("Gemini API key not found in environment")
        except ImportError:
            logger.warning("Google Generative AI library not available (pip install google-generativeai)")

    async def generate_response(
        self,
        prompt: str,
        use_case: LLMUseCase,
        context: Optional[Dict[str, Any]] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> Optional[LLMResponse]:
        """Generate LLM response with cost controls and caching"""

        if not is_feature_enabled('llm_integration'):
            logger.warning("LLM integration is disabled")
            return None

        # Check if use case is enabled
        use_cases = self.config.get('use_cases', {})
        if not use_cases.get(use_case.value, True):
            logger.info(f"LLM use case {use_case.value} is disabled")
            return None

        # Generate cache key
        cache_key = self._generate_cache_key(prompt, use_case, context, max_tokens, temperature)

        # Check cache first
        if self.config.get('caching', {}).get('enabled', True):
            cached_response = self._get_cached_response(cache_key)
            if cached_response:
                logger.info(f"LLM response served from cache: {cache_key}")
                return cached_response

        # Estimate token usage
        estimated_tokens = max_tokens or self.config.get('providers', {}).get('openai', {}).get('max_tokens', 500)

        # Check cost limits
        can_proceed, reason = self.cost_controller.can_make_request(estimated_tokens)
        if not can_proceed:
            logger.warning(f"LLM request blocked by cost controls: {reason}")
            return None

        # Try primary provider first, then fallback
        primary_provider = LLMProvider(self.config.get('primary_provider', 'openai'))
        fallback_provider = LLMProvider(self.config.get('fallback_provider', 'gemini'))

        for provider in [primary_provider, fallback_provider]:
            if provider not in self.providers:
                continue

            try:
                response = await self._call_provider(
                    provider, prompt, use_case, context, max_tokens, temperature
                )

                if response:
                    # Record usage
                    cost = self._estimate_cost(provider, response.tokens_used)
                    self.cost_controller.record_usage(response.tokens_used, cost)
                    response.cost_estimate = cost

                    # Cache response
                    if self.config.get('caching', {}).get('enabled', True):
                        self._cache_response(cache_key, response)

                    return response

            except Exception as e:
                logger.error(f"LLM provider {provider} failed: {str(e)}")
                continue

        logger.error("All LLM providers failed")
        return None

    async def _call_provider(
        self,
        provider: LLMProvider,
        prompt: str,
        use_case: LLMUseCase,
        context: Optional[Dict[str, Any]],
        max_tokens: Optional[int],
        temperature: Optional[float]
    ) -> Optional[LLMResponse]:
        """Call specific LLM provider"""

        start_time = time.time()

        if provider == LLMProvider.OPENAI:
            return await self._call_openai(prompt, use_case, context, max_tokens, temperature, start_time)
        elif provider == LLMProvider.GEMINI:
            return await self._call_gemini(prompt, use_case, context, max_tokens, temperature, start_time)

        return None

    async def _call_openai(
        self,
        prompt: str,
        use_case: LLMUseCase,
        context: Optional[Dict[str, Any]],
        max_tokens: Optional[int],
        temperature: Optional[float],
        start_time: float
    ) -> Optional[LLMResponse]:
        """Call OpenAI GPT API"""

        try:
            openai = self.providers[LLMProvider.OPENAI]

            # Get provider config
            openai_config = self.config.get('providers', {}).get('openai', {})

            # Prepare enhanced prompt
            enhanced_prompt = self._enhance_prompt_for_use_case(prompt, use_case, context)

            # Make API call
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: openai.ChatCompletion.create(
                    model=openai_config.get('model', 'gpt-3.5-turbo'),
                    messages=[{"role": "user", "content": enhanced_prompt}],
                    max_tokens=max_tokens or openai_config.get('max_tokens', 500),
                    temperature=temperature or openai_config.get('temperature', 0.3),
                    timeout=openai_config.get('timeout', 30)
                )
            )

            processing_time = (time.time() - start_time) * 1000

            return LLMResponse(
                content=response.choices[0].message.content.strip(),
                provider=LLMProvider.OPENAI,
                model=openai_config.get('model', 'gpt-3.5-turbo'),
                tokens_used=response.usage.total_tokens,
                cost_estimate=0.0,  # Will be calculated later
                processing_time_ms=processing_time
            )

        except Exception as e:
            logger.error(f"OpenAI API call failed: {str(e)}")
            return None

    async def _call_gemini(
        self,
        prompt: str,
        use_case: LLMUseCase,
        context: Optional[Dict[str, Any]],
        max_tokens: Optional[int],
        temperature: Optional[float],
        start_time: float
    ) -> Optional[LLMResponse]:
        """Call Google Gemini API"""

        try:
            genai = self.providers[LLMProvider.GEMINI]

            # Get provider config
            gemini_config = self.config.get('providers', {}).get('gemini', {})

            # Prepare enhanced prompt
            enhanced_prompt = self._enhance_prompt_for_use_case(prompt, use_case, context)

            # Configure model
            model = genai.GenerativeModel(gemini_config.get('model', 'gemini-pro'))

            generation_config = genai.types.GenerationConfig(
                max_output_tokens=max_tokens or gemini_config.get('max_tokens', 500),
                temperature=temperature or gemini_config.get('temperature', 0.3)
            )

            # Make API call
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: model.generate_content(enhanced_prompt, generation_config=generation_config)
            )

            processing_time = (time.time() - start_time) * 1000

            # Estimate token usage (Gemini doesn't always provide exact counts)
            estimated_tokens = len(enhanced_prompt.split()) + len(response.text.split())

            return LLMResponse(
                content=response.text.strip(),
                provider=LLMProvider.GEMINI,
                model=gemini_config.get('model', 'gemini-pro'),
                tokens_used=estimated_tokens,
                cost_estimate=0.0,  # Will be calculated later
                processing_time_ms=processing_time
            )

        except Exception as e:
            logger.error(f"Gemini API call failed: {str(e)}")
            return None

    def _enhance_prompt_for_use_case(
        self,
        base_prompt: str,
        use_case: LLMUseCase,
        context: Optional[Dict[str, Any]]
    ) -> str:
        """Enhance prompt based on use case and context"""

        use_case_instructions = {
            LLMUseCase.MATCH_JUSTIFICATION: {
                'role': 'You are an expert HR analyst and career advisor.',
                'instruction': 'Provide a detailed, professional explanation of why this resume matches the job requirements. Focus on specific skills, experience, and qualifications that align.',
                'format': 'Structure your response with: 1) Key Strengths, 2) Relevant Experience, 3) Skills Match, 4) Overall Assessment.'
            },
            LLMUseCase.RESUME_IMPROVEMENT: {
                'role': 'You are a professional resume writer and career coach.',
                'instruction': 'Analyze this resume and provide specific, actionable improvement suggestions. Focus on content, formatting, and missing elements.',
                'format': 'Provide: 1) Strengths to highlight, 2) Areas needing improvement, 3) Specific recommendations, 4) Missing elements to add.'
            },
            LLMUseCase.SKILLS_GAP_ANALYSIS: {
                'role': 'You are a skills development specialist and career strategist.',
                'instruction': 'Compare the candidate\'s current skills with job requirements and identify gaps. Suggest learning paths and skill development strategies.',
                'format': 'Structure as: 1) Current Skills Assessment, 2) Identified Gaps, 3) Priority Skills to Develop, 4) Learning Recommendations.'
            },
            LLMUseCase.CAREER_SUGGESTIONS: {
                'role': 'You are a career counselor with deep industry knowledge.',
                'instruction': 'Based on the candidate\'s background, suggest relevant career opportunities and growth paths. Consider industry trends and skill transferability.',
                'format': 'Provide: 1) Immediate Opportunities, 2) Career Growth Paths, 3) Skill Development Areas, 4) Industry Recommendations.'
            },
            LLMUseCase.JOB_DESCRIPTION_ENHANCEMENT: {
                'role': 'You are an expert HR professional and talent acquisition specialist.',
                'instruction': 'Improve this job description to be more attractive, clear, and inclusive while maintaining accuracy.',
                'format': 'Enhance: 1) Role Clarity, 2) Requirements Organization, 3) Company/Role Benefits, 4) Inclusive Language.'
            }
        }

        use_case_config = use_case_instructions.get(use_case, use_case_instructions[LLMUseCase.MATCH_JUSTIFICATION])

        enhanced_prompt = f"""
{use_case_config['role']}

{use_case_config['instruction']}

{use_case_config['format']}

Context Information:
{json.dumps(context, indent=2) if context else 'No additional context provided.'}

Request:
{base_prompt}

Please provide a professional, detailed, and actionable response.
"""

        return enhanced_prompt.strip()

    def _generate_cache_key(
        self,
        prompt: str,
        use_case: LLMUseCase,
        context: Optional[Dict[str, Any]],
        max_tokens: Optional[int],
        temperature: Optional[float]
    ) -> str:
        """Generate cache key for LLM response"""

        cache_data = {
            'prompt': prompt,
            'use_case': use_case.value,
            'context': context or {},
            'max_tokens': max_tokens,
            'temperature': temperature,
            'provider_config': self.config.get('providers', {})
        }

        cache_string = json.dumps(cache_data, sort_keys=True)
        return f"llm_response:{hashlib.md5(cache_string.encode()).hexdigest()}"

    def _get_cached_response(self, cache_key: str) -> Optional[LLMResponse]:
        """Get cached LLM response"""
        try:
            cached_data = self.cache.get_json(cache_key)
            if cached_data:
                response = LLMResponse(**cached_data)
                response.cached = True
                response.cache_key = cache_key
                return response
        except Exception as e:
            logger.warning(f"Failed to retrieve cached LLM response: {str(e)}")

        return None

    def _cache_response(self, cache_key: str, response: LLMResponse):
        """Cache LLM response"""
        try:
            ttl_hours = self.config.get('caching', {}).get('ttl_hours', 168)  # 7 days default
            ttl_seconds = ttl_hours * 3600

            cache_data = {
                'content': response.content,
                'provider': response.provider.value,
                'model': response.model,
                'tokens_used': response.tokens_used,
                'cost_estimate': response.cost_estimate,
                'processing_time_ms': response.processing_time_ms,
                'timestamp': response.timestamp.isoformat()
            }

            self.cache.set_json(cache_key, cache_data, ttl_seconds)
            logger.debug(f"LLM response cached: {cache_key}")

        except Exception as e:
            logger.warning(f"Failed to cache LLM response: {str(e)}")

    def _estimate_cost(self, provider: LLMProvider, tokens_used: int) -> float:
        """Estimate cost based on provider and token usage"""

        # Rough cost estimates (actual costs may vary)
        cost_per_1k_tokens = {
            LLMProvider.OPENAI: 0.002,  # GPT-3.5-turbo approximate
            LLMProvider.GEMINI: 0.001   # Gemini Pro approximate
        }

        rate = cost_per_1k_tokens.get(provider, 0.002)
        return (tokens_used / 1000) * rate

    def get_usage_stats(self) -> Dict[str, Any]:
        """Get current LLM usage statistics"""
        return {
            'tokens_today': self.cost_controller.usage.tokens_today,
            'requests_today': self.cost_controller.usage.requests_today,
            'requests_this_hour': self.cost_controller.usage.requests_this_hour,
            'total_cost_today': self.cost_controller.usage.total_cost_today,
            'available_providers': list(self.providers.keys()),
            'feature_enabled': is_feature_enabled('llm_integration'),
            'cost_limits': self.config.get('cost_controls', {})
        }

# Global LLM service instance
_llm_service: Optional[LLMService] = None

def get_llm_service() -> LLMService:
    """Get global LLM service instance"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service