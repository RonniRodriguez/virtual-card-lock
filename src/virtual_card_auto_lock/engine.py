from datetime import UTC, date, datetime
from uuid import UUID

from virtual_card_auto_lock.models import CardStatus, LockEvent, PolicyEvaluation, ProgramPolicies, VirtualCard
from virtual_card_auto_lock.policies import DEFAULT_POLICIES, LockPolicy
from virtual_card_auto_lock.stores.protocol import CardStore


class PolicyEngine:
    """Evaluates all configured lock policies and applies locks when triggered."""

    def __init__(
        self,
        store: CardStore,
        policies: list[LockPolicy] | None = None,
    ) -> None:
        self._store = store
        self._policies = policies or DEFAULT_POLICIES

    def evaluate_card(
        self,
        card: VirtualCard,
        program: ProgramPolicies,
        *,
        as_of: date | None = None,
    ) -> PolicyEvaluation:
        today = as_of or date.today()
        for policy in self._policies:
            result = policy.evaluate(card, program, as_of=today)
            if result.should_lock:
                return result
        return PolicyEvaluation(should_lock=False)

    def evaluate_and_lock(
        self,
        card_id: UUID,
        *,
        as_of: date | None = None,
    ) -> tuple[VirtualCard, PolicyEvaluation | None]:
        card = self._store.get_card(card_id)
        if card is None:
            raise KeyError(f"Card {card_id} not found")

        program = self._store.get_program(card.program_id)
        if program is None:
            raise KeyError(f"Program {card.program_id} not found")

        if card.status != CardStatus.ACTIVE:
            return card, None

        evaluation = self.evaluate_card(card, program, as_of=as_of)
        if not evaluation.should_lock or evaluation.reason is None:
            return card, evaluation

        locked = self._apply_lock(card, evaluation)
        return locked, evaluation

    def run_batch(
        self,
        *,
        program_id: UUID | None = None,
        as_of: date | None = None,
    ) -> list[tuple[VirtualCard, PolicyEvaluation]]:
        results: list[tuple[VirtualCard, PolicyEvaluation]] = []
        for card in self._store.list_cards(program_id=program_id):
            if card.status != CardStatus.ACTIVE:
                continue
            locked, evaluation = self.evaluate_and_lock(card.id, as_of=as_of)
            if evaluation and evaluation.should_lock:
                results.append((locked, evaluation))
        return results

    def apply_lock(self, card: VirtualCard, evaluation: PolicyEvaluation) -> VirtualCard:
        return self._apply_lock(card, evaluation)

    def _apply_lock(self, card: VirtualCard, evaluation: PolicyEvaluation) -> VirtualCard:
        previous = card.status
        updated = card.model_copy(
            update={
                "status": CardStatus.LOCKED,
                "lock_reason": evaluation.reason,
                "locked_at": datetime.now(UTC),
            }
        )
        self._store.save_card(updated)
        self._store.append_lock_event(
            LockEvent(
                card_id=updated.id,
                program_id=updated.program_id,
                reason=evaluation.reason,  # type: ignore[arg-type]
                detail=evaluation.detail,
                previous_status=previous,
            )
        )
        return updated
