from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ProgramRow(Base):
    __tablename__ = "programs"

    program_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    program_name: Mapped[str] = mapped_column(String(255), nullable=False)
    lock_on_expiration: Mapped[bool] = mapped_column(Boolean, default=True)
    lock_on_lost_or_stolen: Mapped[bool] = mapped_column(Boolean, default=True)
    lock_on_overdraft: Mapped[bool] = mapped_column(Boolean, default=True)
    overdraft_grace_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    expiration_grace_days: Mapped[int] = mapped_column(default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    cards: Mapped[list["CardRow"]] = relationship(back_populates="program")


class CardRow(Base):
    __tablename__ = "cards"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    program_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("programs.program_id"), nullable=False
    )
    holder_name: Mapped[str] = mapped_column(String(255), nullable=False)
    last_four: Mapped[str] = mapped_column(String(4), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    expiration_date: Mapped[date] = mapped_column(Date, nullable=False)
    credit_limit: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    available_balance: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    reported_lost: Mapped[bool] = mapped_column(Boolean, default=False)
    reported_stolen: Mapped[bool] = mapped_column(Boolean, default=False)
    lock_reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    program: Mapped[ProgramRow] = relationship(back_populates="cards")
    lock_events: Mapped[list["LockEventRow"]] = relationship(back_populates="card")


class LockEventRow(Base):
    __tablename__ = "lock_events"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    card_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("cards.id"), nullable=False
    )
    program_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    reason: Mapped[str] = mapped_column(String(32), nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    locked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    card: Mapped[CardRow] = relationship(back_populates="lock_events")
