from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class CardStatus(str, Enum):
    ACTIVE = "active"
    LOCKED = "locked"
    CLOSED = "closed"


class LockReason(str, Enum):
    EXPIRED = "expired"
    REPORTED_LOST = "reported_lost"
    REPORTED_STOLEN = "reported_stolen"
    OVERDRAFT = "overdraft"
    MANUAL = "manual"


class VirtualCard(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    program_id: UUID
    holder_name: str
    last_four: str
    status: CardStatus = CardStatus.ACTIVE
    expiration_date: date
    credit_limit: Decimal
    available_balance: Decimal
    reported_lost: bool = False
    reported_stolen: bool = False
    lock_reason: LockReason | None = None
    locked_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("last_four")
    @classmethod
    def validate_last_four(cls, value: str) -> str:
        if len(value) != 4 or not value.isdigit():
            raise ValueError("last_four must be exactly 4 digits")
        return value

    @property
    def is_overdrafted(self) -> bool:
        return self.available_balance < Decimal("0")


class ProgramPolicies(BaseModel):
    """Per-program auto-lock configuration (self-serve onboarding target)."""

    program_id: UUID
    program_name: str
    lock_on_expiration: bool = True
    lock_on_lost_or_stolen: bool = True
    lock_on_overdraft: bool = True
    overdraft_grace_amount: Decimal = Decimal("0")
    expiration_grace_days: int = 0
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class LockEvent(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    card_id: UUID
    program_id: UUID
    reason: LockReason
    detail: str
    previous_status: CardStatus
    locked_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class PolicyEvaluation(BaseModel):
    should_lock: bool
    reason: LockReason | None = None
    detail: str = ""


class CreateCardRequest(BaseModel):
    program_id: UUID
    holder_name: str
    last_four: str
    expiration_date: date
    credit_limit: Decimal
    available_balance: Decimal | None = None


class ReportLostRequest(BaseModel):
    stolen: bool = False


class OnboardProgramRequest(BaseModel):
    program_name: str
    lock_on_expiration: bool = True
    lock_on_lost_or_stolen: bool = True
    lock_on_overdraft: bool = True
    overdraft_grace_amount: Decimal = Decimal("0")
    expiration_grace_days: int = 0


class UpdatePoliciesRequest(BaseModel):
    lock_on_expiration: bool | None = None
    lock_on_lost_or_stolen: bool | None = None
    lock_on_overdraft: bool | None = None
    overdraft_grace_amount: Decimal | None = None
    expiration_grace_days: int | None = None
