"""
Redis Integration Service for Resume Matcher
Optional Redis support with automatic fallback to in-memory caching
"""

import json
import threading
import time
from typing import Dict, Any, Optional, Union, List
from datetime import datetime, timedelta
from abc import ABC, abstractmethod

from src.core.enhanced_config import get_enhanced_config_manager, is_feature_enabled
from src.utils.logger import get_logger

logger = get_logger(__name__, "redis")

class CacheInterface(ABC):
    """Abstract interface for caching implementations"""

    @abstractmethod
    def get(self, key: str) -> Optional[str]:
        """Get value by key"""
        pass

    @abstractmethod
    def set(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        """Set key-value pair with optional TTL"""
        pass

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Delete key"""
        pass

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Check if key exists"""
        pass

    @abstractmethod
    def clear(self) -> bool:
        """Clear all cached data"""
        pass

    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        pass

class InMemoryCache(CacheInterface):
    """In-memory cache implementation as Redis fallback"""

    def __init__(self):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()
        self._stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "deletes": 0,
            "created_at": datetime.now()
        }

    def get(self, key: str) -> Optional[str]:
        """Get value by key"""
        with self._lock:
            if key not in self._cache:
                self._stats["misses"] += 1
                return None

            item = self._cache[key]

            # Check TTL
            if item.get("expires_at") and datetime.now() > item["expires_at"]:
                del self._cache[key]
                self._stats["misses"] += 1
                return None

            self._stats["hits"] += 1
            return item["value"]

    def set(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        """Set key-value pair with optional TTL"""
        try:
            with self._lock:
                expires_at = None
                if ttl:
                    expires_at = datetime.now() + timedelta(seconds=ttl)

                self._cache[key] = {
                    "value": value,
                    "created_at": datetime.now(),
                    "expires_at": expires_at
                }

                self._stats["sets"] += 1
                return True

        except Exception as e:
            logger.error(f"Failed to set cache key {key}: {str(e)}")
            return False

    def delete(self, key: str) -> bool:
        """Delete key"""
        try:
            with self._lock:
                if key in self._cache:
                    del self._cache[key]
                    self._stats["deletes"] += 1
                    return True
                return False

        except Exception as e:
            logger.error(f"Failed to delete cache key {key}: {str(e)}")
            return False

    def exists(self, key: str) -> bool:
        """Check if key exists"""
        return self.get(key) is not None

    def clear(self) -> bool:
        """Clear all cached data"""
        try:
            with self._lock:
                count = len(self._cache)
                self._cache.clear()
                logger.info(f"Cleared {count} items from in-memory cache")
                return True

        except Exception as e:
            logger.error(f"Failed to clear cache: {str(e)}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self._lock:
            current_time = datetime.now()
            uptime = (current_time - self._stats["created_at"]).total_seconds()

            return {
                **self._stats,
                "current_keys": len(self._cache),
                "uptime_seconds": uptime,
                "hit_rate": self._stats["hits"] / max(1, self._stats["hits"] + self._stats["misses"]),
                "type": "in_memory"
            }

class RedisCache(CacheInterface):
    """Redis cache implementation"""

    def __init__(self, redis_config: Dict[str, Any]):
        self.redis_config = redis_config
        self._redis_client = None
        self._connection_pool = None
        self._stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "deletes": 0,
            "connection_errors": 0,
            "created_at": datetime.now()
        }

        self._connect()

    def _connect(self) -> bool:
        """Establish Redis connection"""
        try:
            import redis

            # Create connection pool
            self._connection_pool = redis.ConnectionPool(
                host=self.redis_config.get("host", "localhost"),
                port=self.redis_config.get("port", 6379),
                db=self.redis_config.get("db", 0),
                password=self.redis_config.get("password"),
                max_connections=self.redis_config.get("connection_pool_size", 20),
                socket_timeout=self.redis_config.get("socket_timeout", 30)
            )

            self._redis_client = redis.Redis(connection_pool=self._connection_pool)

            # Test connection
            self._redis_client.ping()
            logger.info("Redis connection established successfully")
            return True

        except ImportError:
            logger.warning("Redis library not installed, falling back to in-memory cache")
            return False
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {str(e)}")
            self._stats["connection_errors"] += 1
            return False

    def get(self, key: str) -> Optional[str]:
        """Get value by key"""
        try:
            if not self._redis_client:
                return None

            value = self._redis_client.get(key)
            if value is None:
                self._stats["misses"] += 1
                return None

            self._stats["hits"] += 1
            return value.decode('utf-8') if isinstance(value, bytes) else str(value)

        except Exception as e:
            logger.error(f"Redis get error for key {key}: {str(e)}")
            self._stats["connection_errors"] += 1
            return None

    def set(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        """Set key-value pair with optional TTL"""
        try:
            if not self._redis_client:
                return False

            result = self._redis_client.set(key, value, ex=ttl)
            if result:
                self._stats["sets"] += 1
                return True
            return False

        except Exception as e:
            logger.error(f"Redis set error for key {key}: {str(e)}")
            self._stats["connection_errors"] += 1
            return False

    def delete(self, key: str) -> bool:
        """Delete key"""
        try:
            if not self._redis_client:
                return False

            result = self._redis_client.delete(key)
            if result > 0:
                self._stats["deletes"] += 1
                return True
            return False

        except Exception as e:
            logger.error(f"Redis delete error for key {key}: {str(e)}")
            self._stats["connection_errors"] += 1
            return False

    def exists(self, key: str) -> bool:
        """Check if key exists"""
        try:
            if not self._redis_client:
                return False

            return bool(self._redis_client.exists(key))

        except Exception as e:
            logger.error(f"Redis exists error for key {key}: {str(e)}")
            self._stats["connection_errors"] += 1
            return False

    def clear(self) -> bool:
        """Clear all cached data"""
        try:
            if not self._redis_client:
                return False

            self._redis_client.flushdb()
            logger.info("Redis cache cleared")
            return True

        except Exception as e:
            logger.error(f"Redis clear error: {str(e)}")
            self._stats["connection_errors"] += 1
            return False

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        current_time = datetime.now()
        uptime = (current_time - self._stats["created_at"]).total_seconds()

        stats = {
            **self._stats,
            "uptime_seconds": uptime,
            "hit_rate": self._stats["hits"] / max(1, self._stats["hits"] + self._stats["misses"]),
            "type": "redis",
            "connected": self._redis_client is not None
        }

        # Add Redis-specific stats if connected
        if self._redis_client:
            try:
                redis_info = self._redis_client.info()
                stats.update({
                    "redis_version": redis_info.get("redis_version"),
                    "used_memory": redis_info.get("used_memory"),
                    "connected_clients": redis_info.get("connected_clients"),
                    "total_commands_processed": redis_info.get("total_commands_processed")
                })
            except Exception as e:
                logger.debug(f"Could not get Redis info: {str(e)}")

        return stats

class CacheService:
    """
    Cache service that automatically chooses between Redis and in-memory cache
    based on configuration and availability
    """

    def __init__(self):
        self._cache: Optional[CacheInterface] = None
        self._initialize_cache()

    def _initialize_cache(self) -> None:
        """Initialize cache based on configuration"""
        config_manager = get_enhanced_config_manager()
        redis_config = config_manager.get_redis_config()

        if redis_config.get("enabled", False):
            logger.info("Attempting to initialize Redis cache")

            # Try Redis first
            redis_cache = RedisCache(redis_config)
            if redis_cache._redis_client:  # Connection successful
                self._cache = redis_cache
                logger.info("Redis cache initialized successfully")
                return

            # Redis failed, check if fallback is allowed
            if redis_config.get("fallback_to_memory", True):
                logger.info("Redis failed, falling back to in-memory cache")
                self._cache = InMemoryCache()
            else:
                logger.error("Redis failed and fallback disabled")
                raise RuntimeError("Cache initialization failed")
        else:
            logger.info("Redis disabled, using in-memory cache")
            self._cache = InMemoryCache()

    def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        """Get JSON object from cache"""
        value = self._cache.get(key)
        if value is None:
            return None

        try:
            return json.loads(value)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to decode JSON for key {key}: {str(e)}")
            return None

    def set_json(self, key: str, value: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Set JSON object in cache"""
        try:
            json_str = json.dumps(value)
            return self._cache.set(key, json_str, ttl)
        except Exception as e:
            logger.error(f"Failed to encode JSON for key {key}: {str(e)}")
            return False

    def get(self, key: str) -> Optional[str]:
        """Get string value from cache"""
        return self._cache.get(key)

    def set(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        """Set string value in cache"""
        return self._cache.set(key, value, ttl)

    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        return self._cache.delete(key)

    def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        return self._cache.exists(key)

    def clear(self) -> bool:
        """Clear all cached data"""
        return self._cache.clear()

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return self._cache.get_stats()

    def cache_similarity_score(self, resume_id: str, job_id: str,
                             similarity_data: Dict[str, Any], ttl: int = 3600) -> bool:
        """Cache similarity score calculation"""
        cache_key = f"similarity:{resume_id}:{job_id}"
        return self.set_json(cache_key, similarity_data, ttl)

    def get_cached_similarity_score(self, resume_id: str, job_id: str) -> Optional[Dict[str, Any]]:
        """Get cached similarity score"""
        cache_key = f"similarity:{resume_id}:{job_id}"
        return self.get_json(cache_key)

    def cache_parsed_resume(self, resume_id: str, parsed_data: Dict[str, Any],
                          ttl: int = 86400) -> bool:
        """Cache parsed resume data"""
        cache_key = f"parsed_resume:{resume_id}"
        return self.set_json(cache_key, parsed_data, ttl)

    def get_cached_parsed_resume(self, resume_id: str) -> Optional[Dict[str, Any]]:
        """Get cached parsed resume data"""
        cache_key = f"parsed_resume:{resume_id}"
        return self.get_json(cache_key)

    def cache_job_extraction(self, url_hash: str, job_data: Dict[str, Any],
                           ttl: int = 43200) -> bool:
        """Cache extracted job data from URL"""
        cache_key = f"job_extraction:{url_hash}"
        return self.set_json(cache_key, job_data, ttl)

    def get_cached_job_extraction(self, url_hash: str) -> Optional[Dict[str, Any]]:
        """Get cached job extraction data"""
        cache_key = f"job_extraction:{url_hash}"
        return self.get_json(cache_key)

    def cache_llm_response(self, input_hash: str, response_data: Dict[str, Any],
                         ttl: int = 604800) -> bool:
        """Cache LLM response"""
        cache_key = f"llm_response:{input_hash}"
        return self.set_json(cache_key, response_data, ttl)

    def get_cached_llm_response(self, input_hash: str) -> Optional[Dict[str, Any]]:
        """Get cached LLM response"""
        cache_key = f"llm_response:{input_hash}"
        return self.get_json(cache_key)

# Global cache service instance
_cache_service: Optional[CacheService] = None

def get_cache_service() -> CacheService:
    """Get global cache service instance"""
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
    return _cache_service

def cache_similarity_score(resume_id: str, job_id: str, similarity_data: Dict[str, Any]) -> bool:
    """Convenience function to cache similarity score"""
    if not is_feature_enabled('multi_modal_similarity'):
        return False

    similarity_config = get_enhanced_config_manager().get_similarity_config()
    if not similarity_config.get('cache_similarities', False):
        return False

    ttl = similarity_config.get('cache_ttl_hours', 24) * 3600
    return get_cache_service().cache_similarity_score(resume_id, job_id, similarity_data, ttl)

def get_cached_similarity_score(resume_id: str, job_id: str) -> Optional[Dict[str, Any]]:
    """Convenience function to get cached similarity score"""
    if not is_feature_enabled('multi_modal_similarity'):
        return None

    similarity_config = get_enhanced_config_manager().get_similarity_config()
    if not similarity_config.get('cache_similarities', False):
        return None

    return get_cache_service().get_cached_similarity_score(resume_id, job_id)