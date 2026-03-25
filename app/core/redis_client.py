import redis
from app.core.config import settings

# A simple synchronous redis connection for blacklisting tokens
# We'll connect using the broker URL from celery since it's the same Redis instance
redis_client = redis.Redis.from_url(
    "redis://redis:6379/0", 
    decode_responses=True
)
