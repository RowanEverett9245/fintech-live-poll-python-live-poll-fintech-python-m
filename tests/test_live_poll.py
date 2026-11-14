import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from live_poll import PaymentEvent, action_for_payment


def test_large_payment_stays_in_manual_review_when_poll_is_not_clear() -> None:
    payment = PaymentEvent("pay_42", 150_000, "USD", "acct_7")

    assert action_for_payment(payment, approval_votes=2, total_votes=5) == "manual_review"


def test_small_payment_needs_a_majority() -> None:
    payment = PaymentEvent("pay_43", 4_500, "USD", "acct_7")

    assert action_for_payment(payment, approval_votes=2, total_votes=5) == "hold_for_vote"
    assert action_for_payment(payment, approval_votes=3, total_votes=5) == "approved"
