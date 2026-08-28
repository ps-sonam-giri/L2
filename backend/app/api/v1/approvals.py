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
    """Approve a pending request, resume the side effect workflow, and mark token consumed or failed."""
    from sqlalchemy import update

    now = datetime.now(timezone.utc)

    # 1. Atomic conditional update to claim unexpired PENDING request exclusively
    stmt = (
        update(ApprovalRequest)
        .where(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.user_id == current_user.id,
            ApprovalRequest.status == "PENDING",
            (ApprovalRequest.expires_at == None) | (ApprovalRequest.expires_at >= now),
        )
        .values(
            status="APPROVED",
            approved_at=now,
            approved_by=str(current_user.id),
        )
    )

    update_res = await db.execute(stmt)
    await db.commit()

    if getattr(update_res, "rowcount", 0) == 0:
        # Request could not be claimed: check cause for appropriate HTTP error code
        res = await db.execute(select(ApprovalRequest).where(ApprovalRequest.id == approval_id))
        app_req = res.scalar_one_or_none()

        if not app_req:
            raise HTTPException(status_code=404, detail="Approval request not found")
        if app_req.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="User not authorized to approve this request")
        if app_req.expires_at and app_req.expires_at < now:
            app_req.status = "EXPIRED"
            await db.commit()
            raise HTTPException(status_code=400, detail="Approval request has expired")
        if app_req.status == "CONSUMED":
            raise HTTPException(status_code=400, detail="Approval request has already been consumed")
        
        raise HTTPException(
            status_code=409,
            detail=f"Conflict: Approval request cannot be claimed (current status: {app_req.status})",
        )

    # Fetch updated approval request
    res = await db.execute(select(ApprovalRequest).where(ApprovalRequest.id == approval_id))
    app_req = res.scalar_one_or_none()

    # Execute Side Effect tool
    exec_result = await execute_tool(app_req.action, app_req.arguments)

    # Inspect tool execution result for errors
    has_error = False
    error_msg = ""
    if isinstance(exec_result, dict):
        if "error" in exec_result:
            has_error = True
            error_msg = str(exec_result["error"])
        elif exec_result.get("status") == "error":
            has_error = True
            error_msg = str(exec_result.get("message", "Execution error"))

    if has_error:
        app_req.status = "FAILED"
        app_req.consumed_at = datetime.now(timezone.utc)
        await db.commit()
        return ApprovalActionResponse(
            approval_id=app_req.id,
            status="FAILED",
            message=f"Side effect '{app_req.action}' execution failed: {error_msg}",
            execution_result=exec_result,
        )

    # Mark Consumed on successful tool execution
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
