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
    context = multiprocessing.get_context("spawn")
    context.RLock()  # raises OSError now, not in the middle of a question, when there is no shared memory
    return ProcessPool(max_workers=2, max_tasks=500, initializer=_limit_memory, context=context)


def _answer(pipe, function, args) -> None:
    _limit_memory()
    try:
        pipe.send((True, function(*args)))
    except Exception as exc:
        pipe.send((False, exc))


def _run_alone(function, args):
    """One new process for one calculation. Slower to start than the pool, but needs no shared memory."""
    context = multiprocessing.get_context("spawn")
    ours, theirs = context.Pipe(duplex=False)
    process = context.Process(target=_answer, args=(theirs, function, args), daemon=True)
    process.start()
    theirs.close()
    try:
        if not ours.poll(TIME_LIMIT_SECONDS):
            raise TimeoutError
        worked, value = ours.recv()
    except EOFError as exc:  # it died without an answer
        raise MemoryError from exc
    finally:
        process.kill()
        process.join()
        ours.close()
    if not worked:
        raise value
    return value


async def run_math(function, *args):
    try:
        try:
            pool = _pool()
        except OSError:  # some serverless hosts have no shared memory, which the pool needs
            return await asyncio.to_thread(_run_alone, function, args)
        return await asyncio.wrap_future(pool.schedule(function, args=args, timeout=TIME_LIMIT_SECONDS))
    except (FutureTimeout, TimeoutError, ProcessExpired, MemoryError, RecursionError) as exc:
        raise MathTimeout("This took too long to check. Try smaller steps.") from exc


def stop_workers() -> None:
    if _pool.cache_info().currsize:
        _pool().stop()
        _pool().join()
        _pool.cache_clear()
