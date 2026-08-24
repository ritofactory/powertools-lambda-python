from __future__ import annotations

from typing import Any

import pytest

from aws_lambda_powertools.event_router import (
    EventBridgeRouter,
    EventRouterNotFoundError,
    EventRouterRegistrationError,
    EventShapeMismatchError,
)
from aws_lambda_powertools.utilities.data_classes import EventBridgeEvent


def event(source: str = "order.service", detail_type: str = "OrderCreated") -> dict[str, Any]:
    return {"source": source, "detail-type": detail_type, "detail": {"order_id": "123"}}


def test_dispatches_exact_match_and_propagates_handler_result():
    router = EventBridgeRouter()
    received: list[EventBridgeEvent] = []

    @router.route(source="order.service", detail_type="OrderCreated")
    def handle(created_event: EventBridgeEvent) -> str:
        received.append(created_event)
        return created_event.detail["order_id"]

    assert router.resolve(event(), None) == "123"
    assert len(received) == 1
    assert isinstance(received[0], EventBridgeEvent)


def test_more_specific_route_wins_regardless_of_registration_order():
    router = EventBridgeRouter()

    @router.route(source="order.service")
    def broad(_: EventBridgeEvent) -> str:
        return "broad"

    @router.route(source="order.service", detail_type="OrderCreated")
    def specific(_: EventBridgeEvent) -> str:
        return "specific"

    assert router.resolve(event()) == "specific"


def test_no_exact_match_raises_with_diagnostics_and_does_not_call_handler():
    router = EventBridgeRouter()
    called = False

    @router.route(detail_type="OrderCreated")
    def handle(_: EventBridgeEvent) -> None:
        nonlocal called
        called = True

    with pytest.raises(EventRouterNotFoundError, match="OrderCreated"):
        router.resolve(event(detail_type="ordercreated"))

    assert called is False


@pytest.mark.parametrize(
    "malformed",
    [
        None,
        [],
        {},
        {"source": "order.service", "detail-type": "OrderCreated"},
        {"source": 1, "detail-type": "OrderCreated", "detail": {}},
        {"source": "order.service", "detail-type": "OrderCreated", "detail": "invalid"},
    ],
)
def test_malformed_event_raises_shape_mismatch(malformed: Any):
    with pytest.raises(EventShapeMismatchError):
        EventBridgeRouter().resolve(malformed)


def test_handler_exception_propagates():
    router = EventBridgeRouter()

    @router.route(source="order.service")
    def handle(_: EventBridgeEvent) -> None:
        raise RuntimeError("handler failed")

    with pytest.raises(RuntimeError, match="handler failed"):
        router.resolve(event())


def test_duplicate_registration_is_rejected():
    router = EventBridgeRouter()
    router.route(source="order.service")(lambda _: None)

    with pytest.raises(EventRouterRegistrationError, match="already registered"):
        router.route(source="order.service")(lambda _: None)


def test_route_requires_a_matcher():
    with pytest.raises(EventRouterRegistrationError, match="require"):
        EventBridgeRouter().route()
