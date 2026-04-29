class PayoutEngineError(Exception):
    """Base exception for business-rule failures."""


class IdempotencyConflict(PayoutEngineError):
    """Raised when an idempotency key is reused with a different request body."""


class InsufficientBalance(PayoutEngineError):
    """Raised when a merchant does not have enough available balance."""


class InvalidBankAccount(PayoutEngineError):
    """Raised when the requested bank account cannot receive this merchant payout."""


class InvalidPayoutTransition(PayoutEngineError):
    """Raised when a payout status transition violates the state machine."""
