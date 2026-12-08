"""扩展库单测夹具.

三个关键点:
1. **引擎与 git 工作区都是导入期读 env** —— 所以必须在 ``import app.*`` 之前设好,
   否则测试会打到生产库/生产工作区上.
2. 跑在**独立的测试库** ``testmate_test`` 上, 绝不碰生产库.
3. git 工作区用临时目录 —— 每个用例一套, 且绝不连真实远端.
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

import pytest
import sqlalchemy as sa

# ===== 必须在 import app.* 之前设置 =====
_TEST_DB = os.environ.get("TESTMATE_TEST_DB", "testmate_test")
os.environ["MYSQL_DATABASE"] = _TEST_DB
os.environ["DEBUG"] = "true"
# 测试里绝对不连真实 GitLab —— 用一个一定连不上的地址
os.environ.setdefault("EXTENSIONS_GIT_REMOTE", "ssh://git@127.0.0.1:1/nonexistent.git")
os.environ.setdefault("EXTENSIONS_GIT_BRANCH", "main")
# 拉取器/worker 在测试里不启动 (ASGITransport 不跑 lifespan), 间隔也调大以防万一
os.environ.setdefault("EXTENSIONS_SYNC_INTERVAL_SECONDS", "99999")
# 每个进程一套临时工作区.
# ⚠️ 必须**强制**覆盖: 容器里 EXTENSIONS_WORKSPACE 指向真实的 /workspace (市场 git 仓库),
#    用 setdefault 会保留它 —— 测试就会往真实仓库里写文件.
_TEST_WS = tempfile.mkdtemp(prefix="tm-test-ws-")
os.environ["EXTENSIONS_WORKSPACE"] = _TEST_WS
# 待审暂存区同样强制覆盖 —— 别让测试往真实的 /workspace_staging 写
os.environ["EXTENSIONS_STAGING"] = tempfile.mkdtemp(prefix="tm-test-staging-")

from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.db.session import AsyncSessionLocal, Base, engine  # noqa: E402
import app.models  # noqa: E402,F401  —— 让 Base.metadata 认识所有表

# 需要清空的表 (外键顺序无关, 这里是自关联/无外键)
_TABLES = (
    "mcp_tool_calls",
    "mcp_api_tokens",
    "mcp_oauth_grants",
    "mcp_oauth_clients",
    "asset_audits",
    "asset_notifications",
    "asset_jobs",
    "asset_comments",
    "assets",
    # 站内通知 (评论/回复)
    "user_notifications",
    # 计数冷却窗口去重标记 (2026-11-05)
    "count_marks",
    # 下载事件明细 (按用户统计)
    "download_events",
    # 使用指南反馈 (2026-12-08)
    "guide_feedback",
    # 软件库 (条目与版本) —— 先删版本再删条目 (虽然没建外键, 顺序还是按依赖来)
    "software_versions",
    "software_items",
    "system_settings",
    # 外部系统集成凭据
    "integration_credentials",
    # 用户日活 —— 清库后 user_id 会复用, 进程内节流缓存也要一起清 (见 usage_stats)
    "user_activity_daily",
    "users",
    # agents 也清 —— 能力用例会 seed_agents() 写库, 不清会漏到别的用例里
    "agents",
    # 知识库审计 / 归属 (KB MCP)
    "kb_audits",
    "kb_dataset_meta",
    "kb_document_meta",
    # 知识库用户空间 (多 key)
    "ragflow_spaces",
)


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    shutil.rmtree(_TEST_WS, ignore_errors=True)


_DB_READY = False


@pytest.fixture(autouse=True)
async def _clean_tables():
    """每个用例前后都清表 —— 用例之间不许互相污染.

    建库建表在这里做 (函数级): session 级的异步夹具在 pytest-asyncio 里
    不能依赖函数级的 runner, 会 ScopeMismatch.
    """
    global _DB_READY
    import aiomysql

    if not _DB_READY:
        conn = await aiomysql.connect(
            host=settings.MYSQL_HOST,
            port=settings.MYSQL_PORT,
            user=settings.MYSQL_USER,
            password=settings.MYSQL_PASSWORD,
            autocommit=True,
        )
        try:
            async with conn.cursor() as cur:
                await cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{_TEST_DB}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
        finally:
            conn.close()
        # ⚠️ 测试库直接**重建** schema —— 改了模型 (加列/删列/删表) 之后,
        #    旧表会让 ORM 查询报"未知列", 而且很难一眼看出是哪个改动引起的.
        #    测试库是专用的, 重建没有代价.
        def _drop_all_tables(conn, *args, **kwargs):
            names = sa.inspect(conn).get_table_names()
            for n in names:
                conn.execute(text(f"DROP TABLE IF EXISTS `{n}`"))

        async with engine.begin() as conn:
            await conn.run_sync(_drop_all_tables)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        _DB_READY = True

    async with engine.begin() as conn:
        for t in _TABLES:
            await conn.execute(text(f"DELETE FROM {t}"))
    # 清库后自增 id 会复用; 不清进程内缓存的话, 新用户会被当成"刚刚已记录"跳过
    from app.core.usage_stats import reset_tracking_state

    reset_tracking_state()
    yield
    async with engine.begin() as conn:
        for t in _TABLES:
            await conn.execute(text(f"DELETE FROM {t}"))
    reset_tracking_state()


@pytest.fixture
def ws(tmp_path, monkeypatch) -> Path:
    """一个**真实的** git 工作区 + 本地裸库当"远端".

    为什么不用假的远端: 上传/审核/上下架都会真的走 commit + push,
    远端不可达时接口会返 502, 测不出状态机. 用本地裸库当远端, 提交流程能真跑通.
    """
    import subprocess

    from app.core import git_sync

    bare = tmp_path / "remote.git"
    work = tmp_path / "ws"
    bare.mkdir(parents=True)
    work.mkdir(parents=True)

    def g(*args: str, cwd: Path = work) -> None:
        subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True)

    subprocess.run(
        ["git", "init", "--bare", str(bare)], check=True, capture_output=True
    )
    g("init", "-b", "main")
    g("config", "user.email", "test@testmate.local")
    g("config", "user.name", "testmate-test")
    g("remote", "add", "origin", str(bare))
    (work / "README.md").write_text("test repo\n", encoding="utf-8")
    g("add", ".")
    g("commit", "-m", "init")
    g("push", "-u", "origin", "main")

    monkeypatch.setattr(git_sync, "WORKSPACE", work)
    monkeypatch.setattr(git_sync, "LOCK_FILE", tmp_path / "ws.lock")
    # ⚠️ 待审暂存区也在 git 仓库**外**, 每个用例一套 —— 不覆盖的话暂存内容
    #    会跨用例残留 (approve / revert 读到上一个用例留下的 manifest).
    monkeypatch.setattr(git_sync, "STAGING", tmp_path / "staging")
    git_sync.set_git_config(remote=str(bare), branch="main")
    return work


@pytest.fixture
def restore_git_config():
    """用例结束后把 git 配置还原 (别把测试值留给别的用例)."""
    from app.core import git_sync

    before = (git_sync.git_remote(), git_sync.git_branch())
    yield
    git_sync.set_git_config(remote=before[0], branch=before[1])


async def set_setting(key: str, value: str) -> None:
    """直接写设置项 (测试里免得走 HTTP)."""
    from app.core.settings_store import get
    from app.db.session import AsyncSessionLocal
    from app.models.system_setting import SystemSetting

    async with AsyncSessionLocal() as s:
        row = await s.get(SystemSetting, key)
        if row is None:
            row = SystemSetting(key=key, value={"v": value}, category="test", description="", is_secret=False)
            s.add(row)
        else:
            row.value = {"v": value}
        await s.commit()


@pytest.fixture
async def client():
    """ASGI 客户端 (不跑 lifespan → 后台 worker 不会启动)."""
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
async def admin_user():
    """管理员账号 + token."""
    from app.core.security import create_access_token, hash_password
    from app.models.user import User, UserRole

    async with AsyncSessionLocal() as s:
        u = User(
            username="admin_t",
            password_hash=hash_password("Admin@12345"),
            role=UserRole.admin,
        )
        s.add(u)
        await s.commit()
        await s.refresh(u)
        uid, uname = u.id, u.username
    token, _ = create_access_token(uid)
    return {"id": uid, "username": uname, "token": token}


@pytest.fixture
async def publisher_user():
    """普通发布者 (tester 角色) + token."""
    from app.core.security import create_access_token, hash_password
    from app.models.user import User, UserRole

    async with AsyncSessionLocal() as s:
        u = User(
            username="publisher_t",
            password_hash=hash_password("Pub@12345"),
            role=UserRole.tester,
        )
        s.add(u)
        await s.commit()
        await s.refresh(u)
        uid, uname = u.id, u.username
    token, _ = create_access_token(uid)
    return {"id": uid, "username": uname, "token": token}


@pytest.fixture
async def stranger_user():
    """既不是管理员也不在白名单的普通用户."""
    from app.core.security import create_access_token, hash_password
    from app.models.user import User, UserRole

    async with AsyncSessionLocal() as s:
        u = User(
            username="stranger_t",
            password_hash=hash_password("Str@12345"),
            role=UserRole.viewer,
        )
        s.add(u)
        await s.commit()
        await s.refresh(u)
        uid, uname = u.id, u.username
    token, _ = create_access_token(uid)
    return {"id": uid, "username": uname, "token": token}


@pytest.fixture
def auth(admin_user):
    """默认用管理员身份 (多数用例关心的是市场本身, 不是权限)."""
    return {"Authorization": f"Bearer {admin_user['token']}"}


def make_skill_zip(path: Path, name: str = "probe", extra: dict | None = None) -> Path:
    """造一个合规的技能包 (SKILL.md)."""
    import zipfile

    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(
            "SKILL.md",
            f"---\nname: {name}\ndescription: 测试用技能包\n---\n\n# {name}\n\n正文\n",
        )
        for rel, content in (extra or {}).items():
            z.writestr(rel, content)
    return path


def make_plugin_zip(path: Path, name: str = "probe-plugin") -> Path:
    """造一个合规的插件包 (README.md + .qoder-plugin/plugin.json)."""
    import json
    import zipfile

    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("README.md", f"# {name}\n\n插件说明\n")
        z.writestr(
            ".qoder-plugin/plugin.json",
            json.dumps(
                {
                    "name": name,
                    "displayName": name,
                    "version": "1.0.0",
                    "description": "测试用插件",
                    "author": {"name": "test"},
                },
                ensure_ascii=False,
                indent=2,
            ),
        )
    return path
