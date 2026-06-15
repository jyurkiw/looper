from __future__ import annotations

from dataclasses import dataclass, field

from ._types import HandlerFn


@dataclass
class Event:
    name: str
    handlers: list[tuple[HandlerFn, dict]] = field(default_factory=list)

    def add_handler(self, fn: HandlerFn, payload: dict) -> None:
        self.handlers.append((fn, payload))

    def remove_handler(self, fn: HandlerFn) -> None:
        for i, (registered, _) in enumerate(self.handlers):
            if registered is fn:
                del self.handlers[i]
                return
        raise ValueError(f"Handler {fn!r} is not registered on event {self.name!r}")
