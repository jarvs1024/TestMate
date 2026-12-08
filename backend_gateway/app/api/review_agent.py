"""/api/v1/review-agent — 透传 ReviewAgent telemetry SQLite 给前端.

ReviewAgent 不跑 HTTP 服务, 直接读它的本地 SQLite (db path 通过 env / settings_store 配).
字段尽量对齐 pr-agent /api/v1/pr-agent/*, 让前端 V2 视图几乎能复用 V1 代码.
"""
from __future__ import annotations
import asyncio
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.api.auth import get_current_user, get_optional_user
from app.core import review_agent_client
from app.models.user import User

logger = logging.getLogger(__name__)
router = APIRouter()


def _unconfigured() -> None:
    raise HTTPException(
        status_code=503,
        detail="代码检视后端（ReviewAgent）未配置：请管理员在设置页填写地址，或配置环境变量 REVIEW_AGENT_BASE_URL",
    )


@router.get("/health")
async def health(_user: User = Depends(get_optional_user)) -> dict:
    configured = await review_agent_client.is_configured()
    if not configured:
        return {"configured": False, "status": "off", "message": "未配置 base_url"}
    status, msg = await review_agent_client.probe()
    return {"configured": True, "status": status, "message": msg}


@router.get("/metrics/overview")
async def metrics_overview(
    since: Optional[str] = None,
    user: User = Depends(get_optional_user),
) -> dict:
    if not await review_agent_client.is_configured():
        return {"configured": False}
    try:
        return await review_agent_client.overview(since=since)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/metrics/rules")
async def metrics_rules(
    since: Optional[str] = None,
    user: User = Depends(get_optional_user),
) -> list[dict]:
    if not await review_agent_client.is_configured():
        return []
    try:
        return await review_agent_client.per_rule_stats(since=since)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/metrics/authors")
async def metrics_authors(
    since: Optional[str] = None,
    user: User = Depends(get_optional_user),
) -> list[dict]:
    if not await review_agent_client.is_configured():
        return []
    try:
        return await review_agent_client.per_author_stats(since=since)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/metrics/severity")
async def metrics_severity(
    since: Optional[str] = None,
    user: User = Depends(get_optional_user),
) -> list[dict]:
    if not await review_agent_client.is_configured():
        return []
    try:
        return await review_agent_client.severity_breakdown(since=since)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        logger.exception("metrics_severity unexpected error")
        raise HTTPException(status_code=502, detail=f"代码检视后端调用失败（{type(e).__name__}）：{e}")


@router.get("/mrs")
async def list_mrs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    project_id: Optional[int] = None,
    state: Optional[str] = None,
    since: Optional[str] = None,
    user: User = Depends(get_optional_user),
) -> dict:
    """MR 列表 + 每条 MR 的最近 run + 建议统计. 形态对齐 pr-agent /mrs.

    返回 {items: [...], failed_mr_count: N, total: N}.
    """
    if not await review_agent_client.is_configured():
        return {"items": [], "failed_mr_count": 0, "total": 0}
    try:
        all_items = await review_agent_client.list_mrs(
            limit=200, project_id=project_id, state=state, since=since,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    # failed MR 跨页扫出来给 banner 用 (banner 数字与列表同源, 不会出现 2 / 0 这种不一致).
    # 跟 page 是两份不同的过滤, 一致性优先.
    # ⚠️ 判据是「任一命令最近一次 run 失败」, 不是「整体最近一次 run 失败」——
    #    describe / improve 并行跑, 后者成功不应该把前者的失败盖掉.
    failed_items = [m for m in all_items if m.get("last_failed_run")]
    failed = len(failed_items)
    total = len(all_items)
    page = all_items[offset:offset + limit]
    return {"items": page, "failed_mr_count": failed, "failed_items": failed_items, "total": total}


@router.get("/mrs/{project_id}/{mr_id}/timeline")
async def mr_timeline(
    project_id: int,
    mr_id: int,
    user: User = Depends(get_optional_user),
) -> dict:
    if not await review_agent_client.is_configured():
        raise HTTPException(status_code=503, detail="代码检视后端（ReviewAgent）未配置")
    try:
        return await review_agent_client.mr_timeline(project_id, mr_id)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/mrs/{project_id}/{mr_id}/stats")
async def mr_stats(
    project_id: int,
    mr_id: int,
    user: User = Depends(get_optional_user),
) -> dict:
    if not await review_agent_client.is_configured():
        raise HTTPException(status_code=503, detail="代码检视后端（ReviewAgent）未配置")
    try:
        return await review_agent_client.mr_stats(project_id, mr_id)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


class RetryRunIn(BaseModel):
    command: str
    run_id: Optional[int] = None


@router.post("/mrs/{project_id}/{mr_id}/retry")
async def retry_mr_run(
    project_id: int,
    mr_id: int,
    body: RetryRunIn,
    user: User = Depends(get_current_user),
) -> dict:
    """人工重跑失败的评审命令. 写操作, 必须登录 (看板只读接口才允许匿名)."""
    if body.command not in ("describe", "improve"):
        raise HTTPException(status_code=400, detail=f"不支持的 command: {body.command}")
    if not await review_agent_client.is_configured():
        raise HTTPException(status_code=503, detail="代码检视后端（ReviewAgent）未配置")
    try:
        return await review_agent_client.retry_run(
            project_id, mr_id,
            command=body.command,
            run_id=body.run_id,
            actor_username=user.username,
        )
    except review_agent_client.ReviewAgentHTTPError as e:
        if 400 <= e.status_code < 500:
            raise HTTPException(status_code=e.status_code, detail=str(e))
        raise HTTPException(status_code=502, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/dismissals/by-rule")
async def dismissals_by_rule(
    since: Optional[str] = None,
    user: User = Depends(get_optional_user),
) -> list[dict]:
    if not await review_agent_client.is_configured():
        _unconfigured()
    try:
        return await review_agent_client.dismissals_by_rule(since=since)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/weekly-reports")
async def list_weekly_reports(
    project_id: Optional[int] = None,
    limit: int = Query(20, ge=1, le=200),
    user: User = Depends(get_optional_user),
) -> dict:
    """周报列表. 透传 ReviewAgent /weekly-reports (按周倒序)."""
    if not await review_agent_client.is_configured():
        return {"reports": []}
    try:
        reports = await review_agent_client.list_weekly_reports(project_id=project_id, limit=limit)
        return {"reports": reports}
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/weekly-reports/{name}")
async def get_weekly_report(
    name: str,
    user: User = Depends(get_optional_user),
) -> dict:
    """单份周报全文 (含 sections.telemetry / merged_mrs / repo_scan + LLM 综述)."""
    if not await review_agent_client.is_configured():
        raise HTTPException(status_code=503, detail="代码检视后端（ReviewAgent）未配置")
    try:
        data = await review_agent_client.get_weekly_report(name)
        if not data:
            raise HTTPException(status_code=404, detail=f"周报 {name} 不存在")
        return data
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
