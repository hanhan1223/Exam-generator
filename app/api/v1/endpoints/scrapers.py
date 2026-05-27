"""Scraper API endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.scrape import ScrapeJob, ScrapeSource
from app.schemas.common import ApiResponse, PageResult
from app.services.scraper_service import scraper_service

router = APIRouter()


# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------

@router.get("/sources", response_model=ApiResponse)
async def list_sources(db: Session = Depends(get_db)):
    """List all configured scrape sources."""
    sources = scraper_service.get_sources(db)
    return ApiResponse(data=sources)


@router.post("/sources", response_model=ApiResponse)
async def add_source(
    name: str,
    base_url: str,
    spider_class: str,
    config: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Add a new scrape source."""
    # Check for duplicate name
    existing = db.query(ScrapeSource).filter(ScrapeSource.name == name).first()
    if existing:
        raise HTTPException(status_code=409, detail="Source with this name already exists")

    source = scraper_service.add_source(
        name=name,
        base_url=base_url,
        spider_class=spider_class,
        config=config,
        db=db,
    )
    return ApiResponse(success=True, message="Source created", data=source)


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------

@router.post("/jobs", response_model=ApiResponse)
async def start_job(
    source_id: int,
    db: Session = Depends(get_db),
):
    """Start a new scrape job for the given source."""
    result = scraper_service.start_scrape(source_id, db)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return ApiResponse(success=True, message="Scrape job started", data=result)


@router.get("/jobs", response_model=ApiResponse)
async def list_jobs(
    source_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """List scrape jobs with optional source filter and pagination."""
    query = db.query(ScrapeJob)
    if source_id is not None:
        query = query.filter(ScrapeJob.source_id == source_id)

    total = query.count()
    jobs = (
        query.order_by(ScrapeJob.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return ApiResponse(
        data=PageResult(
            items=[scraper_service._job_to_dict(j) for j in jobs],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/jobs/{job_id}", response_model=ApiResponse)
async def get_job(
    job_id: int,
    db: Session = Depends(get_db),
):
    """Get the status of a specific scrape job."""
    job = db.get(ScrapeJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return ApiResponse(data=scraper_service._job_to_dict(job))
