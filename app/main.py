from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routes import router
from app.triage import (
    OllamaProvider,
    RuleBasedClassifier,
    TextProvider,
    TriageConfig,
    load_category_cards,
)


def create_app(db_path: str = "data/app.db") -> FastAPI:
    """Create FastAPI application and initialize SQLite database on startup."""

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        init_db(application.state.db_path)
        yield

    triage_config = TriageConfig.from_env()
    triage_provider: TextProvider | None = (
        OllamaProvider() if triage_config.provider_type == "llm" else None
    )
    category_cards = load_category_cards()
    triage_classifier = RuleBasedClassifier(category_cards)

    application = FastAPI(title="Mini Issue Tracker", lifespan=lifespan)
    application.state.db_path = db_path
    application.state.triage_config = triage_config
    application.state.triage_provider = triage_provider
    application.state.category_cards = category_cards
    application.state.triage_classifier = triage_classifier
    application.include_router(router)

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return application


app = create_app()
