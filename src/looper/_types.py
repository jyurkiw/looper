from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")

HandlerFn = Callable[..., None | Awaitable[None]]
ExitTestFn = Callable[[T], bool | Awaitable[bool]]
