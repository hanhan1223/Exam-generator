from fastapi import APIRouter

from app.api.v1.endpoints import dashboard, knowledge, papers, questions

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
