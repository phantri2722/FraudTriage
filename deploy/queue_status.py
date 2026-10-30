"""Inspect durable work, retry and dead-letter queues without printing credentials."""

import json

from app.core.broker import DELAYS, ROUTES, connect

connection, channel = connect()
try:
    result = {}
    for queue in ROUTES:
        for name in [queue, f"{queue}.dead", *[f"{queue}.retry.{d}" for d in DELAYS]]:
            status = channel.queue_declare(name, passive=True).method
            result[name] = {"ready": status.message_count, "consumers": status.consumer_count}
    print(json.dumps(result, indent=2))
finally:
    connection.close()
