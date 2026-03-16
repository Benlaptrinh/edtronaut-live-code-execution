from redis import Redis


class RateLimitExceeded(Exception):
    pass


def enforce_run_rate_limit(redis_conn: Redis, session_id: str, max_runs_per_minute: int) -> None:
    key = f"rate:session:{session_id}"
    current = redis_conn.incr(key)
    if current == 1:
        redis_conn.expire(key, 60)
    if current > max_runs_per_minute:
        raise RateLimitExceeded(f"Rate limit exceeded: max {max_runs_per_minute} runs/minute")
