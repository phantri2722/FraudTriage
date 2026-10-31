# Wire contracts v1

The executable envelope schema is `app.core.events.Event`. Every envelope has an
event ID, type, schema version, UTC occurrence time, transaction ID, correlation
ID, causation ID and payload. Unknown schemas/types are quarantined in the
consumer's durable `.dead` queue. Publisher confirms precede outbox publication;
database commit (business result + inbox + next outbox) precedes consumer ACK.

| Event | Producer | Consumer | Payload |
| --- | --- | --- | --- |
| transaction.accepted | ingestion | scoring | transaction, accepted_at |
| scoring.completed / scoring.failed | scoring | ingestion + cases via independent queues | result + transaction + run_id |
| brief.requested | cases | copilot | minimized evidence |
| brief.completed / brief.failed | copilot | cases via RabbitMQ | brief, citations, evidence/model/prompt versions or error |

Transaction IDs are stable source idempotency keys, restricted to URL-safe
letters, digits, dot, underscore and hyphen. A retry cannot change its payload.
Ground truth labels are forbidden in transaction inputs. Sparkov transaction
timestamps remain naive source-local values and are never confused with UTC
event timestamps. `run_id` identifies the original scoring request; retry retains
it. A future explicit rescore API must assign a new run ID and version policy.

All listed events travel through RabbitMQ. Each service owns its schema-local
outbox/inbox; ingestion and cases consume the same scoring event independently.
