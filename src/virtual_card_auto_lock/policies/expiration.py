from datetime import date, timedelta

from virtual_card_auto_lock.models import LockReason, PolicyEvaluation, ProgramPolicies, VirtualCard
from virtual_card_auto_lock.policies.base import LockPolicy


class ExpirationPolicy(LockPolicy):
    def evaluate(
        self,
        card: VirtualCard,
        policies: ProgramPolicies,
        *,
        as_of: date,
    ) -> PolicyEvaluation:
        if not policies.lock_on_expiration:
            return PolicyEvaluation(should_lock=False)

        effective_expiry = card.expiration_date + timedelta(days=policies.expiration_grace_days)
        if as_of > effective_expiry:
            return PolicyEvaluation(
                should_lock=True,
                reason=LockReason.EXPIRED,
                detail=(
                    f"Card expired on {card.expiration_date.isoformat()}"
                    + (
                        f" (grace: {policies.expiration_grace_days}d)"
                        if policies.expiration_grace_days
                        else ""
                    )
                ),
            )
        return PolicyEvaluation(should_lock=False)
