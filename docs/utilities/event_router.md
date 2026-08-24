---
title: Event Router (experimental)
description: Exact-match routing for asynchronous events
---

# Event Router

!!! warning "Experimental RFC slice"
    Event Router is an experimental, incomplete implementation of [RFC #8287](https://github.com/aws-powertools/powertools-lambda-python/issues/8287). Its API may change. This slice supports only exact matching for EventBridge events.

Event Router dispatches asynchronous Lambda events by content without adding HTTP request or response semantics. `EventBridgeRouter` wraps matched events in the existing `EventBridgeEvent` data class, so it has no additional dependency.

## Getting started

Register handlers with one or both EventBridge fields. A handler receives the typed event, and its return value is propagated by `resolve`.

```python
--8<-- "examples/event_router/src/eventbridge_exact_match.py"
```

Matching is case-sensitive and exact. When multiple routes match, the route with more fields wins. Registration order breaks ties deterministically. Registering the same matcher set twice raises `EventRouterRegistrationError`.

## Error behavior

`resolve` fails explicitly:

* `EventShapeMismatchError` means the input is not an EventBridge object with string `source` and `detail-type` fields and an object `detail` field.
* `EventRouterNotFoundError` means the event is valid but no route matches. Its message includes extracted fields and attempted routes.
* Exceptions and return values from a matched handler pass through unchanged.

## Deferred RFC scope

This vertical slice intentionally does **not** implement:

* glob or regular-expression matching
* S3, SQS, SNS, DynamoDB Streams, or Kinesis routers
* default/fallback handlers
* Pydantic model validation
* async handler execution
* nested EventBridge `detail` matching
* Batch Processor composition or per-record routing
* router composition and debug logging

Batch failure handling, retries, event transformation, and idempotency remain outside the router as proposed by the RFC.
