import redis
from app.config import REDIS_HOST, REDIS_PORT

def get_redis_client():
    # Adding protocol=2 forces compatibility with Redis 5.0 on Windows
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0, protocol=2)