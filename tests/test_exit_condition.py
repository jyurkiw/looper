import pytest
from looper import Looper


def test_exit_value_name_and_exit_test_func_conflict():
    with pytest.raises(ValueError, match="exit_value_name"):
        Looper(context=None, exit_value_name="x", exit_test_func=lambda ctx: False)


def test_exit_value_name_stops_run():
    class State:
        count = 0
        should_exit = False

    state = State()
    loop = Looper(context=state, exit_value_name="should_exit")
    loop.add_event("tick", add_before=False, add_after=False)

    def handler(event, dt, ctx):
        ctx.count += 1
        if ctx.count == 3:
            ctx.should_exit = True

    loop.register("tick", handler)
    loop.run()
    assert state.count == 3


def test_exit_test_func_stops_run():
    class State:
        count = 0

    state = State()
    loop = Looper(context=state, exit_test_func=lambda ctx: ctx.count >= 3)
    loop.add_event("tick", add_before=False, add_after=False)
    loop.register("tick", lambda event, dt, ctx: setattr(ctx, "count", ctx.count + 1))
    loop.run()
    assert state.count == 3


def test_run_once_skips_dispatch_when_exit_true():
    class State:
        should_exit = True

    state = State()
    loop = Looper(context=state, exit_value_name="should_exit")
    loop.add_event("tick", add_before=False, add_after=False)
    calls: list[bool] = []
    loop.register("tick", lambda event, dt, ctx: calls.append(True))
    loop.run_once()
    assert calls == []


def test_run_once_dispatches_when_exit_false():
    class State:
        should_exit = False

    state = State()
    loop = Looper(context=state, exit_value_name="should_exit")
    loop.add_event("tick", add_before=False, add_after=False)
    calls: list[bool] = []
    loop.register("tick", lambda event, dt, ctx: calls.append(True))
    loop.run_once()
    assert calls == [True]


def test_sync_run_raises_for_async_exit_test_func():
    async def exit_test(ctx):
        return False

    loop = Looper(context=None, exit_test_func=exit_test)
    loop.add_event("tick", add_before=False, add_after=False)
    with pytest.raises(TypeError, match="coroutine"):
        loop.run_once()


@pytest.mark.asyncio
async def test_arun_stops_with_sync_exit_test_func():
    class State:
        count = 0

    state = State()
    loop = Looper(context=state, exit_test_func=lambda ctx: ctx.count >= 3)
    loop.add_event("tick", add_before=False, add_after=False)

    async def handler(event, dt, ctx):
        ctx.count += 1

    loop.register("tick", handler)
    await loop.arun()
    assert state.count == 3


@pytest.mark.asyncio
async def test_arun_stops_with_async_exit_test_func():
    class State:
        count = 0

    state = State()

    async def exit_test(ctx):
        return ctx.count >= 2

    loop = Looper(context=state, exit_test_func=exit_test)
    loop.add_event("tick", add_before=False, add_after=False)
    loop.register("tick", lambda event, dt, ctx: setattr(ctx, "count", ctx.count + 1))
    await loop.arun()
    assert state.count == 2
