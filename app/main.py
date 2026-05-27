from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import SessionLocal, create_tables


def seed_data() -> None:
    """Populate default subjects and grades if the tables are empty."""
    from app.models.subject import Grade, Subject

    db = SessionLocal()
    try:
        # Seed subjects
        if db.query(Subject).count() == 0:
            default_subjects = [
                Subject(name="数学", code="math"),
                Subject(name="语文", code="chinese"),
                Subject(name="英语", code="english"),
                Subject(name="科学", code="science"),
            ]
            db.add_all(default_subjects)
            db.commit()

        # Seed grades
        if db.query(Grade).count() == 0:
            default_grades = [
                Grade(level=i, name=f"{'一二三四五六'[i - 1]}年级")
                for i in range(1, 7)
            ]
            db.add_all(default_grades)
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    create_tables()
    seed_data()
    yield
    # Shutdown (nothing to clean up)


app = FastAPI(
    title="智能小学试卷生成系统",
    description="Intelligent exam paper generation system for elementary school (grades 1-6)",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware – allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API v1 router
from app.api import api_router  # noqa: E402

app.include_router(api_router)

# Mount frontend static files if the build output exists
frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")


@app.get("/", tags=["root"])
def root():
    """Return basic system information."""
    return {
        "name": "智能小学试卷生成系统",
        "version": "1.0.0",
        "docs": "/docs",
        "api_prefix": "/api/v1",
        "status": "running",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
