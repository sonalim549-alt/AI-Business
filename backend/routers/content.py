"""Routers for Business Profile, Optional RAG Docs, AI Content Marketing, and 30-Day Social Planner."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import BlogContent, SocialPost
from backend.schemas.marketing import (
    BusinessProfileIn,
    BusinessProfileOut,
    ContentGenerateRequest,
    ContentLibraryOut,
    ContentSaveRequest,
    SocialPlanGenerateRequest,
    SocialPostOut,
    SocialPostUpdateRequest,
)
from backend.services.marketing_service import (
    generate_content_asset,
    generate_social_calendar,
    get_or_create_business_profile,
    save_content_to_library,
    upsert_business_profile,
)
from backend.services.rag_service import (
    delete_document,
    get_rag_status,
    ingest_document,
    retrieve_relevant_chunks,
)

router = APIRouter(prefix="/api/v1", tags=["Business Profile, Content & Social"])


# --- Business Profile ---
@router.get("/business-profile", response_model=BusinessProfileOut)
def read_business_profile(db: Session = Depends(get_db)):
    return get_or_create_business_profile(db)


@router.put("/business-profile", response_model=BusinessProfileOut)
def update_business_profile(payload: BusinessProfileIn, db: Session = Depends(get_db)):
    return upsert_business_profile(db, payload)


# --- Optional RAG Knowledge Base (PDF/TXT) ---
@router.get("/rag/documents")
def list_rag_documents(db: Session = Depends(get_db)):
    return get_rag_status(db)


MAX_RAG_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB safety limit


@router.post("/rag/documents/upload", status_code=status.HTTP_201_CREATED)
async def upload_rag_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    safe_name = Path(file.filename or "").name
    if not safe_name or not safe_name.lower().endswith((".pdf", ".txt")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf and .txt documents are supported for RAG.",
        )
    raw_bytes = await file.read()
    if len(raw_bytes) > MAX_RAG_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Document exceeds the 10 MB security upload limit.",
        )
    try:
        return ingest_document(db, safe_name, raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to parse document: {exc}") from exc


@router.delete("/rag/documents/{doc_id}")
def remove_rag_document(doc_id: int, db: Session = Depends(get_db)):
    try:
        return delete_document(db, doc_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/rag/search")
def search_rag_chunks(q: str = Query(..., min_length=2), top_k: int = Query(default=4, ge=1, le=10)):
    return {"query": q, "matches": retrieve_relevant_chunks(q, top_k=top_k)}


# --- A) AI Content Marketing Assistant ---
@router.post("/content/generate")
def generate_content(payload: ContentGenerateRequest, db: Session = Depends(get_db)):
    return generate_content_asset(db, payload)


@router.post("/content/library", response_model=ContentLibraryOut, status_code=status.HTTP_201_CREATED)
def save_content(payload: ContentSaveRequest, db: Session = Depends(get_db)):
    return save_content_to_library(db, payload.model_dump())


@router.get("/content/library", response_model=list[ContentLibraryOut])
def list_content_library(
    content_type: str | None = Query(default=None),
    language: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(BlogContent)
    if content_type and content_type != "All":
        q = q.filter(BlogContent.content_type == content_type)
    if language and language != "All":
        q = q.filter(BlogContent.language == language)
    return q.order_by(BlogContent.created_at.desc(), BlogContent.id.desc()).all()


@router.delete("/content/library/{content_id}")
def delete_content_item(content_id: int, db: Session = Depends(get_db)):
    item = db.query(BlogContent).filter(BlogContent.id == content_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Content #{content_id} not found.")
    db.delete(item)
    db.commit()
    return {"deleted": True, "id": content_id}


# --- B) 30-Day Social Media Content Planner ---
@router.post("/social/generate")
def generate_social_plan(payload: SocialPlanGenerateRequest, db: Session = Depends(get_db)):
    plan_name, posts, mode = generate_social_calendar(db, payload)
    return {
        "plan_name": plan_name,
        "count": len(posts),
        "generation_mode": mode,
        "posts": [SocialPostOut.model_validate(p).model_dump() for p in posts],
    }


@router.get("/social/plans")
def list_social_plan_names(db: Session = Depends(get_db)):
    rows = db.query(SocialPost.plan_name).distinct().all()
    return {"plans": [r[0] for r in rows if r[0]]}


@router.get("/social/posts", response_model=list[SocialPostOut])
def list_social_posts(
    plan_name: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    q = db.query(SocialPost)
    if plan_name and plan_name != "All":
        q = q.filter(SocialPost.plan_name == plan_name)
    if platform and platform != "All":
        q = q.filter(SocialPost.platform == platform)
    if status_filter and status_filter != "All":
        q = q.filter(SocialPost.status == status_filter)
    return q.order_by(SocialPost.scheduled_date.asc(), SocialPost.day_number.asc()).all()


@router.patch("/social/posts/{post_id}", response_model=SocialPostOut)
def update_social_post(
    post_id: int,
    payload: SocialPostUpdateRequest,
    db: Session = Depends(get_db),
):
    post = db.query(SocialPost).filter(SocialPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Social post #{post_id} not found.")

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(post, field, value)
    db.commit()
    db.refresh(post)
    return post


@router.delete("/social/posts/{post_id}")
def delete_social_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(SocialPost).filter(SocialPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Social post #{post_id} not found.")
    db.delete(post)
    db.commit()
    return {"deleted": True, "id": post_id}
