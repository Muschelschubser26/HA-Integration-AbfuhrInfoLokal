"""Coordinate integration-owned filesystem mutations with the HA backup lifecycle.

HA's own Store/registry files are managed by HA. All future database connections
and journal lifecycle operations must participate in this boundary as well.
"""
from contextlib import contextmanager
from functools import wraps
from threading import Event, RLock, local

_lock = RLock()
_frozen = Event()
_thread = local()


class BackupInProgress(OSError):
    """The operation was not committed; retry after the HA backup ends."""


def frozen():
    return _frozen.is_set()


@contextmanager
def mutation():
    # Nested operations already admitted may finish as one unit. Never wait for
    # the whole backup (and never hold this lock across an async operation).
    if not getattr(_thread, 'depth', 0) and frozen():
        raise BackupInProgress('Home Assistant backup in progress')
    with _lock:
        depth = getattr(_thread, 'depth', 0)
        if not depth and frozen():
            raise BackupInProgress('Home Assistant backup in progress')
        _thread.depth = depth + 1
        try:
            yield
        finally:
            _thread.depth = depth


def coordinated(func):
    @wraps(func)
    def wrapped(*args, **kwargs):
        with mutation():
            return func(*args, **kwargs)
    return wrapped


def freeze():
    # Close admission BEFORE waiting for the current writer. No new mutation
    # can starve this barrier. Executor-only, not the HA event loop.
    _frozen.set()
    with _lock:
        pass


def thaw():
    # Only the official post-backup lifecycle may lift the barrier.
    with _lock:
        _frozen.clear()
