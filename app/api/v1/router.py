from fastapi import APIRouter

from app.api.v1.endpoints import dashboard, knowledge, papers, questions, scrapers, textbooks

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(
    questions.router,
    prefix="/questions",
    tags=["questions"],
)
api_router.include_router(
    papers.router,
    prefix="/papers",
    tags=["papers"],
)
api_router.include_router(
    knowledge.router,
    prefix="/knowledge",
    tags=["knowledge"],
)
api_router.include_router(
    dashboard.router,
    prefix="/dashboard",
    tags=["dashboard"],
)
api_router.include_router(
    textbooks.router,
    prefix="/textbooks",
    tags=["textbooks"],
)
api_router.include_router(
    scrapers.router,
    prefix="/scrapers",
    tags=["scrapers"],
)
