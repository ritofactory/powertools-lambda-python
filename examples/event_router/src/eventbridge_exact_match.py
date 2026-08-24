from typing import Any

from aws_lambda_powertools.event_router import EventBridgeRouter
from aws_lambda_powertools.utilities.data_classes import EventBridgeEvent
from aws_lambda_powertools.utilities.typing import LambdaContext

app = EventBridgeRouter()


@app.route(source="order.service", detail_type="OrderCreated")
def handle_order_created(event: EventBridgeEvent) -> dict[str, Any]:
    return {"order_id": event.detail["order_id"], "handled": True}


def lambda_handler(event: dict[str, Any], context: LambdaContext) -> Any:
    return app.resolve(event, context)
