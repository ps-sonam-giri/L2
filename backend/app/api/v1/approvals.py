"""
Human-in-the-Loop (HITL) Approval Endpoints.
"""

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.database import get_db
from app.models.approval import ApprovalRequest
from app.models.user import User
from app.schemas.approval import ApprovalActionResponse, ApprovalResponse
from tools.registry import execute_tool

router = APIRouter(prefix="/approvals", tags=["HITL Approvals"])


@router.get("", response_model=List[ApprovalResponse])
async def list_user_approvals(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List all pending approval requests for the current user."""
    stmt = (
        select(ApprovalRequest)
        .where(
            ApprovalRequest.user_id == current_user.id,
            ApprovalRequest.status == "PENDING",
        )
        .order_by(ApprovalRequest.created_at.desc())
    )
    res = await db.execute(stmt)
    approvals = res.scalars().all()
    return approvals


@router.get("/{approval_id}", response_model=ApprovalResponse)
async def get_approval(
    approval_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve details of a specific approval request."""
    res = await db.execute(select(ApprovalRequest).where(ApprovalRequest.id == approval_id))
    app_req = res.scalar_one_or_none()
    if not app_req:
        raise HTTPException(status_code=404, detail="Approval request not found")
    if app_req.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this approval request")
    return app_req


@router.post("/{approval_id}/approve", response_model=ApprovalActionResponse)
async def approve_request(
    approval_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Approve a pending request, resume the side effect workflow, and mark token consumed."""
    res = await db.execute(select(ApprovalRequest).where(ApprovalRequest.id == approval_id))
    app_req = res.scalar_one_or_none()

    if not app_req:
        raise HTTPException(status_code=404, detail="Approval request not found")
    if app_req.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="User not authorized to approve this request")

    now = datetime.now(timezone.utc)
    if app_req.expires_at and app_req.expires_at < now:
        app_req.status = "EXPIRED"
        await db.commit()
        raise HTTPException(status_code=400, detail="Approval request has expired")

    if app_req.status == "CONSUMED":
        raise HTTPException(status_code=400, detail="Approval request has already been consumed")
    if app_req.status in ["APPROVED", "DENIED"]:
        raise HTTPException(status_code=400, detail=f"Approval request already processed (status: {app_req.status})")

    # Mark Approved
    app_req.status = "APPROVED"
    app_req.approved_at = now
    app_req.approved_by = str(current_user.id)
    await db.commit()

    # Execute Side Effect exactly once
    exec_result = await execute_tool(app_req.action, app_req.arguments)

    # Mark Consumed
    app_req.status = "CONSUMED"
    app_req.consumed_at = datetime.now(timezone.utc)
    await db.commit()

    return ApprovalActionResponse(
        approval_id=app_req.id,
        status="CONSUMED",
        message=f"Approval granted. Side effect '{app_req.action}' executed successfully.",
        execution_result=exec_result,
    )


@router.post("/{approval_id}/deny", response_model=ApprovalActionResponse)
async def deny_request(
    approval_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Deny a pending request and safely terminate the side effect workflow."""
    res = await db.execute(select(ApprovalRequest).where(ApprovalRequest.id == approval_id))
    app_req = res.scalar_one_or_none()

    if not app_req:
        raise HTTPException(status_code=404, detail="Approval request not found")
    if app_req.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="User not authorized to deny this request")

    if app_req.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Cannot deny approval in status '{app_req.status}'")

    app_req.status = "DENIED"
    await db.commit()

    return ApprovalActionResponse(
        approval_id=app_req.id,
        status="DENIED",
        message=f"Approval denied. Side effect '{app_req.action}' was cancelled.",
        execution_result=None,
    )
