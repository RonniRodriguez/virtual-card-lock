from virtual_card_auto_lock.policies.base import LockPolicy
from virtual_card_auto_lock.policies.expiration import ExpirationPolicy
from virtual_card_auto_lock.policies.lost_stolen import LostStolenPolicy
from virtual_card_auto_lock.policies.overdraft import OverdraftPolicy

DEFAULT_POLICIES: list[LockPolicy] = [
    LostStolenPolicy(),
    OverdraftPolicy(),
    ExpirationPolicy(),
]

__all__ = [
    "DEFAULT_POLICIES",
    "ExpirationPolicy",
    "LockPolicy",
    "LostStolenPolicy",
    "OverdraftPolicy",
]
