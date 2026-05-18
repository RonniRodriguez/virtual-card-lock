from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from pydantic import BaseModel

from virtual_card_auto_lock.engine import PolicyEngine
from virtual_card_auto_lock.factory import create_store
from virtual_card_auto_lock.models import (
    CreateCardRequest,
    LockEvent,
    OnboardProgramRequest,
    ProgramPolicies,
    ReportLostRequest,
    UpdatePoliciesRequest,
    VirtualCard,
)
from virtual_card_auto_lock.services import CardService, OnboardingService
from virtual_card_auto_lock.stores.memory import InMemoryStore
from virtual_card_auto_lock.stores.protocol import CardStore

STATIC_DIR = Path(__file__).resolve().parent / "static" / "admin"


class TransactionRequest(BaseModel):
    amount: Decimal


class ManualLockRequest(BaseModel):
    detail: str = "Manual lock by admin"


def create_app(store: CardStore | None = None) -> FastAPI:
    store = store or create_store()
    engine = PolicyEngine(store)
    cards = CardService(store, engine)
    onboarding = OnboardingService(store)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield

    app = FastAPI(
        title="Virtual Card Auto Lock",
        description=(
            "Automatically lock virtual cards when they expire, are reported "
            "lost/stolen, or exceed overdraft thresholds."
        ),
        version="0.2.0",
        lifespan=lifespan,
    )

    @app.get("/", include_in_schema=False, response_class=HTMLResponse)
    def root() -> str:
        return """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Virtual Card Auto Lock</title>
<style>body{font-family:system-ui;max-width:32rem;margin:4rem auto;padding:0 1rem}
a{display:block;margin:.75rem 0;padding:.75rem 1rem;background:#3b82f6;color:#fff;
text-decoration:none;border-radius:8px;text-align:center}a.secondary{background:#1a2332}
</style></head><body>
<h1>Virtual Card Auto Lock</h1>
<p>Policy-driven virtual card locking (expiration, lost/stolen, overdraft).</p>
<a href="/admin/">Open Admin Console</a>
<a href="/docs" class="secondary">API Docs (Swagger)</a>
</body></html>"""

    if STATIC_DIR.is_dir():

        @app.get("/admin", include_in_schema=False)
        @app.get("/admin/", include_in_schema=False)
        def admin_page() -> FileResponse:
            return FileResponse(STATIC_DIR / "index.html", media_type="text/html")

        @app.get("/admin/styles.css", include_in_schema=False)
        def admin_styles() -> FileResponse:
            return FileResponse(STATIC_DIR / "styles.css", media_type="text/css")

        @app.get("/admin/app.js", include_in_schema=False)
        def admin_script() -> FileResponse:
            return FileResponse(STATIC_DIR / "app.js", media_type="application/javascript")

    @app.get("/health")
    def health() -> dict[str, str]:
        backend = "postgres" if not isinstance(store, InMemoryStore) else "memory"
        return {"status": "ok", "storage": backend}

    @app.post("/programs", response_model=ProgramPolicies, status_code=201)
    def onboard_program(request: OnboardProgramRequest) -> ProgramPolicies:
        return onboarding.onboard_program(request)

    @app.get("/programs", response_model=list[ProgramPolicies])
    def list_programs() -> list[ProgramPolicies]:
        return onboarding.list_programs()

    @app.get("/programs/{program_id}", response_model=ProgramPolicies)
    def get_program(program_id: UUID) -> ProgramPolicies:
        try:
            return onboarding.get_program(program_id)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc

    @app.patch("/programs/{program_id}/policies", response_model=ProgramPolicies)
    def update_policies(
        program_id: UUID, request: UpdatePoliciesRequest
    ) -> ProgramPolicies:
        try:
            return onboarding.update_policies(program_id, request)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc

    @app.post("/cards", response_model=VirtualCard, status_code=201)
    def create_card(request: CreateCardRequest) -> VirtualCard:
        try:
            return cards.create_card(request)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.get("/cards", response_model=list[VirtualCard])
    def list_cards(program_id: UUID | None = None) -> list[VirtualCard]:
        return cards.list_cards(program_id=program_id)

    @app.get("/cards/{card_id}", response_model=VirtualCard)
    def get_card(card_id: UUID) -> VirtualCard:
        try:
            return cards.get_card(card_id)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc

    @app.post("/cards/{card_id}/report-lost", response_model=VirtualCard)
    def report_lost(card_id: UUID, request: ReportLostRequest) -> VirtualCard:
        try:
            return cards.report_lost(card_id, request)
        except (KeyError, ValueError) as exc:
            status = 404 if isinstance(exc, KeyError) else 400
            raise HTTPException(status, str(exc)) from exc

    @app.post("/cards/{card_id}/transactions", response_model=VirtualCard)
    def post_transaction(card_id: UUID, request: TransactionRequest) -> VirtualCard:
        try:
            return cards.post_transaction(card_id, request.amount)
        except (KeyError, ValueError) as exc:
            status = 404 if isinstance(exc, KeyError) else 400
            raise HTTPException(status, str(exc)) from exc

    @app.post("/cards/{card_id}/lock", response_model=VirtualCard)
    def manual_lock(card_id: UUID, request: ManualLockRequest) -> VirtualCard:
        try:
            return cards.manual_lock(card_id, request.detail)
        except (KeyError, ValueError) as exc:
            status = 404 if isinstance(exc, KeyError) else 400
            raise HTTPException(status, str(exc)) from exc

    @app.post("/cards/{card_id}/unlock", response_model=VirtualCard)
    def unlock_card(card_id: UUID) -> VirtualCard:
        try:
            return cards.unlock(card_id)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc

    @app.post("/jobs/evaluate-policies")
    def evaluate_policies(
        program_id: UUID | None = None,
        as_of: date | None = Query(None, description="Evaluate as of this date (for testing)"),
    ) -> dict:
        locked = engine.run_batch(program_id=program_id, as_of=as_of)
        return {
            "evaluated_at": (as_of or date.today()).isoformat(),
            "locked_count": len(locked),
            "cards": [
                {
                    "card_id": str(card.id),
                    "holder_name": card.holder_name,
                    "reason": evaluation.reason.value if evaluation.reason else None,
                    "detail": evaluation.detail,
                }
                for card, evaluation in locked
            ],
        }

    @app.get("/cards/{card_id}/lock-events", response_model=list[LockEvent])
    def lock_events(card_id: UUID) -> list[LockEvent]:
        return store.list_lock_events(card_id=card_id)

    return app
