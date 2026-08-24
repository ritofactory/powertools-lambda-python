"""Exact-match routing for Amazon EventBridge events."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from aws_lambda_powertools.event_router.base import BaseEventRouter
from aws_lambda_powertools.event_router.exceptions import EventRouterRegistrationError, EventShapeMismatchError
from aws_lambda_powertools.utilities.data_classes import EventBridgeEvent

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any

    from aws_lambda_powertools.event_router.base import Handler


class EventBridgeRouter(BaseEventRouter[EventBridgeEvent]):
    """Route EventBridge events by exact ``source`` and ``detail-type`` values.

    Examples
    --------
    **Route an order event**

        >>> from aws_lambda_powertools.event_router import EventBridgeRouter
        >>> app = EventBridgeRouter()
        >>> @app.route(source="order.service", detail_type="OrderCreated")
        ... def created(event):
        ...     return event.detail["order_id"]
    """

    def route(
        self,
        *,
        source: str | None = None,
        detail_type: str | None = None,
    ) -> Callable[[Handler[EventBridgeEvent]], Handler[EventBridgeEvent]]:
        """Register a handler using exact EventBridge field matches.

        At least one matcher is required. When multiple routes match, the route
        with the most specified fields wins; equally specific routes use first
        registration as a stable tie-breaker.
        """
        matchers = {}
        if source is not None:
            matchers["source"] = source
        if detail_type is not None:
            matchers["detail_type"] = detail_type
        if not matchers:
            raise EventRouterRegistrationError("EventBridge routes require source and/or detail_type")
        return self._register_route(matchers)

    def _validate_event_shape(self, event: Any) -> None:
        if not isinstance(event, dict):
            raise EventShapeMismatchError("EventBridge event must be a dictionary")

        missing = [field for field in ("source", "detail-type", "detail") if field not in event]
        if missing:
            raise EventShapeMismatchError(f"EventBridge event is missing required fields: {', '.join(missing)}")
        if not isinstance(event["source"], str) or not isinstance(event["detail-type"], str):
            raise EventShapeMismatchError("EventBridge source and detail-type must be strings")
        if not isinstance(event["detail"], Mapping):
            raise EventShapeMismatchError("EventBridge detail must be an object")

    def _extract_fields(self, event: Any) -> Mapping[str, str]:
        return {"source": event["source"], "detail_type": event["detail-type"]}

    def _wrap_event(self, event: Any) -> EventBridgeEvent:
        return EventBridgeEvent(event)
