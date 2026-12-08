"""FastAPI 入口。"""
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.security import decode_token
from app.api import auth, kb, kb_spaces, machines, notify, health, agents, settings as settings_api, review_agent, extensions, software, platform, notifications, feedback
from app.api import mcp as mcp_api
from app.api import stats as usage_stats_api
from app.integrations import api as integrations_api
from app.api.agents import seed_agents
from app.core.settings_store import seed_defaults
from app.db.session import init_db
from app.mcp.common import oauth_routes
from app.mcp.common.server import build_dispatcher, run_mcp_lifespan
from app.mcp.kb.server import build_kb_server
from app.mcp.pingcode.server import build_pingcode_server
from app.mcp.plm.server import build_plm_server
from app.mcp.skill.server import build_skill_server

# 入口模块最顶端调用:配置 JSON 结构化日志
# ⚠️ 级别由 LOG_LEVEL 单独控制 (留空则按 DEBUG 推导) —— 不再等于 SQL echo.
setup_logging(level=settings.LOG_LEVEL or ("DEBUG" if settings.DEBUG else "INFO"))
import structlog
log = structlog.get_logger("testmate.main")
mcp_dispatcher = build_dispatcher()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动 / 关闭钩子。"""
    log.info("startup.begin", app=settings.APP_NAME, version=settings.APP_VERSION)
    # 防止启动顺序把 uvicorn 的日志配置/access log 级别重置回去 (请求日志我们自己记)
    from app.core.logging import unify_uvicorn_loggers

    unify_uvicorn_loggers()
    await init_db()
    await seed_agents()
    await seed_defaults()  # 把 .env 里的值首次落库, 后续 UI 改 DB
    # 多用户空间: 无空间时把旧 ragflow.api_key 迁成默认空间 (幂等)
    from app.core import ragflow_spaces

    await ragflow_spaces.ensure_legacy_space()

    # 内置连接器 (扩展库助手 + 知识库助手) —— 幂等种子, 见 app/core/builtin_assets.py
    from app.core.builtin_assets import ensure_builtin_assets
    from app.db.session import AsyncSessionLocal as _Session

    async with _Session() as _s:
        await ensure_builtin_assets(_s)

    # MCP 必须读取 seed 之后的 DB 设置, 并与 FastAPI 共用同一个 lifespan.
    from app.core.settings_store import get as _get_setting

    public_base_url = str(
        await _get_setting("extensions.public_base_url", "") or ""
    ).strip().rstrip("/")
    if not public_base_url:
        public_base_url = f"http://127.0.0.1:{settings.PORT}"
    allowed_hosts = await _get_setting("mcp.allowed_hosts", "")
    mcp_dispatcher.configure({
        "extensions": build_skill_server(
            public_base_url=public_base_url,
            allowed_hosts=allowed_hosts,
        ),
        "kb": build_kb_server(
            public_base_url=public_base_url,
            allowed_hosts=allowed_hosts,
        ),
        "pingcode": build_pingcode_server(
            public_base_url=public_base_url,
            allowed_hosts=allowed_hosts,
        ),
        "plm": build_plm_server(
            public_base_url=public_base_url,
            allowed_hosts=allowed_hosts,
        ),
    })

    async with run_mcp_lifespan(mcp_dispatcher):
        # 扩展: 启动后台同步 worker, 并把上次没推完的任务重新入队
        from app.core import git_sync
        from app.core.asset_jobs import recover_pending_jobs, start_worker
        from app.core.dingtalk import start_aggregate_worker, start_retry_worker
        from app.core.review_failure_notifier import start_review_failure_worker
        from app.core.sync_puller import start_puller
        start_worker()
        # 钉钉通知失败重试 (回执在 asset_notifications 表里)
        start_retry_worker()
        # ⚠️ 审核类通知的**窗口合并**: 窗口到期要把攒着的发成一条汇总 ——
        #    没有这个 worker, 攒着的通知就永远发不出去 (窗口末没人再触发事件).
        start_aggregate_worker()
        # 代码检视 (ReviewAgent) 评审失败检测: ReviewAgent 是外部服务, 失败只能靠轮询发现
        start_review_failure_worker()
        # 扩展的仓库地址/分支: **设置页改的值为准**, env 只是初值
        git_sync.set_git_config(
            remote=await _get_setting("extensions.git.remote", ""),
            branch=await _get_setting("extensions.git.branch", ""),
        )
        log.info("startup.git_config", remote=git_sync.git_remote(), branch=git_sync.git_branch())
        requeued = await recover_pending_jobs()
        # 反向同步: 定期从 GitLab 拉取远端变更, 对齐本地工作区与 DB 镜像
        interval = int(os.environ.get("EXTENSIONS_SYNC_INTERVAL_SECONDS", "30") or 30)
        await start_puller(interval)
        # 软件库存放目录体检 —— ⚠️ 存储根不可写是**部署**问题 (容器没挂卷 /
        #    systemd 没放行 ReadWritePaths), 等到用户传文件才报"存储目录不可写",
        #    运维一头雾水. 启动时就喊出来.
        try:
            from app.core import software_store
            from app.core.settings_store import get as _get_sw_setting

            _sw_root = software_store.resolve_root(await _get_sw_setting("software.storage_path", ""))
            _sw_info = software_store.probe_storage(_sw_root)
            if _sw_info.get("exists") and _sw_info.get("writable"):
                log.info("startup.software_storage", root=_sw_info["root"],
                         free_bytes=_sw_info["free_bytes"])
            else:
                log.warning(
                    "startup.software_storage 不可用 —— 软件包传不上来",
                    root=_sw_info["root"], reason=_sw_info.get("error", "目录不存在"),
                )
        except Exception as e:  # noqa: BLE001
            log.warning("startup.software_storage 体检失败", error=str(e))
        log.info("startup.complete", requeued_asset_jobs=requeued,
                 sync_interval_seconds=interval)
        yield
        log.info("shutdown")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _capture_public_base_url(request: Request, call_next):
    """记下「平台这次是从哪个地址被访问的」—— 通知正文里的链接要用它.

    ⚠️ 为什么动态 (2026-10-31 · 第十三轮):
       写死一个地址 (如 http://127.0.0.1:8081) 有三个问题 ——
       ① 换台机部署, 链接指到别的机器去了;
       ② 同事从 http://10.0.0.5:8081 访问, 那个 127.0.0.1 是**他自己**的电脑;
       ③ 用域名访问, 链接却是 IP, 看着就不对.
       动态推断出来的才是"同事眼前那个地址", 点开就在他眼前.

    ⚠️ **端口会丢**: nginx 把 Host 头改成了 `$host` (**不含端口**) ——
       访问 `http://10.0.0.5:8081` 时后端只看到 `10.0.0.5`, 拼出来的链接少了 :8081 就点不开.
       所以优先读 nginx 专门透传的 `X-Forwarded-Host` ($http_host, **含端口**).

    ⚠️ Host 是**客户端可控**的请求头, 直接拼进链接能被构造成钓鱼链接 ——
       所以要过一遍 `_sanitize_host` (只放行域名/端口该有的字符).
    """
    from app.core.dingtalk import _sanitize_host, set_request_base_url

    host = _sanitize_host(
        request.headers.get("x-forwarded-host") or request.headers.get("host") or ""
    )
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "http").strip()
    if proto not in ("http", "https"):
        proto = "http"
    set_request_base_url(f"{proto}://{host}" if host else "")
    try:
        return await call_next(request)
    finally:
        # ⚠️ 只清**当前请求**的记录 (进程内缓存保留 —— 后台 worker 要用)
        set_request_base_url("")


# ===== 请求级日志 (审计 + 定位) =====
#
# 以前只有 uvicorn 自带 access log: 纯文本、每个健康检查都打、没有 request_id,
# 4xx/5xx 也没有统一的业务上下文. 这里统一接管:
#   · 生成 / 透传 X-Request-ID, 并注入 structlog 上下文 (后台日志也能带上)
#   · 一行一个请求: method / path(路由模板) / status / duration_ms / ip / actor
#   · 5xx=ERROR、401/403/429=WARNING、其余 4xx=INFO
#   · 2xx 的 GET/HEAD/OPTIONS 降 DEBUG —— 前端轮询不该刷屏
#   · /api/v1/health* 完全跳过 (docker healthcheck 15s 一次)
_HTTP_LOG_SKIP_PREFIXES = ("/api/v1/health",)


def _safe_request_id(raw: str) -> str:
    """客户端可以自带 X-Request-ID, 但只放行安全字符并限长 (防日志注入)."""
    raw = (raw or "").strip()
    if raw and len(raw) <= 64 and all(c.isalnum() or c in "-_." for c in raw):
        return raw
    return uuid.uuid4().hex[:16]


def _client_ip(request: Request) -> str:
    forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    ip = forwarded or (request.client.host if request.client else "")
    return (ip or "-")[:64]


def _route_path(request: Request) -> str:
    """优先记**路由模板** (/assets/{code}), 不是原始路径 —— 否则每个资产一个 key."""
    route = request.scope.get("route")
    return str(getattr(route, "path", None) or request.url.path)[:200]


def _request_actor(request: Request) -> str:
    """从 Bearer token 里取用户名 (只验签, 不查库; 主要用于把请求和人对上)."""
    header = request.headers.get("authorization") or ""
    if not header.lower().startswith("bearer "):
        return ""
    try:
        payload = decode_token(header.split(" ", 1)[1].strip())
    except Exception:  # noqa: BLE001 — 日志字段解析失败不能影响请求
        return ""
    if not payload:
        return ""
    return str(payload.get("username") or payload.get("sub") or "")[:64]


@app.middleware("http")
async def _request_logging(request: Request, call_next):
    request_id = _safe_request_id(request.headers.get("x-request-id") or "")
    structlog.contextvars.bind_contextvars(request_id=request_id)
    started = time.perf_counter()
    status_code = 500
    exc: BaseException | None = None
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception as e:  # noqa: BLE001 — 记完再抛, 交给 uvicorn 转 500
        exc = e
        raise
    finally:
        path = _route_path(request)
        if not path.startswith(_HTTP_LOG_SKIP_PREFIXES):
            fields = {
                "method": request.method,
                "path": path,
                "status": status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                "ip": _client_ip(request),
                "actor": _request_actor(request),
            }
            if exc is not None:
                log.exception("http_request", **fields)
            elif status_code >= 500:
                log.error("http_request", **fields)
            elif status_code in (401, 403, 429):
                log.warning("http_request", **fields)
            elif status_code >= 400:
                log.info("http_request", **fields)
            elif request.method in ("GET", "HEAD", "OPTIONS"):
                log.debug("http_request", **fields)
            else:
                log.info("http_request", **fields)
        structlog.contextvars.clear_contextvars()

# 路由
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(
    usage_stats_api.router, prefix="/api/v1/auth/stats", tags=["usage-stats"],
)
app.include_router(machines.router, prefix="/api/v1/machines", tags=["machines"])
app.include_router(kb_spaces.router, prefix="/api/v1/kb/spaces", tags=["kb-spaces"])
app.include_router(kb.router, prefix="/api/v1/kb", tags=["kb"])
app.include_router(notify.router, prefix="/api/v1/notify", tags=["notify"])
app.include_router(
    notifications.router, prefix="/api/v1/notifications", tags=["notifications"],
)
app.include_router(agents.router, prefix="/api/v1/agents", tags=["agents"])
app.include_router(settings_api.router, prefix="/api/v1/settings", tags=["settings"])
# ⚠️ 平台信息 (副标题 / 版本号) —— **公开可读**: 页头在匿名状态下也显示, 登录页更是.
app.include_router(platform.router, prefix="/api/v1/platform", tags=["platform"])
app.include_router(review_agent.router, prefix="/api/v1/review-agent", tags=["review-agent"])
app.include_router(extensions.router, prefix="/api/v1/extensions", tags=["extensions"])
# 软件库 —— 与「扩展」完全分家: 那边真身在 GitLab, 这边真身在服务端磁盘.
app.include_router(software.router, prefix="/api/v1/software", tags=["software"])
app.include_router(feedback.router, prefix="/api/v1/feedback", tags=["feedback"])
app.include_router(mcp_api.router, prefix="/api/v1/mcp", tags=["mcp"])
app.include_router(
    integrations_api.router, prefix="/api/v1/integrations", tags=["integrations"]
)
app.include_router(oauth_routes.router, tags=["mcp-oauth"])
app.mount("/mcp", mcp_dispatcher, name="mcp")


@app.get("/marketplace.json", include_in_schema=False)
async def qoder_extensions(request: Request):
    """Qoder 原生市场清单 —— 无需登录 (Qoder 拉取时不带 token).

    Qoder 把这个 URL 加为市场源后, 自带安装器负责下载/校验/解压,
    并可用 autoUpdate 自动更新.
    """
    from app.core.qoder_extensions import build_extensions_manifest, render
    from app.core.settings_store import get, to_bool

    configured = (await get("extensions.public_base_url", "")) or ""
    base = configured.rstrip("/") or str(request.base_url).rstrip("/")
    name = (await get("extensions.name", "testmate")) or "testmate"
    manifest = await build_extensions_manifest(base, name=name)
    # ⚠️ 清单是**公开**的, 但里面的下载 URL 默认要登录 —— Qoder 自带安装器带不了
    #    TestMate 的 token, 不开「extensions.public_download」的话它下载必然 401.
    #    记一条日志: 免得管理员配了 public_base_url 就以为"原生安装器已经通了".
    if manifest.get("plugins") and not to_bool(await get("extensions.public_download", "false"), False):
        log.warning(
            "marketplace.json 已生成, 但「extensions.public_download」是关的 —— "
            "Qoder 原生安装器下载安装包会 401",
            plugins=len(manifest["plugins"]),
        )
    return Response(content=render(manifest), media_type="application/json")


@app.get("/", include_in_schema=False)
async def root():
    return JSONResponse(
        {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "docs": "/docs",
        }
    )
