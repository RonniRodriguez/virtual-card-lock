from datetime import date

from virtual_card_auto_lock.models import LockReason, PolicyEvaluation, ProgramPolicies, VirtualCard
from virtual_card_auto_lock.policies.base import LockPolicy


class OverdraftPolicy(LockPolicy):
    def evaluate(
        self,
        card: VirtualCard,
        policies: ProgramPolicies,
        *,
        as_of: date,
    ) -> PolicyEvaluation:
        if not policies.lock_on_overdraft:
            return PolicyEvaluation(should_lock=False)

        threshold = -policies.overdraft_grace_amount
        if card.available_balance < threshold:
            return PolicyEvaluation(
                should_lock=True,
                reason=LockReason.OVERDRAFT,
                detail=(
                    f"Available balance {card.available_balance} below threshold {threshold}"
                ),
            )
        return PolicyEvaluation(should_lock=False)
