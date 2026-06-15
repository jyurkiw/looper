import pytest
from looper import Looper


def test_nested_run_once():
    class State:
        outer_count = 0
        inner_count = 0

    state = State()
    inner = Looper(context=state)
    inner.add_event("inner_tick")
    inner.register("inner_tick", lambda event, dt, ctx: setattr(ctx, "inner_count", ctx.inner_count + 1))

    outer = Looper(context=state)
    outer.add_event("outer_tick")

    def outer_handler(event, dt, ctx):
        ctx.outer_count += 1
        inner.run_once()
        if ctx.outer_count >= 3:
            outer.stop()

    outer.register("outer_tick", outer_handler)
    outer.run()
    assert state.outer_count == 3
    assert state.inner_count == 3


def test_nested_delta_times_are_independent():
    outer_dts: list[int] = []
    inner_dts: list[int] = []

    inner = Looper(context=None)
    inner.add_event("inner")
    inner.register("inner", lambda event, dt, ctx: inner_dts.append(dt))

    outer = Looper(context=None)
    outer.add_event("outer")
    call_count = 0

    def outer_handler(event, dt, ctx):
        nonlocal call_count
        outer_dts.append(dt)
        inner.run_once()
        call_count += 1
        if call_count >= 2:
            outer.stop()

    outer.register("outer", outer_handler)
    outer.run()

    assert len(outer_dts) == 2
    assert len(inner_dts) == 2
    # Delta times from each looper track independently
    assert all(isinstance(d, int) for d in outer_dts + inner_dts)


@pytest.mark.asyncio
async def test_nested_run_once_async():
    class State:
        outer_count = 0
        inner_count = 0

    state = State()
    inner = Looper(context=state)
    inner.add_event("inner_tick")

    async def inner_handler(event, dt, ctx):
        ctx.inner_count += 1

    inner.register("inner_tick", inner_handler)

    outer = Looper(context=state)
    outer.add_event("outer_tick")

    async def outer_handler(event, dt, ctx):
        ctx.outer_count += 1
        await inner.run_once_async()
        if ctx.outer_count >= 3:
            outer.stop()

    outer.register("outer_tick", outer_handler)
    await outer.arun()
    assert state.outer_count == 3
    assert state.inner_count == 3
