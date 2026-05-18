from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from virtual_card_auto_lock.db.session import get_session_factory
from virtual_card_auto_lock.db.tables import CardRow, LockEventRow, ProgramRow
from virtual_card_auto_lock.models import LockEvent, ProgramPolicies, VirtualCard
from virtual_card_auto_lock.stores.mappers import (
    card_from_domain,
    card_to_domain,
    lock_event_from_domain,
    lock_event_to_domain,
    program_from_domain,
    program_to_domain,
)


class PostgresStore:
    """PostgreSQL-backed persistence via SQLAlchemy."""

    @contextmanager
    def _session(self):
        session = get_session_factory()()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def save_card(self, card: VirtualCard) -> VirtualCard:
        with self._session() as session:
            row = session.get(CardRow, card.id)
            mapped = card_from_domain(card)
            if row is None:
                session.add(mapped)
            else:
                row.holder_name = mapped.holder_name
                row.last_four = mapped.last_four
                row.status = mapped.status
                row.expiration_date = mapped.expiration_date
                row.credit_limit = mapped.credit_limit
                row.available_balance = mapped.available_balance
                row.reported_lost = mapped.reported_lost
                row.reported_stolen = mapped.reported_stolen
                row.lock_reason = mapped.lock_reason
                row.locked_at = mapped.locked_at
        return card

    def get_card(self, card_id: UUID) -> VirtualCard | None:
        with self._session() as session:
            row = session.get(CardRow, card_id)
            return card_to_domain(row) if row else None

    def list_cards(self, program_id: UUID | None = None) -> list[VirtualCard]:
        with self._session() as session:
            stmt = select(CardRow)
            if program_id is not None:
                stmt = stmt.where(CardRow.program_id == program_id)
            rows = session.scalars(stmt).all()
            return [card_to_domain(row) for row in rows]

    def save_program(self, program: ProgramPolicies) -> ProgramPolicies:
        with self._session() as session:
            row = session.get(ProgramRow, program.program_id)
            mapped = program_from_domain(program)
            if row is None:
                session.add(mapped)
            else:
                row.program_name = mapped.program_name
                row.lock_on_expiration = mapped.lock_on_expiration
                row.lock_on_lost_or_stolen = mapped.lock_on_lost_or_stolen
                row.lock_on_overdraft = mapped.lock_on_overdraft
                row.overdraft_grace_amount = mapped.overdraft_grace_amount
                row.expiration_grace_days = mapped.expiration_grace_days
                row.updated_at = mapped.updated_at
        return program

    def get_program(self, program_id: UUID) -> ProgramPolicies | None:
        with self._session() as session:
            row = session.get(ProgramRow, program_id)
            return program_to_domain(row) if row else None

    def list_programs(self) -> list[ProgramPolicies]:
        with self._session() as session:
            rows = session.scalars(select(ProgramRow)).all()
            return [program_to_domain(row) for row in rows]

    def append_lock_event(self, event: LockEvent) -> LockEvent:
        with self._session() as session:
            session.add(lock_event_from_domain(event))
        return event

    def list_lock_events(self, card_id: UUID | None = None) -> list[LockEvent]:
        with self._session() as session:
            stmt = select(LockEventRow).order_by(LockEventRow.locked_at.desc())
            if card_id is not None:
                stmt = stmt.where(LockEventRow.card_id == card_id)
            rows = session.scalars(stmt).all()
            return [lock_event_to_domain(row) for row in rows]
