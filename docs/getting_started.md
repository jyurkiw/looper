# Getting started

## Installation

```bash
pip install looper
```

## Concepts

| Concept | Description |
|---------|-------------|
| **Event queue** | An ordered list of named events dispatched in sequence, cycling back to the start. |
| **Handler** | A callable registered to an event. Multiple handlers per event are called in registration order. |
| **Delta time** | Microseconds elapsed since this specific event was last dispatched, passed as `dt: int`. |
| **Context** | A single user-supplied object shared across every handler in the loop. |
| **Payload** | Keyword args bound at `register()` time and forwarded to that handler on every call. |
| **Bookend events** | `add_event()` automatically adds `before_<name>` and `after_<name>` alongside each event. |

## Basic example

```python
from looper import Looper

class GameState:
    frame: int = 0

state = GameState()
loop = Looper(context=state)

# Define events in dispatch order
loop.add_event("input")
loop.add_event("update")
loop.add_event("render")

def handle_input(event, dt, ctx):
    pass  # read keyboard / mouse here

def update(event, dt, ctx):
    ctx.frame += 1
    if ctx.frame >= 1000:
        loop.stop()

def render(event, dt, ctx):
    pass  # draw here

loop.register("input",  handle_input)
loop.register("update", update)
loop.register("render", render)

loop.run()
```

## Payload binding

Extra keyword arguments passed to `register()` are forwarded to that specific
handler on every call:

```python
loop.register("update", apply_physics, gravity=9.8, drag=0.02)

def apply_physics(event, dt, ctx, *, gravity, drag):
    ctx.velocity -= gravity * (dt / 1_000_000)
    ctx.velocity *= (1 - drag)
```

## Exit conditions

Instead of calling `loop.stop()` from inside a handler, you can give the
`Looper` an exit condition to check automatically.  It's evaluated once at
the start of every pass (before any events are dispatched); if it's `True`
the loop stops without running that pass's handlers.

Watch an attribute on the context object with `exit_value_name`:

```python
class State:
    frame: int = 0
    should_exit: bool = False

state = State()
loop = Looper(context=state, exit_value_name="should_exit")
loop.add_event("update")

def update(event, dt, ctx):
    ctx.frame += 1
    if ctx.frame >= 1000:
        ctx.should_exit = True

loop.register("update", update)
loop.run()
```

Or supply a predicate directly with `exit_test_func`, which receives the
context and may be `async`:

```python
loop = Looper(context=state, exit_test_func=lambda ctx: ctx.frame >= 1000)
```

`exit_value_name` and `exit_test_func` are mutually exclusive — passing
both raises `ValueError`. Under the hood, `exit_value_name` just builds an
`exit_test_func` for you.

## Async usage

Use `arun()` (or `run_once_async()` for a single pass) when running inside
an asyncio event loop.  Both sync and async handlers are accepted:

```python
import asyncio
from looper import Looper

loop = Looper(context=None)
loop.add_event("tick")

async def async_tick(event, dt, ctx):
    await asyncio.sleep(0)  # or any other async work

loop.register("tick", async_tick)
asyncio.run(loop.arun())
```

## Before and after events

Every call to `add_event("update")` automatically inserts three events into
the dispatch queue:

```
before_update  →  update  →  after_update
```

Register handlers on the bookend events just like any other event:

```python
loop.add_event("update")

loop.register("before_update", clear_input_buffer)
loop.register("update",        run_simulation)
loop.register("after_update",  flush_render_queue)
```

Suppress either bookend with the keyword arguments:

```python
loop.add_event("render", add_before=False)           # update, after_render only
loop.add_event("debug",  add_after=False)            # before_debug, debug only
loop.add_event("tick",   add_before=False, add_after=False)  # tick only
```

## Nesting loopers

`run_once()` and `run_once_async()` dispatch all events once and return,
making it easy to nest a sub-loop inside an outer loop's handler:

```python
inner = Looper(context=state)
inner.add_event("physics")
inner.register("physics", physics_step)

outer = Looper(context=state)
outer.add_event("update")

def outer_update(event, dt, ctx):
    inner.run_once()   # inner loop ticks once per outer tick

outer.register("update", outer_update)
outer.run()
```

Delta times are tracked independently per `Looper` instance, so nesting
does not affect timing accuracy.
