from uuid import UUID

from virtual_card_auto_lock.models import LockEvent, ProgramPolicies, VirtualCard


class InMemoryStore:
    """In-memory persistence for tests and local runs without Postgres."""

    def __init__(self) -> None:
        self.cards: dict[UUID, VirtualCard] = {}
        self.programs: dict[UUID, ProgramPolicies] = {}
        self.lock_events: list[LockEvent] = []

    def save_card(self, card: VirtualCard) -> VirtualCard:
        self.cards[card.id] = card
        return card

    def get_card(self, card_id: UUID) -> VirtualCard | None:
        return self.cards.get(card_id)

    def list_cards(self, program_id: UUID | None = None) -> list[VirtualCard]:
        cards = list(self.cards.values())
        if program_id is not None:
            cards = [c for c in cards if c.program_id == program_id]
        return cards

    def save_program(self, program: ProgramPolicies) -> ProgramPolicies:
        self.programs[program.program_id] = program
        return program

    def get_program(self, program_id: UUID) -> ProgramPolicies | None:
        return self.programs.get(program_id)

    def list_programs(self) -> list[ProgramPolicies]:
        return list(self.programs.values())

    def append_lock_event(self, event: LockEvent) -> LockEvent:
        self.lock_events.append(event)
        return event

    def list_lock_events(self, card_id: UUID | None = None) -> list[LockEvent]:
        events = self.lock_events
        if card_id is not None:
            events = [e for e in events if e.card_id == card_id]
        return sorted(events, key=lambda e: e.locked_at, reverse=True)
