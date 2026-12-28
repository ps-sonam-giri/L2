"""
Student profile endpoints – no authentication required.
"""

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.deps import get_current_active_user
from app.database import get_db
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.profile import ProfileCreateRequest, ProfileResponse, ProfileUpdateRequest

router = APIRouter(prefix="/profile", tags=["Student Profile"])

PROFILE_TYPES = {"undergraduate", "postgraduate"}
# Matches the frontend file picker (accept=".pdf,.docx,.doc,.txt").
ALLOWED_UPLOAD_EXTS = {".pdf", ".docx", ".doc", ".txt"}


def _validate_profile_type(profile_type: str) -> str:
    if profile_type not in PROFILE_TYPES:
        raise HTTPException(
            status_code=422,
            detail="profile_type must be 'undergraduate' or 'postgraduate'",
        )
    return profile_type


@router.post("", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_profile(
    payload: ProfileCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    target_type = _validate_profile_type(payload.profile_type or "undergraduate")
    data_dict = payload.model_dump()
    data_dict.pop("id", None)
    data_dict.pop("user_id", None)
    if target_type == "undergraduate":
        for f in ["cgpa", "degree", "specialization", "gre_score", "gmat_score", "work_description"]:
            data_dict[f] = None
        data_dict["backlogs"] = 0
        data_dict["cgpa_scale"] = 10.0
    else:
        for f in ["class_12_percentage", "class_12_stream", "class_10_percentage", "sat_score", "act_score"]:
            data_dict[f] = None

    result = await db.execute(
        select(StudentProfile).where(
            StudentProfile.user_id == current_user.id,
            StudentProfile.profile_type == target_type,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        # Auto-update instead of erroring
        for field, value in data_dict.items():
            setattr(existing, field, value)
        await db.commit()
        await db.refresh(existing)
        return existing

    profile = StudentProfile(id=uuid.uuid4(), user_id=current_user.id, **data_dict)
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.get("", response_model=ProfileResponse)
async def get_profile(
    profile_type: str = "undergraduate",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    _validate_profile_type(profile_type)
    result = await db.execute(
        select(StudentProfile).where(
            StudentProfile.user_id == current_user.id,
            StudentProfile.profile_type == profile_type,
        )
    )
    profile = result.scalar_one_or_none()
    if not profile:
        # Auto-create default profile so profile page opens seamlessly
        profile = StudentProfile(
            id=uuid.uuid4(),
            user_id=current_user.id,
            profile_type=profile_type,
            preferred_countries=[],
            documents={},
            extracted_data={},
        )
        db.add(profile)
        await db.commit()
        await db.refresh(profile)

    return profile


@router.put("", response_model=ProfileResponse)
async def update_profile(
    payload: ProfileUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    target_type = _validate_profile_type(payload.profile_type or "undergraduate")
    data_dict = payload.model_dump(exclude_unset=True)
    data_dict.pop("id", None)
    data_dict.pop("user_id", None)
    if target_type == "undergraduate":
        for f in ["cgpa", "degree", "specialization", "gre_score", "gmat_score", "work_description"]:
            data_dict[f] = None
        data_dict["backlogs"] = 0
        data_dict["cgpa_scale"] = 10.0
    else:
        for f in ["class_12_percentage", "class_12_stream", "class_10_percentage", "sat_score", "act_score"]:
            data_dict[f] = None

    result = await db.execute(
        select(StudentProfile).where(
            StudentProfile.user_id == current_user.id,
            StudentProfile.profile_type == target_type,
        )
    )
    profile = result.scalar_one_or_none()
    if not profile:
        # Auto-create if missing
        profile = StudentProfile(id=uuid.uuid4(), user_id=current_user.id, **data_dict)
        db.add(profile)
        await db.commit()
        await db.refresh(profile)
        return profile

    for field, value in data_dict.items():
        setattr(profile, field, value)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.post("/upload-document")
async def upload_document(
    doc_type: str,
    profile_type: str = "undergraduate",
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    allowed_types = {"resume", "marksheet", "class_12_marksheet", "class_10_marksheet", "sat_scorecard", "act_scorecard", "ielts", "toefl", "pte", "sop", "lor", "other"}
    if doc_type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"doc_type must be one of {sorted(allowed_types)}")
    # profile_type becomes a path segment: allowlist it (path-traversal guard).
    _validate_profile_type(profile_type)

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_UPLOAD_EXTS))}",
        )

    # Stream with a hard cap instead of reading an unbounded upload into RAM.
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(status_code=413, detail=f"File too large. Max {settings.max_file_size_mb}MB")
        chunks.append(chunk)
    content = b"".join(chunks)
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    # Cheap magic-byte check so a renamed executable/HTML file is rejected.
    if ext == ".pdf" and not content.startswith(b"%PDF"):
        raise HTTPException(status_code=415, detail="File does not look like a PDF")
    if ext == ".docx" and not content.startswith(b"PK\x03\x04"):
        raise HTTPException(status_code=415, detail="File does not look like a DOCX")

    upload_dir = Path(settings.upload_dir) / str(current_user.id) / profile_type
    upload_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{doc_type}_{uuid.uuid4().hex[:8]}{ext}"
    file_path = upload_dir / filename

    with open(file_path, "wb") as f:
        f.write(content)

    # Perform document verification and data extraction
    from tools.document_tools import verify_document_content
    verification = verify_document_content(doc_type, str(file_path))

    result = await db.execute(
        select(StudentProfile).where(
            StudentProfile.user_id == current_user.id,
            StudentProfile.profile_type == profile_type,
        )
    )
    profile = result.scalar_one_or_none()
    if profile:
        docs = dict(profile.documents or {})
        docs[doc_type] = {
            "path": str(file_path),
            "verified": verification["is_verified"],
            "status": verification["verification_status"],
            "confidence": verification["confidence"],
            "message": verification["message"],
            "verification_error": verification.get("verification_error"),
            "verified_items": verification["verified_items"],
            "extracted_insights": verification["extracted_insights"],
        }
        profile.documents = docs

        # Auto-update profile with extracted insights if not already set
        insights = verification.get("extracted_insights", {})
        if "score_extracted" in insights:
            if doc_type == "class_12_marksheet" and not profile.class_12_percentage:
                profile.class_12_percentage = insights["score_extracted"]
            elif doc_type == "sat_scorecard" and not profile.sat_score:
                profile.sat_score = int(insights["score_extracted"])
            elif doc_type == "ielts" and not profile.ielts_score:
                profile.ielts_score = insights["score_extracted"]

        await db.commit()

    return {
        "doc_type": doc_type,
        "profile_type": profile_type,
        "filename": filename,
        "size_bytes": len(content),
        "verification": verification,
    }


@router.delete("", status_code=status.HTTP_200_OK)
async def delete_profile(
    profile_type: str = "undergraduate",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete current user's specified student profile."""
    _validate_profile_type(profile_type)
    result = await db.execute(
        select(StudentProfile).where(
            StudentProfile.user_id == current_user.id,
            StudentProfile.profile_type == profile_type,
        )
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail=f"{profile_type.capitalize()} profile not found.")

    await db.delete(profile)
    await db.commit()
    return {"status": "deleted", "message": f"{profile_type.capitalize()} profile deleted successfully."}

