from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from virtual_card_auto_lock.engine import PolicyEngine
from virtual_card_auto_lock.models import (
    CardStatus,
    CreateCardRequest,
    LockReason,
    OnboardProgramRequest,
    ProgramPolicies,
    ReportLostRequest,
    UpdatePoliciesRequest,
    VirtualCard,
)
from virtual_card_auto_lock.stores.protocol import CardStore


class CardService:
    def __init__(self, store: CardStore, engine: PolicyEngine) -> None:
        self._store = store
        self._engine = engine

    def create_card(self, request: CreateCardRequest) -> VirtualCard:
        program = self._store.get_program(request.program_id)
        if program is None:
            raise ValueError(f"Program {request.program_id} is not onboarded")

        balance = (
            request.available_balance
            if request.available_balance is not None
            else request.credit_limit
        )
        card = VirtualCard(
            program_id=request.program_id,
            holder_name=request.holder_name,
            last_four=request.last_four,
            expiration_date=request.expiration_date,
            credit_limit=request.credit_limit,
            available_balance=balance,
        )
        return self._store.save_card(card)

    def get_card(self, card_id: UUID) -> VirtualCard:
        card = self._store.get_card(card_id)
        if card is None:
            raise KeyError(f"Card {card_id} not found")
        return card

    def list_cards(self, program_id: UUID | None = None) -> list[VirtualCard]:
        return self._store.list_cards(program_id=program_id)

    def report_lost(self, card_id: UUID, request: ReportLostRequest) -> VirtualCard:
        card = self.get_card(card_id)
        if card.status == CardStatus.CLOSED:
            raise ValueError("Cannot report lost on a closed card")

        updated = card.model_copy(
            update={
                "reported_lost": not request.stolen,
                "reported_stolen": request.stolen,
            }
        )
        self._store.save_card(updated)
        locked, _ = self._engine.evaluate_and_lock(card_id)
        return locked

    def post_transaction(self, card_id: UUID, amount: Decimal) -> VirtualCard:
        """Debit the card (positive amount spends). Triggers overdraft evaluation."""
        card = self.get_card(card_id)
        if card.status != CardStatus.ACTIVE:
            raise ValueError(f"Card is {card.status.value}; cannot post transaction")

        updated = card.model_copy(
            update={"available_balance": card.available_balance - amount}
        )
        self._store.save_card(updated)
        locked, _ = self._engine.evaluate_and_lock(card_id)
        return locked

    def unlock(self, card_id: UUID) -> VirtualCard:
        card = self.get_card(card_id)
        if card.status != CardStatus.LOCKED:
            return card
        updated = card.model_copy(
            update={
                "status": CardStatus.ACTIVE,
                "lock_reason": None,
                "locked_at": None,
                "reported_lost": False,
                "reported_stolen": False,
            }
        )
        return self._store.save_card(updated)

    def manual_lock(self, card_id: UUID, detail: str = "Manual lock by admin") -> VirtualCard:
        card = self.get_card(card_id)
        if card.status == CardStatus.CLOSED:
            raise ValueError("Cannot lock a closed card")

        from virtual_card_auto_lock.models import PolicyEvaluation

        evaluation = PolicyEvaluation(
            should_lock=True,
            reason=LockReason.MANUAL,
            detail=detail,
        )
        return self._engine.apply_lock(card, evaluation)


class OnboardingService:
    """Self-serve onboarding for card programs and their auto-lock policies."""

    def __init__(self, store: CardStore) -> None:
        self._store = store

    def onboard_program(self, request: OnboardProgramRequest) -> ProgramPolicies:
        program = ProgramPolicies(
            program_id=uuid4(),
            program_name=request.program_name,
            lock_on_expiration=request.lock_on_expiration,
            lock_on_lost_or_stolen=request.lock_on_lost_or_stolen,
            lock_on_overdraft=request.lock_on_overdraft,
            overdraft_grace_amount=request.overdraft_grace_amount,
            expiration_grace_days=request.expiration_grace_days,
        )
        return self._store.save_program(program)

    def get_program(self, program_id: UUID) -> ProgramPolicies:
        program = self._store.get_program(program_id)
        if program is None:
            raise KeyError(f"Program {program_id} not found")
        return program

    def list_programs(self) -> list[ProgramPolicies]:
        return self._store.list_programs()

    def update_policies(
        self, program_id: UUID, request: UpdatePoliciesRequest
    ) -> ProgramPolicies:
        program = self.get_program(program_id)
        updates = request.model_dump(exclude_unset=True)
        updates["updated_at"] = datetime.now(UTC)
        updated = program.model_copy(update=updates)
        return self._store.save_program(updated)
