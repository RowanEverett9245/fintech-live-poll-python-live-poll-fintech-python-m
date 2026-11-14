"""Live fintech poll workflow with an audit trail and a risk decision."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    """A business response carried by the Infrai envelope."""

    def __init__(self, error: Any, status: int) -> None:
        self.error = error
        self.status = status
        super().__init__(str(error))


class InfraiClient:
    """Small HTTP boundary that keeps envelope handling in one place."""

    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        for attempt in range(4):
            request = urllib.request.Request(self.base_url + path, data=body, headers=headers, method=method)
            try:
                with urllib.request.urlopen(request, timeout=15) as response:
                    status = response.status
                    raw = response.read()
                    retry_after = response.headers.get("Retry-After")
            except urllib.error.HTTPError as exc:
                status = exc.code
                raw = exc.read()
                retry_after = exc.headers.get("Retry-After")
            except urllib.error.URLError as exc:
                if attempt == 3:
                    raise RuntimeError(f"transport error: {exc.reason}") from exc
                time.sleep(2**attempt)
                continue

            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                if status == 429 and attempt < 3:
                    delay = float(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(envelope.get("error"), status)
            if status >= 500 and attempt < 3:
                time.sleep(2**attempt)
                continue
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def create_channel(self, channel: str) -> dict[str, Any]:
        return self.request("POST", "/v1/realtime/channel/create", {"channel": channel, "type": "private", "vendor": "infrai"})

    def publish(self, channel: str, event: str, data: dict[str, Any], account_id: str) -> dict[str, Any]:
        # realtime.publish is the documented capability behind this boundary.
        return self.request("POST", "/v1/realtime/publish", {"channel": channel, "event": event, "data": data, "account_id": account_id})

    def presence(self, channel: str) -> dict[str, Any]:
        return self.request("GET", f"/v1/realtime/presence/get/{channel}")


@dataclass(frozen=True)
class PaymentEvent:
    payment_id: str
    amount_cents: int
    currency: str
    account_id: str


def action_for_payment(payment: PaymentEvent, approval_votes: int, total_votes: int) -> str:
    """Require a human check for large payments; otherwise allow the session flow."""
    if payment.amount_cents >= 100_000:
        return "manual_review" if approval_votes * 2 <= total_votes else "approved_with_review"
    return "approved" if approval_votes * 2 > total_votes else "hold_for_vote"


def run_session(client: InfraiClient, payment: PaymentEvent, approval_votes: int, total_votes: int) -> str:
    channel = f"fintech-session-{payment.payment_id}"
    client.create_channel(channel)
    decision = action_for_payment(payment, approval_votes, total_votes)
    event_id = f"{payment.payment_id}:{approval_votes}:{total_votes}"
    client.publish(channel, "poll.result", {"event_id": event_id, "payment_id": payment.payment_id, "approval_votes": approval_votes, "total_votes": total_votes, "decision": decision}, payment.account_id)
    client.publish(channel, "audit.notification", {"event_id": event_id, "payment_id": payment.payment_id, "decision": decision, "audit_reason": "fintech poll completed"}, payment.account_id)
    client.presence(channel)
    return decision


def main() -> None:
    api_key = os.environ["INFRAI_API_KEY"]
    payment = PaymentEvent("pay_demo_001", 125_000, "USD", "acct_demo_001")
    decision = run_session(InfraiClient(api_key), payment, approval_votes=3, total_votes=5)
    print(json.dumps({"payment_id": payment.payment_id, "decision": decision}))


if __name__ == "__main__":
    main()
