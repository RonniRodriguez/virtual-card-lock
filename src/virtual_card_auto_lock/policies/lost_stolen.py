from datetime import date

from virtual_card_auto_lock.models import LockReason, PolicyEvaluation, ProgramPolicies, VirtualCard
from virtual_card_auto_lock.policies.base import LockPolicy


class LostStolenPolicy(LockPolicy):
    def evaluate(
        self,
        card: VirtualCard,
        policies: ProgramPolicies,
        *,
        as_of: date,
    ) -> PolicyEvaluation:
        if not policies.lock_on_lost_or_stolen:
            return PolicyEvaluation(should_lock=False)

        if card.reported_stolen:
            return PolicyEvaluation(
                should_lock=True,
                reason=LockReason.REPORTED_STOLEN,
                detail="Card reported stolen by cardholder",
            )
        if card.reported_lost:
            return PolicyEvaluation(
                should_lock=True,
                reason=LockReason.REPORTED_LOST,
                detail="Card reported lost by cardholder",
            )
        return PolicyEvaluation(should_lock=False)
