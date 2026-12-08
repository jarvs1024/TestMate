"""add guide_feedback

指南页底部的「分享我的用法 / 我遇到了不同情况 / 提个建议」落到平台库,
管理员在设置页查看、筛选、标记已处理 (2026-12-08).

Revision ID: 0036_guide_feedback
Revises: 0035_rename_market_to_ext_lib
Create Date: 2026-12-08
"""
from alembic import op
import sqlalchemy as sa


revision = "0036_guide_feedback"
down_revision = "0035_rename_market_to_ext_lib"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "guide_feedback",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("guide_title", sa.String(200), nullable=False),
        sa.Column("guide_path", sa.String(300), nullable=False, server_default=""),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("username", sa.String(64), nullable=False, server_default=""),
        sa.Column("role", sa.String(20), nullable=False, server_default=""),
        sa.Column("status", sa.String(20), nullable=False, server_default="new"),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_guide_feedback_kind", "guide_feedback", ["kind"])
    op.create_index("ix_guide_feedback_status", "guide_feedback", ["status"])
    op.create_index("ix_guide_feedback_user_id", "guide_feedback", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_guide_feedback_user_id", table_name="guide_feedback")
    op.drop_index("ix_guide_feedback_status", table_name="guide_feedback")
    op.drop_index("ix_guide_feedback_kind", table_name="guide_feedback")
    op.drop_table("guide_feedback")