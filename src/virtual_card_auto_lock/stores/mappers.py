from virtual_card_auto_lock.db.tables import CardRow, LockEventRow, ProgramRow
from virtual_card_auto_lock.models import (
    CardStatus,
    LockEvent,
    LockReason,
    ProgramPolicies,
    VirtualCard,
)


def program_to_domain(row: ProgramRow) -> ProgramPolicies:
    return ProgramPolicies(
        program_id=row.program_id,
        program_name=row.program_name,
        lock_on_expiration=row.lock_on_expiration,
        lock_on_lost_or_stolen=row.lock_on_lost_or_stolen,
        lock_on_overdraft=row.lock_on_overdraft,
        overdraft_grace_amount=row.overdraft_grace_amount,
        expiration_grace_days=row.expiration_grace_days,
        updated_at=row.updated_at,
    )


def program_from_domain(program: ProgramPolicies) -> ProgramRow:
    return ProgramRow(
        program_id=program.program_id,
        program_name=program.program_name,
        lock_on_expiration=program.lock_on_expiration,
        lock_on_lost_or_stolen=program.lock_on_lost_or_stolen,
        lock_on_overdraft=program.lock_on_overdraft,
        overdraft_grace_amount=program.overdraft_grace_amount,
        expiration_grace_days=program.expiration_grace_days,
        updated_at=program.updated_at,
    )


def card_to_domain(row: CardRow) -> VirtualCard:
    return VirtualCard(
        id=row.id,
        program_id=row.program_id,
        holder_name=row.holder_name,
        last_four=row.last_four,
        status=CardStatus(row.status),
        expiration_date=row.expiration_date,
        credit_limit=row.credit_limit,
        available_balance=row.available_balance,
        reported_lost=row.reported_lost,
        reported_stolen=row.reported_stolen,
        lock_reason=LockReason(row.lock_reason) if row.lock_reason else None,
        locked_at=row.locked_at,
        created_at=row.created_at,
    )


def card_from_domain(card: VirtualCard) -> CardRow:
    return CardRow(
        id=card.id,
        program_id=card.program_id,
        holder_name=card.holder_name,
        last_four=card.last_four,
        status=card.status.value,
        expiration_date=card.expiration_date,
        credit_limit=card.credit_limit,
        available_balance=card.available_balance,
        reported_lost=card.reported_lost,
        reported_stolen=card.reported_stolen,
        lock_reason=card.lock_reason.value if card.lock_reason else None,
        locked_at=card.locked_at,
        created_at=card.created_at,
    )


def lock_event_to_domain(row: LockEventRow) -> LockEvent:
    return LockEvent(
        id=row.id,
        card_id=row.card_id,
        program_id=row.program_id,
        reason=LockReason(row.reason),
        detail=row.detail,
        previous_status=CardStatus(row.previous_status),
        locked_at=row.locked_at,
    )


def lock_event_from_domain(event: LockEvent) -> LockEventRow:
    return LockEventRow(
        id=event.id,
        card_id=event.card_id,
        program_id=event.program_id,
        reason=event.reason.value,
        detail=event.detail,
        previous_status=event.previous_status.value,
        locked_at=event.locked_at,
    )
