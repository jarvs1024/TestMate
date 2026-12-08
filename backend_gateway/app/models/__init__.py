"""SQLAlchemy ORM models."""
from app.models.user import User, UserActivityDaily, UserRole  # noqa: F401
from app.models.machine import Machine, MachineStatus  # noqa: F401
from app.models.agent import Agent, AgentStatus, AgentCategory, AgentEngine  # noqa: F401
from app.models.system_setting import SystemSetting  # noqa: F401
# 扩展 (Asset / AssetJob / AssetAudit / AssetNotification).
# ⚠️ 必须在这里导出: Base.metadata 靠它才知道这些表 —— alembic autogenerate 与
#    测试库的 create_all 都依赖它, 漏了会导致表建不出来.
from app.models.asset import (  # noqa: F401
    Asset,
    AssetAudit,
    AssetComment,
    AssetJob,
    AssetNotification,
)
# 软件库 (SoftwareItem / SoftwareVersion) —— 内部软件的条目与版本 (文件在服务端磁盘).
# ⚠️ 同上: 必须在这里导出, 否则建表时漏掉这两张表.
from app.models.software import (  # noqa: F401
    SoftwareItem,
    SoftwareVersion,
)
# 知识库 (RAGFlow) 的操作审计 —— 内容存在 RAGFlow 里, 不留痕就不知道谁传的.
# ⚠️ 同上: 必须在这里导出, 否则建表时漏掉这张表.
from app.models.kb import KbAudit  # noqa: F401
# RAGFlow 用户空间 —— 多把 API key 对应多个租户空间.
# ⚠️ 同上: 必须在这里导出, 否则建表时漏掉这张表.
from app.models.ragflow_space import RagflowSpace  # noqa: F401
from app.models.mcp import (  # noqa: F401
    McpApiToken,
    McpOAuthClient,
    McpOAuthGrant,
    McpToolCall,
)
# 下载/复制计数的冷却窗口去重标记.
# ⚠️ 同上: 必须在这里导出, 否则建表时漏掉这张表.
from app.models.count import CountMark  # noqa: F401
# 下载/配置复制事件明细 —— 按用户统计的数据源.
# ⚠️ 同上: 必须在这里导出, 否则建表时漏掉这张表.
from app.models.download_event import DownloadEvent  # noqa: F401
# 外部系统集成凭据 (PingCode / PLM), 密码与 token 均为 AES-GCM 密文.
# ⚠️ 同上: 必须在这里导出, 否则建表时漏掉这张表.
from app.models.integration import IntegrationCredential  # noqa: F401
# 站内通知 (评论/回复) —— 与钉钉回执的 AssetNotification 是两回事.
# ⚠️ 同上: 必须在这里导出, 否则建表时漏掉这张表.
from app.models.notification import UserNotification  # noqa: F401

# 使用指南反馈 (分享用法 / 不同情况 / 提建议).
# ⚠️ 同上: 必须在这里导出, 否则建表时漏掉这张表.
from app.models.feedback import GuideFeedback  # noqa: F401
