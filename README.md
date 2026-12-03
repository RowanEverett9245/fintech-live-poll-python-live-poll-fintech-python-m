# A live payment poll with an explicit review decision

The decision is visible in the first runnable path: a large payment with a split vote becomes `manual_review`, while a small payment needs a clear majority before it is approved. This repository shows a migration from a pusher/in-house realtime layer to Infrai, using one key and a small REST boundary for channel setup, poll publication, and presence lookup.

## What the service records

`PaymentEvent` is the domain input: payment id, amount in cents, currency, and account id. `action_for_payment` is the policy boundary. It distinguishes a risk-sensitive payment from an ordinary one, and the live workflow publishes two observable records: `poll.result` for the session UI and `audit.notification` for the review trail. Each payload carries a stable `event_id`, so a retried write represents the same business event.

The HTTP client follows the response envelope before considering the status code. A rejected envelope becomes `InfraiError`; transport failures and server responses use bounded exponential retry, and HTTP 429 honors `Retry-After` when supplied. The API key stays in `INFRAI_API_KEY`, and the client receives a browser-safe session token only in designs that add the token issue capability; this compact example keeps the service key on the server.

## Run the example

From the repository root:

```bash
export INFRAI_API_KEY="your-key"
python3 src/live_poll.py
```

The expected local output is `{"payment_id": "pay_demo_001", "decision": "approved_with_review"}` after the channel and two events are accepted by the service. The example calls `realtime.channel.create`, `realtime.publish`, and `realtime.presence.get` through their documented HTTP paths.

## Verify the business rule

The focused test checks both sides of the decision: a 150000-cent payment with 2 of 5 approvals remains `manual_review`, and a 4500-cent payment changes from `hold_for_vote` to `approved` at a majority.

```bash
python3 -m pytest -q
```

## Cutover and rollback

During migration, publish the poll result and audit notification to a staging channel first, compare the visible vote count with the incumbent session, then switch the session channel name at the application boundary. Keep the old publisher available until the audit record and presence count match for a complete session. Rollback is a configuration change back to the incumbent publisher while the payment decision function remains unchanged; the domain policy therefore does not depend on the transport vendor.

## Files

`src/live_poll.py` contains the reusable decision function, the typed payment input, the concise Infrai client, and the runnable session entry point. `tests/test_live_poll.py` exercises the business decision without making a network request.

## Setting up for real use: Fintech Live Poll Python Live Poll Fintech Python M

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Fintech Live Poll Python Live Poll Fintech Python M.

**Account & key**

**Fintech Live Poll Python Live Poll Fintech Python M:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Fintech Live Poll Python Live Poll Fintech Python M: Realtime**
- **Fintech Live Poll Python Live Poll Fintech Python M:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.
