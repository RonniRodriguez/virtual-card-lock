from virtual_card_auto_lock.config import get_settings
from virtual_card_auto_lock.db.session import init_db
from virtual_card_auto_lock.stores.memory import InMemoryStore
from virtual_card_auto_lock.stores.postgres import PostgresStore
from virtual_card_auto_lock.stores.protocol import CardStore


def create_store() -> CardStore:
    settings = get_settings()
    if settings.use_postgres:
        init_db()
        return PostgresStore()
    return InMemoryStore()
