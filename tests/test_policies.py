from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from virtual_card_auto_lock.models import CardStatus, LockReason, ProgramPolicies, VirtualCard
from virtual_card_auto_lock.policies import ExpirationPolicy, LostStolenPolicy, OverdraftPolicy


def _card(**kwargs) -> VirtualCard:
    defaults = {
        "program_id": uuid4(),
        "holder_name": "Alex Rivera",
        "last_four": "4242",
        "expiration_date": date(2026, 12, 31),
        "credit_limit": Decimal("1000"),
        "available_balance": Decimal("500"),
    }
    defaults.update(kwargs)
    return VirtualCard(**defaults)


def _policies(**kwargs) -> ProgramPolicies:
    defaults = {
        "program_id": uuid4(),
        "program_name": "Engineering Spend",
    }
    defaults.update(kwargs)
    return ProgramPolicies(**defaults)


class TestExpirationPolicy:
    def test_locks_after_expiration(self):
        card = _card(expiration_date=date(2024, 1, 1))
        program = _policies(lock_on_expiration=True)
        result = ExpirationPolicy().evaluate(card, program, as_of=date(2025, 1, 1))
        assert result.should_lock
        assert result.reason == LockReason.EXPIRED

    def test_respects_grace_period(self):
        card = _card(expiration_date=date(2025, 1, 15))
        program = _policies(lock_on_expiration=True, expiration_grace_days=7)
        assert not ExpirationPolicy().evaluate(card, program, as_of=date(2025, 1, 20)).should_lock
        assert ExpirationPolicy().evaluate(card, program, as_of=date(2025, 1, 23)).should_lock

    def test_disabled_policy(self):
        card = _card(expiration_date=date(2020, 1, 1))
        program = _policies(lock_on_expiration=False)
        assert not ExpirationPolicy().evaluate(card, program, as_of=date(2025, 1, 1)).should_lock


class TestLostStolenPolicy:
    def test_locks_on_lost(self):
        card = _card(reported_lost=True)
        result = LostStolenPolicy().evaluate(card, _policies(), as_of=date.today())
        assert result.should_lock
        assert result.reason == LockReason.REPORTED_LOST

    def test_locks_on_stolen(self):
        card = _card(reported_stolen=True)
        result = LostStolenPolicy().evaluate(card, _policies(), as_of=date.today())
        assert result.reason == LockReason.REPORTED_STOLEN


class TestOverdraftPolicy:
    def test_locks_below_zero(self):
        card = _card(available_balance=Decimal("-10"))
        result = OverdraftPolicy().evaluate(card, _policies(), as_of=date.today())
        assert result.should_lock
        assert result.reason == LockReason.OVERDRAFT

    def test_grace_amount(self):
        card = _card(available_balance=Decimal("-25"))
        program = _policies(lock_on_overdraft=True, overdraft_grace_amount=Decimal("50"))
        assert not OverdraftPolicy().evaluate(card, program, as_of=date.today()).should_lock

        card = _card(available_balance=Decimal("-75"))
        assert OverdraftPolicy().evaluate(card, program, as_of=date.today()).should_lock
