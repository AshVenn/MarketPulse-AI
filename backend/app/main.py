from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .agents.workflow import AgentWorkflow
from .api.agent import router as agent_router
from .api.health import router as health_router
from .api.news import router as news_router
from .api.reports import router as reports_router
from .api.sentiment import router as sentiment_router
from .collectors.base import SourceHttpClient
from .collectors.gdelt import GdeltCollector
from .collectors.google_news import GoogleNewsCollector
from .collectors.sec_edgar import SecEdgarCollector
from .collectors.yahoo_finance import YahooFinanceCollector
from .companies import CompanyRegistry
from .config import Settings
from .database import initialize_database
from .services.collection import CollectionService
from .services.finbert import FinBERT
from .services.ollama import OllamaClient
from .services.sentiment import SentimentService


def create_app(settings=None, *, http_transport=None, ollama_transport=None):
    settings = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(app):
        database = initialize_database(settings.database_path)
        app.state.database = database
        app.state.sentiment = SentimentService(
            database, FinBERT(settings.finbert_revision, settings.finbert_batch_size, settings.finbert_max_tokens),
            settings.sentiment_min_sample,
        )
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(settings.collection_timeout_seconds),
                headers={"User-Agent": settings.collection_user_agent},
                transport=http_transport,
            ) as client, httpx.AsyncClient(
                base_url=settings.ollama_base_url,
                timeout=httpx.Timeout(settings.ollama_timeout_seconds, connect=3),
                transport=ollama_transport,
                trust_env=False,
            ) as ollama_http:
                app.state.ollama = OllamaClient(ollama_http, settings)
                app.state.collection = CollectionService(database, [
                    GoogleNewsCollector(), YahooFinanceCollector(),
                    GdeltCollector(SourceHttpClient(client, settings.collection_retries, minimum_interval=5.2)),
                    SecEdgarCollector(SourceHttpClient(client, settings.collection_retries, minimum_interval=0.5)),
                ])
                yield
        finally:
            database.dispose()

    app = FastAPI(title="MarketPulse AI", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.companies = CompanyRegistry(settings.companies)
    app.state.agent = AgentWorkflow()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Accept", "Content-Type"],
    )
    app.include_router(health_router)
    app.include_router(news_router)
    app.include_router(sentiment_router)
    app.include_router(agent_router)
    app.include_router(reports_router)
    return app


app = create_app()
