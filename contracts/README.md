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

## Required transaction context

The updated code requires all fields below in `POST /transactions` and the
`transaction.accepted` transaction snapshot. This documents the code contract,
not a deployment or a new measured result.

| Fields | Meaning / constraint |
| --- | --- |
| `transaction_id` | Stable source idempotency key |
| `trans_date_trans_time` | Naive source-local transaction timestamp |
| `amt`, `category` | Amount and source category |
| `lat`, `long`, `merch_lat`, `merch_long` | Customer and merchant coordinates |
| `account_token` | Stable account pseudonym; never raw `cc_num` |
| `merchant_token`, `city_token` | Stable merchant and city pseudonyms |
| `gender` | `M` or `F` |
| `state`, `job` | Source state and occupation |
| `dob` | ISO date, e.g. `1985-06-15` |
| `city_pop` | Nonnegative integer |

For example, a synthetic request (all identity/context values are fictional):

```json
{
  "transaction_id": "demo-run1-001",
  "trans_date_trans_time": "2020-06-22T02:00:00",
  "amt": 950,
  "category": "shopping_net",
  "lat": 10,
  "long": 106,
  "merch_lat": 11,
  "merch_long": 107,
  "account_token": "demo-account-run1",
  "merchant_token": "demo-merchant",
  "city_token": "demo-city",
  "gender": "F",
  "state": "CA",
  "job": "Engineer",
  "dob": "1985-06-15",
  "city_pop": 100000
}
```

Scoring uses one CatBoost model with 59 causal features. Account history is
persisted by scoring; features use only preceding transactions in the deterministic
per-account order `(trans_date_trans_time, transaction_id)`. Compare timestamps
first, then transaction IDs lexicographically to break ties. `transaction_id` is
an ordering/idempotency key only, never an ML input feature.
The causal feature set replaces the public model's `zip` feature with
`has_history`; no postal/ZIP input is required. Full-data causal model metrics
are recorded separately in `docs/ml-evaluation.md`; earlier measured tables describe
their original artifacts only.
A distinct transaction at the same timestamp is allowed when its ID is
lexicographically later than the persisted ID. An arriving key earlier than or
equal to the account's persisted `(trans_date_trans_time, transaction_id)` key
receives an explicit `unscored` fallback, never Low, and must not advance or
corrupt history. Exact ID/payload retries remain
idempotent. Arrival order and broker order alone do not guarantee chronological
scoring across workers.

Keep pseudonyms stable within a source history. Start independent synthetic runs
with fresh account pseudonyms and advance timestamps within each run. The browser
does this on every submit, including repeated demos with unchanged form values;
smoke/fault checks isolate their synthetic accounts as well.
