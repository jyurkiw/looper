from __future__ import annotations

import asyncio
import inspect
import time
from typing import Generic

from ._event import Event
from ._types import ExitTestFn, HandlerFn, T


class Looper(Generic[T]):
    """An ordered event-registration loop driver.

    Maintains a queue of named events that are dispatched in sequence.
    After all events have been processed the loop starts over from the
    beginning.  Each handler receives the event name, a delta time in
    **microseconds** since the event was last dispatched, the shared
    context object, and any keyword payload that was bound at
    registration time.

    Handler signature::

        def handler(event: str, dt: int, context: T, **payload) -> None: ...

    Async handlers are supported when using :meth:`run_once_async` or
    :meth:`arun`.

    An optional exit condition can be checked at the start of every pass
    (see :meth:`run_once` / :meth:`run_once_async`): if it evaluates to
    ``True``, the pass is skipped and the loop stops.

    Args:
        context: A shared mutable object passed to every handler on
            every dispatch.  May be any type.
        exit_value_name: Name of an attribute on *context* to watch.
            Equivalent to passing
            ``exit_test_func=lambda ctx: bool(getattr(ctx, exit_value_name))``.
            Mutually exclusive with *exit_test_func*.
        exit_test_func: A callable ``(context: T) -> bool`` (or an
            ``async def`` returning ``bool``) evaluated at the start of
            every pass.  The loop stops without dispatching events for
            that pass if it returns ``True``.  Mutually exclusive with
            *exit_value_name*.

    Raises:
        ValueError: If both *exit_value_name* and *exit_test_func* are given.

    Example::

        class State:
            score: int = 0

        state = State()
        loop = Looper(context=state)

        loop.add_event("input")
        loop.add_event("update")
        loop.add_event("render")

        loop.register("update", move_player)
        loop.register("update", apply_physics, gravity=9.8)
        loop.register("render", draw_scene)

        loop.run()
    """

    def __init__(
        self,
        context: T,
        *,
        exit_value_name: str | None = None,
        exit_test_func: ExitTestFn[T] | None = None,
    ) -> None:
        if exit_value_name is not None and exit_test_func is not None:
            raise ValueError(
                "Pass only one of exit_value_name or exit_test_func, not both"
            )
        if exit_value_name is not None:
            exit_test_func = lambda ctx: bool(getattr(ctx, exit_value_name))  # noqa: E731

        self._context = context
        self._events: list[Event] = []
        self._running = False
        self._last_time: dict[str, float] | None = None
        self._exit_test_func: ExitTestFn[T] | None = exit_test_func

    # ------------------------------------------------------------------
    # Event queue management
    # ------------------------------------------------------------------

    def add_event(
        self,
        name: str,
        *,
        add_before: bool = True,
        add_after: bool = True,
    ) -> None:
        """Append a named event — and optional bookend events — to the dispatch queue.

        By default three events are added in order:
        ``before_<name>``, ``<name>``, and ``after_<name>``.  Set
        *add_before* or *add_after* to ``False`` to suppress either bookend.

        Bookend events work exactly like any other event: handlers can be
        registered on them with :meth:`register`, and they receive the same
        *event*, *dt*, and *context* arguments.

        Args:
            name: A unique string identifier for the event.
            add_before: If ``True`` (default), prepend a ``before_<name>``
                event immediately before *name* in the queue.
            add_after: If ``True`` (default), append an ``after_<name>``
                event immediately after *name* in the queue.

        Raises:
            ValueError: If any of the events to be added already exist.
        """
        if add_before:
            self._add_single_event(f"before_{name}")
        self._add_single_event(name)
        if add_after:
            self._add_single_event(f"after_{name}")

    def _add_single_event(self, name: str) -> None:
        if any(e.name == name for e in self._events):
            raise ValueError(f"Event {name!r} already exists")
        self._events.append(Event(name))

    # ------------------------------------------------------------------
    # Handler registration
    # ------------------------------------------------------------------

    def register(self, event: str, handler: HandlerFn, **payload) -> None:
        """Register a handler for a named event.

        Multiple handlers may be registered for the same event; they are
        called in registration order.  Keyword arguments beyond *handler*
        are captured as a payload and forwarded to the handler on every
        call::

            loop.register("update", apply_physics, gravity=9.8)

        Args:
            event: The name of the event to register against.
            handler: A callable with the signature
                ``(event: str, dt: int, context: T, **payload) -> None``.
                May be an ``async def`` function when the loop is driven
                with :meth:`run_once_async` or :meth:`arun`.
            **payload: Arbitrary keyword arguments bound to this handler
                and passed on every invocation.

        Raises:
            KeyError: If *event* has not been added with :meth:`add_event`.
        """
        self._get_event(event).add_handler(handler, payload)

    def unregister(self, event: str, handler: HandlerFn) -> None:
        """Remove a previously registered handler from an event.

        Args:
            event: The name of the event.
            handler: The exact callable that was passed to :meth:`register`.

        Raises:
            KeyError: If *event* does not exist.
            ValueError: If *handler* is not registered on *event*.
        """
        self._get_event(event).remove_handler(handler)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def stop(self) -> None:
        """Signal the loop to stop after the current pass completes.

        Safe to call from inside a handler or from another thread.
        Has no effect if the loop is not running.
        """
        self._running = False

    # ------------------------------------------------------------------
    # Single-pass methods (nestable)
    # ------------------------------------------------------------------

    def run_once(self) -> None:
        """Dispatch every event in the queue exactly once and return.

        This is the building block for nesting: a handler on an outer
        :class:`Looper` can call ``inner.run_once()`` to drive an inner
        loop in lock-step::

            def outer_update(event, dt, ctx):
                inner_loop.run_once()

        Delta times are tracked independently per :class:`Looper`
        instance, so nesting does not affect timing accuracy.

        Raises:
            TypeError: If any registered handler is a coroutine function,
                or if ``exit_test_func`` is a coroutine function.
                Use :meth:`run_once_async` in an async context instead.
        """
        if self._check_exit():
            self.stop()
            return
        self._ensure_timers()
        assert self._last_time is not None
        for event in self._events:
            now = time.perf_counter()
            dt = int((now - self._last_time[event.name]) * 1_000_000)
            self._last_time[event.name] = now
            for handler, payload in event.handlers:
                if inspect.iscoroutinefunction(handler):
                    raise TypeError(
                        f"Handler {handler!r} is a coroutine function; "
                        "use run_once_async() in an async context"
                    )
                handler(event.name, dt, self._context, **payload)

    async def run_once_async(self) -> None:
        """Async version of :meth:`run_once`.

        Dispatches every event in the queue exactly once, awaiting any
        coroutine handlers.  Yields control back to the event loop with
        ``asyncio.sleep(0)`` after the full pass.

        Suitable for nesting inside an async outer handler::

            async def outer_update(event, dt, ctx):
                await inner_loop.run_once_async()
        """
        if await self._check_exit_async():
            self.stop()
            return
        self._ensure_timers()
        assert self._last_time is not None
        for event in self._events:
            now = time.perf_counter()
            dt = int((now - self._last_time[event.name]) * 1_000_000)
            self._last_time[event.name] = now
            for handler, payload in event.handlers:
                result = handler(event.name, dt, self._context, **payload)
                if inspect.isawaitable(result):
                    await result
        await asyncio.sleep(0)

    # ------------------------------------------------------------------
    # Continuous run methods
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Run the loop synchronously, blocking the calling thread.

        Calls :meth:`run_once` in a tight loop until :meth:`stop` is
        called (typically from within a handler).

        Example::

            def tick(event, dt, ctx):
                ctx.frame += 1
                if ctx.frame >= 1000:
                    loop.stop()

            loop.register("update", tick)
            loop.run()
        """
        self._running = True
        try:
            while self._running:
                self.run_once()
        finally:
            self._running = False

    async def arun(self) -> None:
        """Run the loop asynchronously, suspending the calling coroutine.

        Calls :meth:`run_once_async` in a loop until :meth:`stop` is
        called.  Yields to the asyncio event loop between passes so other
        tasks can make progress.

        Example::

            async def main():
                await loop.arun()

            asyncio.run(main())
        """
        self._running = True
        try:
            while self._running:
                await self.run_once_async()
        finally:
            self._running = False

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _get_event(self, name: str) -> Event:
        for event in self._events:
            if event.name == name:
                return event
        raise KeyError(f"No event named {name!r}")

    def _ensure_timers(self) -> None:
        if self._last_time is None:
            now = time.perf_counter()
            self._last_time = {event.name: now for event in self._events}

    def _check_exit(self) -> bool:
        if self._exit_test_func is None:
            return False
        if inspect.iscoroutinefunction(self._exit_test_func):
            raise TypeError(
                f"exit_test_func {self._exit_test_func!r} is a coroutine "
                "function; use run_once_async() or arun() in an async context"
            )
        return bool(self._exit_test_func(self._context))

    async def _check_exit_async(self) -> bool:
        if self._exit_test_func is None:
            return False
        result = self._exit_test_func(self._context)
        if inspect.isawaitable(result):
            result = await result
        return bool(result)
