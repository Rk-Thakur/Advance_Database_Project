import redis

from . import config


_REDIS: redis.Redis | None = None


def get_redis() -> redis.Redis:
    global _REDIS
    if _REDIS is None:
        _REDIS = redis.Redis(
            host=config.REDIS_HOST,
            port=config.REDIS_PORT,
            db=config.REDIS_DB,
            decode_responses=True,
        )
    return _REDIS
