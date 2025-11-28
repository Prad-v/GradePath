"""
Caching Service for Syllabus Data
Provides in-memory and file-based caching with TTL support.
"""
import logging
import json
import os
from datetime import datetime, timedelta
from typing import Optional, Any
from pathlib import Path
from cachetools import TTLCache
from app.config import settings

logger = logging.getLogger(__name__)


class CacheService:
    """
    Caching service for storing and retrieving syllabus data.
    Supports both in-memory and file-based caching with TTL.
    """

    def __init__(self, ttl_days: int = 7, max_size: int = 1000):
        """
        Initialize cache service.
        
        Args:
            ttl_days: Time to live in days (default: 7)
            max_size: Maximum number of items in memory cache
        """
        self.ttl_seconds = ttl_days * 24 * 60 * 60
        self.cache_dir = Path("backend/app/storage/cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # In-memory cache with TTL
        self.memory_cache = TTLCache(maxsize=max_size, ttl=self.ttl_seconds)
        
        logger.info(f"Cache service initialized with TTL: {ttl_days} days")

    def _get_cache_key(self, board: str, grade: int, subject: str) -> str:
        """Generate cache key from board, grade, and subject."""
        return f"{board}_{grade}_{subject}".lower().replace(" ", "_")

    def _get_cache_file_path(self, cache_key: str) -> Path:
        """Get file path for cache entry."""
        return self.cache_dir / f"{cache_key}.json"

    def get(self, board: str, grade: int, subject: str) -> Optional[Any]:
        """
        Get cached syllabus data.
        
        Args:
            board: Curriculum board
            grade: Grade level
            subject: Subject name
        
        Returns:
            Cached SyllabusResponse data or None if not found/expired
        """
        cache_key = self._get_cache_key(board, grade, subject)
        
        # Check in-memory cache first
        try:
            if cache_key in self.memory_cache:
                logger.debug(f"Cache hit (memory): {cache_key}")
                return self.memory_cache[cache_key]
        except Exception as e:
            logger.warning(f"Error accessing memory cache: {str(e)}")
        
        # Check file cache
        cache_file = self._get_cache_file_path(cache_key)
        if cache_file.exists():
            try:
                with open(cache_file, "r") as f:
                    cache_data = json.load(f)
                
                # Check if expired
                cached_time = datetime.fromisoformat(cache_data.get("timestamp", ""))
                if datetime.now() - cached_time < timedelta(seconds=self.ttl_seconds):
                    logger.debug(f"Cache hit (file): {cache_key}")
                    data = cache_data.get("data")
                    # Store in memory cache for faster access
                    self.memory_cache[cache_key] = data
                    return data
                else:
                    # Expired, remove file
                    logger.debug(f"Cache expired: {cache_key}")
                    cache_file.unlink()
            except Exception as e:
                logger.warning(f"Error reading cache file: {str(e)}")
        
        logger.debug(f"Cache miss: {cache_key}")
        return None

    def _prepare_data(self, data: Any) -> Any:
        """Convert BaseModel instances to plain dicts before caching."""
        try:
            if hasattr(data, "model_dump"):
                return data.model_dump()
            if hasattr(data, "dict"):
                return data.dict()
        except Exception as exc:
            logger.debug(f"Failed to serialize cache data via model_dump/dict: {exc}")
        return data

    def set(self, board: str, grade: int, subject: str, data: Any) -> None:
        """
        Store syllabus data in cache.
        
        Args:
            board: Curriculum board
            grade: Grade level
            subject: Subject name
            data: SyllabusResponse data to cache
        """
        cache_key = self._get_cache_key(board, grade, subject)
        
        try:
            prepared_data = self._prepare_data(data)
            # Store in memory cache
            self.memory_cache[cache_key] = prepared_data
            
            # Store in file cache
            cache_file = self._get_cache_file_path(cache_key)
            cache_data = {
                "timestamp": datetime.now().isoformat(),
                "data": prepared_data,
            }
            
            with open(cache_file, "w") as f:
                json.dump(cache_data, f, indent=2, default=str)
            
            logger.debug(f"Cached data: {cache_key}")
        except Exception as e:
                logger.error(f"Error caching data: {str(e)}")

    def exists(self, board: str, grade: int, subject: str) -> bool:
        """
        Check if cached data exists and is not expired.
        
        Args:
            board: Curriculum board
            grade: Grade level
            subject: Subject name
        
        Returns:
            True if cached data exists and is valid
        """
        return self.get(board, grade, subject) is not None

    def clear(self, board: Optional[str] = None, grade: Optional[int] = None, subject: Optional[str] = None) -> None:
        """
        Clear cache entries.
        
        Args:
            board: If provided, clear only this board's cache
            grade: If provided, clear only this grade's cache
            subject: If provided, clear only this subject's cache
        """
        if board and grade and subject:
            # Clear specific entry
            cache_key = self._get_cache_key(board, grade, subject)
            try:
                del self.memory_cache[cache_key]
            except KeyError:
                pass
            
            cache_file = self._get_cache_file_path(cache_key)
            if cache_file.exists():
                cache_file.unlink()
            
            logger.info(f"Cleared cache: {cache_key}")
        else:
            # Clear all cache
            self.memory_cache.clear()
            for cache_file in self.cache_dir.glob("*.json"):
                cache_file.unlink()
            logger.info("Cleared all cache")


# Global cache instance
cache_service = CacheService()

