class EventRouterError(Exception):
    """Base exception for the experimental event router."""


class EventRouterNotFoundError(EventRouterError):
    """Raised when an event does not match a registered route."""


class EventShapeMismatchError(EventRouterError):
    """Raised when an event does not have the shape expected by a router."""


class EventRouterRegistrationError(EventRouterError):
    """Raised when an event route cannot be registered."""
