from __future__ import annotations

import time
from typing import Callable, TypeVar

T = TypeVar("T")


def retry_with_backoff(
    retries: int,
    base: float,
    max_backoff: float,
    exceptions: tuple[type[BaseException], ...],
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        def wrapper(*args, **kwargs) -> T:
            delay = base
            last_err: BaseException | None = None
            for attempt in range(retries):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:  # type: ignore[misc]
                    last_err = e
                    if attempt == retries - 1:
                        break
                    time.sleep(min(delay, max_backoff))
                    delay *= 2
            assert last_err is not None
            raise last_err

        return wrapper

    return decorator

