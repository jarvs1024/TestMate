"""使用指南反馈 (2026-12-08).

指南页底部的「分享我的用法 / 我遇到了不同情况 / 提个建议」不再只是复制走人,
统一落到这张表 —— 管理员在设置页查看、筛选、标记已处理.

内容存平台库而不是钉钉群: 群里会被刷走, 也没法按指南归类和跟踪处理状态.
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class GuideFeedback(Base):
    __tablename__ = "guide_feedback"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    # share(分享用法) / stuck(不同情况) / suggest(建议) —— 跟指南页三个入口一一对应
    kind: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    # 哪一篇指南 —— 标题给人看, 路径给后续跳回/统计用
    guide_title: Mapped[str] = mapped_column(String(200), nullable=False)
    guide_path: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # 提交人快照 —— 用户名可能后来改名/停用, 这里保留下单时的样子
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    username: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    # new(待处理) / done(已处理)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="new", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )