#!/usr/bin/env python3
"""Walk through the three auto-lock scenarios (run from repo root)."""

from datetime import date
from decimal import Decimal

from virtual_card_auto_lock.engine import PolicyEngine
from virtual_card_auto_lock.models import CreateCardRequest, OnboardProgramRequest, ReportLostRequest
from virtual_card_auto_lock.services import CardService, OnboardingService
from virtual_card_auto_lock.stores.memory import InMemoryStore


def main() -> None:
    store = InMemoryStore()
    engine = PolicyEngine(store)
    onboarding = OnboardingService(store)
    cards = CardService(store, engine)

    program = onboarding.onboard_program(
        OnboardProgramRequest(
            program_name="Zip-style Virtual Cards",
            lock_on_expiration=True,
            lock_on_lost_or_stolen=True,
            lock_on_overdraft=True,
            overdraft_grace_amount=Decimal("0"),
        )
    )
    print(f"Onboarded program: {program.program_name} ({program.program_id})\n")

    active = cards.create_card(
        CreateCardRequest(
            program_id=program.program_id,
            holder_name="Engineer A",
            last_four="4242",
            expiration_date=date(2026, 12, 31),
            credit_limit=Decimal("5000"),
            available_balance=Decimal("1200"),
        )
    )
    print(f"Created card •••• {active.last_four} — status: {active.status.value}")

    lost = cards.report_lost(active.id, ReportLostRequest(stolen=False))
    print(f"\n1) Reported lost → status: {lost.status.value}, reason: {lost.lock_reason}")

    overdraft_card = cards.create_card(
        CreateCardRequest(
            program_id=program.program_id,
            holder_name="Engineer B",
            last_four="8888",
            expiration_date=date(2027, 6, 1),
            credit_limit=Decimal("1000"),
            available_balance=Decimal("80"),
        )
    )
    charged = cards.post_transaction(overdraft_card.id, Decimal("200"))
    print(
        f"\n2) Overdraft after $200 charge → status: {charged.status.value}, "
        f"reason: {charged.lock_reason}, balance: {charged.available_balance}"
    )

    expired = cards.create_card(
        CreateCardRequest(
            program_id=program.program_id,
            holder_name="Engineer C",
            last_four="1111",
            expiration_date=date(2023, 3, 1),
            credit_limit=Decimal("500"),
        )
    )
    batch = engine.run_batch(as_of=date(2025, 5, 17))
    expired_result = next(c for c, _ in batch if c.id == expired.id)
    print(
        f"\n3) Batch job (expiration) → status: {expired_result.status.value}, "
        f"reason: {expired_result.lock_reason}"
    )

    print(f"\nTotal lock events recorded: {len(store.lock_events)}")


if __name__ == "__main__":
    main()
