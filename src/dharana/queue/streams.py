"""Publish references only. The worker loads redacted data by owner and ID."""

from redis.asyncio import Redis

# XADD and the receipt run atomically. A retry after a lost reply is safe.
_PUBLISH = """
if redis.call('HEXISTS', KEYS[2], ARGV[2]) == 0 then
    local id = redis.call('XADD', KEYS[1], '*', 'owner_id', ARGV[1],
                          'episode_id', ARGV[2])
    redis.call('HSET', KEYS[2], ARGV[2], id)
end
return 1
"""


async def enqueue(redis: Redis, owner_id: str, episode_id: str) -> None:
    await redis.eval(
        _PUBLISH, 2, "dharana:ingest", "dharana:published", owner_id, episode_id
    )
