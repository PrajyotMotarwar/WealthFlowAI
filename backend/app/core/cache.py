import json
import logging
import time
from typing import Any, Optional

import redis

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class CacheManager:
    """Redis 7 cache with transparent in-memory fallback when Redis is unavailable."""

    def __init__(self, redis_url: Optional[str] = None) -> None:
        settings = get_settings()
        self._redis_url = redis_url or settings.REDIS_URL
        self._client: Optional[redis.Redis] = None
        self._memory_store: dict[str, tuple[str, Optional[float]]] = {}
        self._connect()

    def _connect(self) -> None:
        try:
            client = redis.Redis.from_url(
                self._redis_url,
                decode_responses=True,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
            )
            client.ping()
            self._client = client
        except Exception as exc:
            logger.warning("Redis unavailable (%s); using in-memory fallback cache.", exc)
            self._client = None

    @property
    def is_redis_connected(self) -> bool:
        if self._client is None:
            return False
        try:
            self._client.ping()
            return True
        except Exception:
            self._client = None
            return False

    def get(self, key: str) -> Optional[Any]:
        if self._client is not None:
            try:
                raw = self._client.get(key)
                return json.loads(raw) if raw is not None else None
            except Exception as exc:
                logger.warning("Redis GET failed for %s: %s", key, exc)

        entry = self._memory_store.get(key)
        if entry is None:
            return None
        raw_val, expires_at = entry
        if expires_at is not None and time.time() > expires_at:
            self._memory_store.pop(key, None)
            return None
        return json.loads(raw_val)

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> bool:
        serialized = json.dumps(value, default=str)
        if self._client is not None:
            try:
                self._client.setex(key, ttl_seconds, serialized)
                return True
            except Exception as exc:
                logger.warning("Redis SETEX failed for %s: %s", key, exc)

        expires_at = time.time() + ttl_seconds if ttl_seconds > 0 else None
        self._memory_store[key] = (serialized, expires_at)
        return True

    def delete(self, key: str) -> None:
        if self._client is not None:
            try:
                self._client.delete(key)
            except Exception:
                pass
        self._memory_store.pop(key, None)

    def clear_memory(self) -> None:
        self._memory_store.clear()


_cache_instance: Optional[CacheManager] = None


def get_cache() -> CacheManager:
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = CacheManager()
    return _cache_instance
