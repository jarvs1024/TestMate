"""使用指南反馈 (2026-12-08).

指南页底部三类入口（分享用法 / 不同情况 / 提建议）原本只能"复制走人",
现在要落到 TestMate:

  · 登录用户才能提交 (指南本身仍匿名可读) —— 反馈要能对应到人;
  · 管理员在设置页查看、按类型/状态筛选、标记已处理;
  · 普通用户不能看别人的反馈.
"""
from __future__ import annotations

import pytest
from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.feedback import GuideFeedback

API = "/api/v1/feedback"

VALID = {
    "kind": "share",
    "guide_title": "5 分钟上手能力墙",
    "guide_path": "/guide",
    "content": "我是这么用的：先看卡片，再进去。",
}


def _hdr(user: dict) -> dict:
    return {"Authorization": f"Bearer {user['token']}"}


# ---------- 提交 ----------


async def test_submit_requires_login(client):
    """指南匿名可读，但反馈必须登录 —— 否则无法跟进."""
    r = await client.post(API, json=VALID)
    assert r.status_code == 401


async def test_submit_records_author_and_pending_status(client, publisher_user):
    r = await client.post(API, json=VALID, headers=_hdr(publisher_user))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["kind"] == "share"
    assert body["guide_title"] == VALID["guide_title"]
    assert body["status"] == "new"
    assert body["username"] == publisher_user["username"]
    assert body["role"] == "tester"

    async with AsyncSessionLocal() as s:
        row = (await s.execute(select(GuideFeedback))).scalar_one()
        assert row.user_id == publisher_user["id"]
        assert row.content == VALID["content"]
        assert row.status == "new"


async def test_submit_rejects_unknown_kind(client, publisher_user):
    r = await client.post(
        API, json={**VALID, "kind": "brag"}, headers=_hdr(publisher_user)
    )
    assert r.status_code == 422


async def test_submit_rejects_blank_content(client, publisher_user):
    """纯空白不算反馈 —— 前端会 trim, 后端也要挡一道 (直接调接口的情况)."""
    r = await client.post(
        API, json={**VALID, "content": "   \n  "}, headers=_hdr(publisher_user)
    )
    assert r.status_code == 422


# ---------- 查看 ----------


async def test_list_is_admin_only(client, publisher_user, admin_user):
    await client.post(API, json=VALID, headers=_hdr(publisher_user))

    r = await client.get(API, headers=_hdr(publisher_user))
    assert r.status_code == 403

    r = await client.get(API, headers=_hdr(admin_user))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 1
    assert body["pending"] == 1
    assert body["items"][0]["content"] == VALID["content"]


async def test_list_filters_by_kind_and_status(client, admin_user):
    await client.post(API, json=VALID, headers=_hdr(admin_user))
    await client.post(
        API,
        json={**VALID, "kind": "suggest", "content": "希望增加搜索。"},
        headers=_hdr(admin_user),
    )

    r = await client.get(f"{API}?kind=suggest", headers=_hdr(admin_user))
    assert [it["kind"] for it in r.json()["items"]] == ["suggest"]

    target_id = r.json()["items"][0]["id"]
    r = await client.patch(f"{API}/{target_id}", json={"status": "done"}, headers=_hdr(admin_user))
    assert r.status_code == 200
    assert r.json()["status"] == "done"

    r = await client.get(f"{API}?status=new", headers=_hdr(admin_user))
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["kind"] == "share"
    assert r.json()["pending"] == 1


# ---------- 处理 ----------


async def test_mark_done_is_admin_only(client, publisher_user, admin_user):
    r = await client.post(API, json=VALID, headers=_hdr(publisher_user))
    fid = r.json()["id"]

    r = await client.patch(f"{API}/{fid}", json={"status": "done"}, headers=_hdr(publisher_user))
    assert r.status_code == 403

    r = await client.patch(f"{API}/{fid}", json={"status": "done"}, headers=_hdr(admin_user))
    assert r.status_code == 200
    assert r.json()["status"] == "done"


async def test_mark_done_404_for_unknown_id(client, admin_user):
    r = await client.patch(f"{API}/999999", json={"status": "done"}, headers=_hdr(admin_user))
    assert r.status_code == 404