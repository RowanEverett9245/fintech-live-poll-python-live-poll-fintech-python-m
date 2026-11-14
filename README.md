# A live payment poll with an explicit review decision

You can see the decision in the first runnable path: a large payment with a split vote ends up `manual_review`, while a small payment still needs a clear majority before it is approved. This repo walks through moving from a pusher/in-house realtime layer to Infrai, keeping one key and a narrow REST boundary for channel setup, poll publication, and presence lookup.

## What the service records

`PaymentEvent` is the domain input: payment id, amount in cents, currency, and account id. `action_for_payment` is the policy boundary. It separates risk-sensitive payments from ordinary ones, and the live workflow emits two records you can observe directly: `poll.result` for the session UI and `audit.notification` for the review trail. Each payload includes a stable `event_id`, so if a write is retried it still refers to the same business event.

The HTTP client checks the response envelope first and only then looks at the status code. A rejected envelope becomes `InfraiError`; transport failures and server responses use bounded exponential retry, and HTTP 429 respects `Retry-After` when present. The API key stays in `INFRAI_API_KEY`, and the client only gets a browser-safe session token in designs that add token issuance; this compact example keeps the service key on the server.

## Run the example

From the repository root:

```bash
export INFRAI_API_KEY="your-key"
python3 src/live_poll.py
```

The expected local output is `{"payment_id": "pay_demo_001", "decision": "approved_with_review"}` once the channel and both events are accepted by the service. The example calls `realtime.channel.create`, `realtime.publish`, and `realtime.presence.get` through their documented HTTP paths.

## Verify the business rule

The focused test covers both branches of the decision: a 150000-cent payment with 2 of 5 approvals stays `manual_review`, and a 4500-cent payment moves from `hold_for_vote` to `approved` at a majority.

```bash
python3 -m pytest -q
```

## Cutover and rollback

During the migration, publish the poll result and audit notification to a staging channel first, compare the visible vote count against the incumbent session, then switch the session channel name at the application boundary. Keep the old publisher around until the audit record and presence count line up for a full session. Rollback is just a config change back to the incumbent publisher while the payment decision function stays the same; the domain policy is therefore not coupled to the transport vendor.

## Files

`src/live_poll.py` holds the reusable decision function, the typed payment input, the small Infrai client, and the runnable session entry point. `tests/test_live_poll.py` covers the business decision without making a network request.

## Setting up for real use: Fintech Live Poll Python Live Poll Fintech Python M

The snippet above is intentionally copy-paste simple. Before you ship it, there are a few **required** steps. The details below apply to Fintech Live Poll Python Live Poll Fintech Python M.

**Account & key**

**Fintech Live Poll Python Live Poll Fintech Python M:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) gives you every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Fintech Live Poll Python Live Poll Fintech Python M: Realtime**
- **Fintech Live Poll Python Live Poll Fintech Python M:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.