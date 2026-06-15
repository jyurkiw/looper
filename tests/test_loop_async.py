import pytest
import pytest_asyncio
from looper import Looper


@pytest.mark.asyncio
async def test_async_handler_awaited():
    loop = Looper(context=None)
    loop.add_event("tick")
    called: list[bool] = []

    async def async_handler(event, dt, ctx):
        called.append(True)

    loop.register("tick", async_handler)
    await loop.run_once_async()
    assert called == [True]


@pytest.mark.asyncio
async def test_mixed_sync_and_async_handlers():
    loop = Looper(context=None)
    loop.add_event("tick")
    order: list[str] = []

    def sync_handler(event, dt, ctx):
        order.append("sync")

    async def async_handler(event, dt, ctx):
        order.append("async")

    loop.register("tick", sync_handler)
    loop.register("tick", async_handler)
    await loop.run_once_async()
    assert order == ["sync", "async"]


@pytest.mark.asyncio
async def test_arun_stops():
    class State:
        count = 0

    state = State()
    loop = Looper(context=state)
    loop.add_event("tick")

    def handler(event, dt, ctx):
        ctx.count += 1
        if ctx.count >= 3:
            loop.stop()

    loop.register("tick", handler)
    await loop.arun()
    assert state.count == 3


@pytest.mark.asyncio
async def test_async_dt_is_int_nonnegative():
    loop = Looper(context=None)
    loop.add_event("tick")
    dts: list[int] = []

    async def handler(event, dt, ctx):
        dts.append(dt)

    loop.register("tick", handler)
    await loop.run_once_async()
    await loop.run_once_async()
    assert all(isinstance(d, int) for d in dts)
    assert all(d >= 0 for d in dts)
