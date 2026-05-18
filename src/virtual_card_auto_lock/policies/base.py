from abc import ABC, abstractmethod
from datetime import date

from virtual_card_auto_lock.models import PolicyEvaluation, ProgramPolicies, VirtualCard


class LockPolicy(ABC):
    """Evaluates a single auto-lock rule against a card."""

    @abstractmethod
    def evaluate(
        self,
        card: VirtualCard,
        policies: ProgramPolicies,
        *,
        as_of: date,
    ) -> PolicyEvaluation:
        pass
