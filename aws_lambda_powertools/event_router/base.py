"""Event-source-independent routing primitives."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Generic, TypeVar

from aws_lambda_powertools.event_router.exceptions import (
    EventRouterNotFoundError,
    EventRouterRegistrationError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from aws_lambda_powertools.utilities.typing import LambdaContext

EventT = TypeVar("EventT")
Handler = Callable[[EventT], Any]


@dataclass(frozen=True)
class _Route(Generic[EventT]):
    matchers: Mapping[str, str]
    handler: Handler[EventT]
    registration_order: int


class BaseEventRouter(ABC, Generic[EventT]):
    """Shared exact-match registration and dispatch for event-source routers.

    Concrete routers validate their event shape, extract route fields, and wrap
    the raw event in an Event Source Data Class.
    """

    def __init__(self) -> None:
        self._routes: list[_Route[EventT]] = []

    def _register_route(self, matchers: Mapping[str, str]) -> Callable[[Handler[EventT]], Handler[EventT]]:
        if not matchers:
            raise EventRouterRegistrationError("A route must define at least one matcher")
        if any(not isinstance(value, str) for value in matchers.values()):
            raise EventRouterRegistrationError("Route matcher values must be strings")

        def register(handler: Handler[EventT]) -> Handler[EventT]:
            if any(route.matchers == matchers for route in self._routes):
                raise EventRouterRegistrationError(f"A route with matchers {dict(matchers)!r} is already registered")
            self._routes.append(_Route(dict(matchers), handler, len(self._routes)))
            return handler

        return register

    def resolve(self, event: Any, context: LambdaContext | None = None) -> Any:
        """Route an event to one handler and return the handler result.

        Parameters
        ----------
        event:
            Raw Lambda event.
        context:
            Lambda context. Reserved for router integrations; handlers in this
            experimental slice receive only the typed event.

        Returns
        -------
        Any
            The matched handler's unmodified return value.

        Raises
        ------
        EventRouterNotFoundError
            If no registered route exactly matches the extracted event fields.
        """
        del context
        self._validate_event_shape(event)
        fields = self._extract_fields(event)
        matching_routes = [
            route for route in self._routes if all(fields.get(name) == value for name, value in route.matchers.items())
        ]
        if not matching_routes:
            attempted = [dict(route.matchers) for route in self._routes]
            raise EventRouterNotFoundError(
                f"No route matched extracted fields {dict(fields)!r}; attempted routes: {attempted!r}",
            )

        # More constrained exact routes win; registration order is the stable tie-breaker.
        route = min(matching_routes, key=lambda candidate: (-len(candidate.matchers), candidate.registration_order))
        return route.handler(self._wrap_event(event))

    @abstractmethod
    def _validate_event_shape(self, event: Any) -> None:
        """Raise when the raw event does not match the concrete source."""

    @abstractmethod
    def _extract_fields(self, event: Any) -> Mapping[str, str]:
        """Extract fields available to exact-match routes."""

    @abstractmethod
    def _wrap_event(self, event: Any) -> EventT:
        """Wrap the raw event in the source-specific data class."""
