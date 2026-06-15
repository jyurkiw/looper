# looper

A lightweight, delta-time-driven event registration loop driver for Python.

Inspired by the game loop in MonoGame, `looper` lets you define an ordered queue
of named events that are dispatched in sequence — cycling back to the start
indefinitely.  Unlike fixed Update/Draw events, every event in `looper` is fully
user-definable.

**[Documentation](https://jyurkiw.github.io/looper)**

## Installation

```bash
pip install looper
```

Requires Python 3.11+.

## Quick start

```python
from looper import Looper

class GameState:
    frame: int = 0

state = GameState()
loop = Looper(context=state)

loop.add_event("input")
loop.add_event("update")
loop.add_event("render")

def on_update(event, dt, ctx):
    # dt is microseconds since this event was last dispatched
    ctx.frame += 1
    if ctx.frame >= 1000:
        loop.stop()

loop.register("input",  lambda e, dt, ctx: None)
loop.register("update", on_update)
loop.register("render", lambda e, dt, ctx: None)

loop.run()
```

## Key features

- **Ordered event queue** — events dispatch in the order you add them, then repeat.
- **Delta time in microseconds** — each handler receives `dt: int`, the time elapsed since this specific event was last dispatched.
- **Shared context** — one object passed to every handler; no globals needed.
- **Per-handler payload** — bind keyword args at registration time and receive them on every call.
- **Nestable** — `run_once()` / `run_once_async()` dispatch all events once and return, so a sub-loop can live inside an outer handler.
- **Async support** — `async def` handlers work natively with `arun()` / `run_once_async()`.

## License

MIT
