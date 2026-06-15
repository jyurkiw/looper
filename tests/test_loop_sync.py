import pytest
from looper import Looper


def test_events_dispatched_in_order():
    loop = Looper(context=None)
    loop.add_event("a")
    loop.add_event("b")
    loop.add_event("c")
    fired: list[str] = []
    for name in ("a", "b", "c"):
        loop.register(name, lambda event, dt, ctx: fired.append(event))
    loop.run_once()
    assert fired == ["a", "b", "c"]


def test_context_shared_across_handlers():
    class State:
        value = 0

    state = State()
    loop = Looper(context=state)
    loop.add_event("update")
    loop.register("update", lambda event, dt, ctx: setattr(ctx, "value", ctx.value + 1))
    loop.register("update", lambda event, dt, ctx: setattr(ctx, "value", ctx.value + 10))
    loop.run_once()
    assert state.value == 11


def test_dt_is_int_and_nonnegative():
    loop = Looper(context=None)
    loop.add_event("tick")
    dts: list[int] = []
    loop.register("tick", lambda event, dt, ctx: dts.append(dt))
    loop.run_once()
    loop.run_once()
    assert all(isinstance(d, int) for d in dts)
    assert all(d >= 0 for d in dts)


def test_run_stops_after_n_iterations():
    class State:
        count = 0

    state = State()
    loop = Looper(context=state)
    loop.add_event("tick")

    def handler(event, dt, ctx):
        ctx.count += 1
        if ctx.count >= 5:
            loop.stop()

    loop.register("tick", handler)
    loop.run()
    assert state.count == 5


def test_async_handler_in_sync_run_raises():
    loop = Looper(context=None)
    loop.add_event("tick")

    async def async_handler(event, dt, ctx):
        pass

    loop.register("tick", async_handler)
    with pytest.raises(TypeError, match="coroutine"):
        loop.run_once()


def test_event_name_passed_to_handler():
    loop = Looper(context=None)
    loop.add_event("my_event")
    names: list[str] = []
    loop.register("my_event", lambda event, dt, ctx: names.append(event))
    loop.run_once()
    assert names == ["my_event"]
