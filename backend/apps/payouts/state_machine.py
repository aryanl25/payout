from apps.common.exceptions import InvalidPayoutTransition
from apps.payouts.models import PayoutStatus

ALLOWED_TRANSITIONS = {
    PayoutStatus.PENDING: {PayoutStatus.PROCESSING},
    PayoutStatus.PROCESSING: {PayoutStatus.COMPLETED, PayoutStatus.FAILED},
    PayoutStatus.COMPLETED: set(),
    PayoutStatus.FAILED: set(),
}


def ensure_transition(current_status: str, target_status: str) -> None:
    if current_status == target_status:
        return
    if target_status not in ALLOWED_TRANSITIONS.get(current_status, set()):
        raise InvalidPayoutTransition(
            f"Cannot transition payout from {current_status} to {target_status}."
        )
