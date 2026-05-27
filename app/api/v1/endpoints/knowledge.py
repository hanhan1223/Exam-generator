"""Knowledge-point API endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.knowledge_point import KnowledgePoint
from app.models.subject import Grade, Subject
from app.schemas.common import ApiResponse

router = APIRouter()


# ---------------------------------------------------------------------------
# Schemas (local to this module)
# ---------------------------------------------------------------------------

class KnowledgePointCreate(BaseModel):
    subject_id: int
    grade_id: int
    parent_id: Optional[int] = None
    name: str = Field(..., max_length=200)
    code: str = Field(..., max_length=100)
    description: Optional[str] = None


class KnowledgePointResponse(BaseModel):
    id: int
    subject_id: int
    grade_id: int
    parent_id: Optional[int] = None
    name: str
    code: str
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class KnowledgeTreeNode(BaseModel):
    id: int
    name: str
    code: str
    description: Optional[str] = None
    children: list["KnowledgeTreeNode"] = []

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# List with filters
# ---------------------------------------------------------------------------

@router.get("", response_model=ApiResponse)
async def list_knowledge_points(
    subject_id: Optional[int] = Query(None),
    grade_id: Optional[int] = Query(None),
    parent_id: Optional[int] = Query(None),
    keyword: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List knowledge points with optional filters."""
    query = db.query(KnowledgePoint)

    if subject_id is not None:
        query = query.filter(KnowledgePoint.subject_id == subject_id)
    if grade_id is not None:
        query = query.filter(KnowledgePoint.grade_id == grade_id)
    if parent_id is not None:
        query = query.filter(KnowledgePoint.parent_id == parent_id)
    if keyword:
        query = query.filter(KnowledgePoint.name.like(f"%{keyword}%"))

    items = query.order_by(KnowledgePoint.code).all()

    return ApiResponse(
        data=[KnowledgePointResponse.model_validate(kp).model_dump() for kp in items]
    )


# ---------------------------------------------------------------------------
# Tree
# ---------------------------------------------------------------------------

@router.get("/tree", response_model=ApiResponse)
async def get_knowledge_tree(
    subject_id: int = Query(...),
    grade_id: int = Query(...),
    db: Session = Depends(get_db),
):
    """Return the full knowledge-point tree for a subject + grade."""
    if not db.get(Subject, subject_id):
        raise HTTPException(status_code=404, detail="Subject not found")
    if not db.get(Grade, grade_id):
        raise HTTPException(status_code=404, detail="Grade not found")

    all_kps = (
        db.query(KnowledgePoint)
        .filter(
            KnowledgePoint.subject_id == subject_id,
            KnowledgePoint.grade_id == grade_id,
        )
        .all()
    )

    # Build tree
    by_id: dict[int, dict] = {}
    roots: list[dict] = []

    for kp in all_kps:
        node = KnowledgeTreeNode(
            id=kp.id,
            name=kp.name,
            code=kp.code,
            description=kp.description,
            children=[],
        ).model_dump()
        by_id[kp.id] = node

    for kp in all_kps:
        node = by_id[kp.id]
        if kp.parent_id and kp.parent_id in by_id:
            by_id[kp.parent_id]["children"].append(node)
        else:
            roots.append(node)

    return ApiResponse(data=roots)


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

@router.post("", response_model=ApiResponse)
async def create_knowledge_point(
    body: KnowledgePointCreate,
    db: Session = Depends(get_db),
):
    """Create a new knowledge point."""
    if not db.get(Subject, body.subject_id):
        raise HTTPException(status_code=404, detail="Subject not found")
    if not db.get(Grade, body.grade_id):
        raise HTTPException(status_code=404, detail="Grade not found")
    if body.parent_id is not None and not db.get(KnowledgePoint, body.parent_id):
        raise HTTPException(status_code=404, detail="Parent knowledge point not found")

    kp = KnowledgePoint(
        subject_id=body.subject_id,
        grade_id=body.grade_id,
        parent_id=body.parent_id,
        name=body.name,
        code=body.code,
        description=body.description,
    )
    db.add(kp)
    db.commit()
    db.refresh(kp)

    return ApiResponse(
        success=True,
        message="Knowledge point created",
        data=KnowledgePointResponse.model_validate(kp).model_dump(),
    )
