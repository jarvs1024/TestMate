"""使用指南反馈 —— 提交 / 查看 / 处理 (2026-12-08).

  · POST   /api/v1/feedback       登录用户提交 (指南本身仍匿名可读)
  · GET    /api/v1/feedback       管理员查看, 可按类型/状态筛选
  · PATCH  /api/v1/feedback/{id}  管理员标记已处理

为什么提交要登录: 反馈的价值在于能跟进 —— 匿名提交无法回访提问人.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user, require_role
from app.db.session import get_session
from app.models.feedback import GuideFeedback
from app.models.user import User, UserRole
from app.schemas.feedback import (
    GuideFeedbackCreate,
    GuideFeedbackOut,
    GuideFeedbackPage,
    GuideFeedbackUpdate,
)

router = APIRouter()


@router.post("", response_model=GuideFeedbackOut, status_code=status.HTTP_201_CREATED)
async def create_feedback(
    payload: GuideFeedbackCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> GuideFeedback:
    content = payload.content.strip()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="反馈内容不能为空",
        )
    row = GuideFeedback(
        kind=payload.kind,
        guide_title=payload.guide_title.strip(),
        guide_path=(payload.guide_path or "").strip(),
        content=content,
        user_id=user.id,
        username=user.username,
        role=user.role.value if isinstance(user.role, UserRole) else str(user.role),
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


@router.get("", response_model=GuideFeedbackPage)
async def list_feedback(
    kind: str = Query("", description="share / stuck / suggest (留空 = 全部)"),
    status_filter: str = Query("", alias="status", description="new / done (留空 = 全部)"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    _admin: User = Depends(require_role(UserRole.admin)),
    session: AsyncSession = Depends(get_session),
) -> GuideFeedbackPage:
    conds = []
    if kind:
        conds.append(GuideFeedback.kind == kind)
    if status_filter:
        conds.append(GuideFeedback.status == status_filter)

    total_q = select(func.count()).select_from(GuideFeedback)
    if conds:
        total_q = total_q.where(*conds)
    total = (await session.execute(total_q)).scalar_one()

    pending = (
        await session.execute(
            select(func.count())
            .select_from(GuideFeedback)
            .where(GuideFeedback.status == "new")
        )
    ).scalar_one()

    rows = (
        await session.execute(
            select(GuideFeedback)
            .where(*conds)
            .order_by(GuideFeedback.id.desc())
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()

    return GuideFeedbackPage(items=list(rows), total=total, pending=pending)


@router.patch("/{feedback_id}", response_model=GuideFeedbackOut)
async def update_feedback(
    feedback_id: int,
    payload: GuideFeedbackUpdate,
    _admin: User = Depends(require_role(UserRole.admin)),
    session: AsyncSession = Depends(get_session),
) -> GuideFeedback:
    row = await session.get(GuideFeedback, feedback_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="反馈不存在")
    row.status = payload.status
    await session.commit()
    await session.refresh(row)
    return row