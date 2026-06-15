import pytest
from looper import Looper


def test_add_event_duplicate_raises():
    loop = Looper(context=None)
    loop.add_event("update")
    with pytest.raises(ValueError, match="update"):
        loop.add_event("update")


def test_register_unknown_event_raises():
    loop = Looper(context=None)
    with pytest.raises(KeyError, match="update"):
        loop.register("update", lambda *a: None)


def test_unregister_removes_handler():
    loop = Looper(context=None)
    loop.add_event("update")
    calls: list[str] = []
    handler = lambda event, dt, ctx: calls.append(event)
    loop.register("update", handler)
    loop.unregister("update", handler)
    loop.run_once()
    assert calls == []


def test_unregister_unknown_handler_raises():
    loop = Looper(context=None)
    loop.add_event("update")
    with pytest.raises(ValueError):
        loop.unregister("update", lambda *a: None)


def test_multiple_handlers_called_in_order():
    loop = Looper(context=None)
    loop.add_event("tick")
    order: list[int] = []
    loop.register("tick", lambda *a: order.append(1))
    loop.register("tick", lambda *a: order.append(2))
    loop.register("tick", lambda *a: order.append(3))
    loop.run_once()
    assert order == [1, 2, 3]


def test_add_event_creates_before_and_after():
    loop = Looper(context=None)
    loop.add_event("update")
    assert [e.name for e in loop._events] == ["before_update", "update", "after_update"]


def test_add_event_add_before_false():
    loop = Looper(context=None)
    loop.add_event("update", add_before=False)
    assert [e.name for e in loop._events] == ["update", "after_update"]


def test_add_event_add_after_false():
    loop = Looper(context=None)
    loop.add_event("update", add_after=False)
    assert [e.name for e in loop._events] == ["before_update", "update"]


def test_add_event_no_bookends():
    loop = Looper(context=None)
    loop.add_event("update", add_before=False, add_after=False)
    assert [e.name for e in loop._events] == ["update"]


def test_before_after_dispatch_order():
    loop = Looper(context=None)
    loop.add_event("update")
    fired: list[str] = []
    for name in ("before_update", "update", "after_update"):
        loop.register(name, lambda event, dt, ctx: fired.append(event))
    loop.run_once()
    assert fired == ["before_update", "update", "after_update"]


def test_payload_forwarded_to_handler():
    loop = Looper(context=None)
    loop.add_event("tick")
    received: list[dict] = []
    def handler(event, dt, ctx, **payload):
        received.append(payload)
    loop.register("tick", handler, speed=42, gravity=9.8)
    loop.run_once()
    assert received == [{"speed": 42, "gravity": 9.8}]
