"""Run maths in separate processes, with a time and memory limit.

Some expressions make computer algebra run for hours. A stuck process is killed
and replaced, so one bad question cannot take the server down.
"""

import asyncio
import multiprocessing
from concurrent.futures import TimeoutError as FutureTimeout
from functools import lru_cache

from pebble import ProcessExpired, ProcessPool

TIME_LIMIT_SECONDS = 20
MEMORY_LIMIT_BYTES = 2 * 1024**3


class MathTimeout(Exception):
    """The calculation took too long or used too much memory."""


def _limit_memory() -> None:
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT_BYTES, MEMORY_LIMIT_BYTES))
    except (ImportError, ValueError, OSError):
        pass  # not available on every platform


@lru_cache
def _pool() -> ProcessPool:
    return ProcessPool(max_workers=2, max_tasks=500, initializer=_limit_memory,
                       context=multiprocessing.get_context("spawn"))


async def run_math(function, *args):
    future = _pool().schedule(function, args=args, timeout=TIME_LIMIT_SECONDS)
    try:
        return await asyncio.wrap_future(future)
    except (FutureTimeout, TimeoutError, ProcessExpired, MemoryError, RecursionError) as exc:
        raise MathTimeout("This took too long to check. Try smaller steps.") from exc


def stop_workers() -> None:
    if _pool.cache_info().currsize:
        _pool().stop()
        _pool().join()
        _pool.cache_clear()
